import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import fcntl
import hashlib
from html import unescape
import json
from pathlib import Path
import re
import signal
import sqlite3
import sys
from tempfile import TemporaryDirectory
from threading import Event
from urllib.parse import quote
from xml.etree import ElementTree
import zipfile


sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from jvm_dotnet_archives import (
    DATA, DEBUG_SUFFIX, HTTPStatus, PIPELINE, TMP, bounded_read, check_space, extract_native, metadata,
    nuget_probe, read_rows, scan_artifact, stream_archive, write_rows,
)
from jvm_dotnet_discover import TOKEN, candidate_snapshot, get_json, include_maven_seeds, nuget_artifact


PLATFORM_CLASSIFIER = re.compile(
    r"(?:^|[-_])(?:linux(?:32|64)?|linuxmusl|alpine|osx|mac(?:os|osx)?|darwin|"
    r"win(?:dows|32|64)?|mingw\w*|freebsd|openbsd|solaris|android|ios|desktop|natives?)(?:[-_]|$)", re.I,
)
EXCLUDED_CLASSIFIER = re.compile(r"(?:^|[-_])(?:sources?|javadoc|tests?|debug)(?:[-_]|$)", re.I)
LINUX_X64_CLASSIFIER = re.compile(r"(?:linux|alpine).*?(?:x86[-_]?64|x64|amd64)|"
                                  r"(?:x86[-_]?64|x64|amd64).*?(?:linux|alpine)|"
                                  r"^(?:natives-)?linux(?:64)?$", re.I)
SUPPLEMENT_CLASSIFIER = re.compile(r"linux[-_](?:aarch64|arm64)|"
                                    r"(?:windows|win|osx|macosx|macos)[-_](?:x86[-_]?64|x64|amd64|arm64|aarch64)|"
                                    r"^(?:natives-)?(?:macosx?|osx|mac|windows|win)$", re.I)
SUPPLEMENT_LIMIT = 24_000_000
SOURCE_REPO = re.compile(r"^https?://(?:github\.com|gitlab\.com|bitbucket\.org|codeberg\.org)/[^/]+/[^/#?]+", re.I)
BUILD_PLUGINS = {
    "android-maven-plugin", "cmake-maven-plugin", "exec-maven-plugin", "maven-antrun-plugin",
    "javacpp", "gradle-maven-plugin", "native-maven-plugin", "nar-maven-plugin", "hawtjni-maven-plugin",
}


def result_dir(ecosystem):
    return DATA / "results" / "eco" / ecosystem


def manifest_dir():
    return DATA / "manifests" / "eco"


def xml(data):
    root = ElementTree.fromstring(data)
    for child in root.iter():
        child.tag = child.tag.rsplit("}", 1)[-1]
    return root


def repo_url(value):
    if not value:
        return None
    value = value.strip().removeprefix("scm:git:").removeprefix("scm:svn:")
    if value.startswith("git@") and ":" in value:
        host, path = value.removeprefix("git@").split(":", 1)
        value = f"https://{host}/{path}"
    if value.startswith(("https://", "http://")) and "${" not in value:
        return value
    return None


def pom_details(pom_url, candidate):
    try:
        pom = xml(metadata(pom_url))
    except HTTPStatus as error:
        if error.status != 404:
            raise
        return {"repository_url": None, "build_metadata": None}
    scm = next((url for tag in ("scm/url", "scm/connection", "scm/developerConnection")
                if (url := repo_url(pom.findtext(tag)))), None)
    if scm is None and (pom.findtext("url") and SOURCE_REPO.match(pom.findtext("url"))):
        scm = repo_url(pom.findtext("url"))
    if scm is None:
        try:
            item = get_json(f"{candidate['popularity_source']}/versions/{quote(candidate['version'], safe='')}")
        except HTTPStatus as error:
            if error.status != 404:
                raise
        else:
            scm = next((entry["url"] for entry in item.get("links", [])
                        if entry.get("label") == "SOURCE_REPO"), None)
    plugin_ids = sorted({plugin.findtext("artifactId") for query in ("build/plugins/plugin", "profiles/profile/build/plugins/plugin")
                         for plugin in pom.findall(query) if plugin.findtext("artifactId") in BUILD_PLUGINS})
    hint = {"source": pom_url, "declared_plugin_ids": plugin_ids} if plugin_ids else None
    return dict(repository_url=scm, build_metadata=hint)


def nuspec_details(archive, candidate):
    manifest = next((info for info in archive.infolist()
                     if "/" not in info.filename and info.filename.lower().endswith(".nuspec")), None)
    node = None
    if manifest is not None:
        with archive.open(manifest) as stream:
            node = xml(bounded_read(stream, 1024 * 1024)).find("metadata")
    project = candidate.get("project_url")
    repository = repo_url(project) if project and SOURCE_REPO.match(project) else None
    commit = None
    if node is not None:
        source = node.find("repository")
        if source is not None:
            repository = repo_url(source.get("url")) or repository
            commit = source.get("commit")
    return dict(repository_url=repository, build_metadata=None, repository_commit=commit)


def jar_choices(candidate):
    base = candidate["registry_url"]
    prefix = f"{candidate['artifact_id']}-{candidate['version']}"
    source = metadata(base).decode()
    names = sorted({unescape(item) for item in re.findall(r'<a href="([^"]+)"', source)})
    names_set = set(names)
    sizes = {unescape(name): int(size) for name, size in
             re.findall(r'<a href="([^"]+)"[^>]*>[^<]*</a>\s+\d{4}-\d\d-\d\d\s+\d\d:\d\d\s+(\d+)', source)}
    choices = []
    skipped = 0
    expanded = candidate.get("classifier_policy") == "expanded"
    for artifact in names:
        if not TOKEN.fullmatch(artifact) or not artifact.endswith(".jar"):
            continue
        stem = artifact[:-4]
        classifier = stem.removeprefix(prefix + "-")
        if stem == prefix:
            classifier = None
        elif classifier == stem or not PLATFORM_CLASSIFIER.search(classifier) or EXCLUDED_CLASSIFIER.search(classifier):
            continue
        elif not expanded and not LINUX_X64_CLASSIFIER.search(classifier) and classifier not in {"native", "natives"}:
            if not SUPPLEMENT_CLASSIFIER.search(classifier) or sizes.get(artifact, SUPPLEMENT_LIMIT) >= SUPPLEMENT_LIMIT:
                skipped += 1
                continue
        checksum = next((algo for algo in ("sha256", "sha1") if artifact + "." + algo in names_set), None)
        choices.append((artifact, classifier, checksum))
    return choices, skipped


def retain_classifier_policy(rows, output):
    checkpoint = output / "checkpoints.sqlite3"
    if not checkpoint.exists():
        return
    with sqlite3.connect(checkpoint) as db:
        prior = set(db.execute(
            "SELECT name, version FROM results WHERE json_type(payload, '$.skipped_supplementary') IS NULL "
            "AND json_extract(payload, '$.status') IN ('native', 'no_native', 'partial')"
        ))
    for row in rows:
        if selected_key(row) in prior:
            row["classifier_policy"] = "expanded"


def failed_download(error, artifact, url):
    return dict(artifact=artifact, url=url, error=f"{type(error).__name__}: {error}"[:800])


def maven_jar(candidate, artifact, classifier, checksum, scratch):
    url = candidate["registry_url"] + quote(artifact)
    target = scratch / "archive.zip"
    size, digest, _ = stream_archive(url, target)
    integrity = None
    if checksum:
        source = f"{url}.{checksum}"
        value = metadata(source).decode("ascii").split()[0].lower()
        with target.open("rb") as stream:
            actual = digest if checksum == "sha256" else hashlib.file_digest(stream, checksum).hexdigest()
        if value != actual:
            raise ValueError(f"Maven Central {checksum} mismatch")
        integrity = dict(algorithm=checksum, value=value, source=source, verified=True)
    extract_root = scratch / "files"
    extract_root.mkdir()
    if not zipfile.is_zipfile(target) and size < 1024 * 1024:
        try:
            descriptor = xml(target.read_bytes())
        except ElementTree.ParseError:
            pass
        else:
            if descriptor.tag == "project":
                return size, None
    with zipfile.ZipFile(target) as archive:
        formats = extract_native(archive, extract_root)
    if not formats:
        return size, None
    result = scan_artifact(candidate, artifact, extract_root, scratch)
    manifest = dict(artifact=artifact, url=url, size=size, sha256=digest, integrity=integrity,
                    classifier=classifier, binary_count=len(result["elf"]),
                    elf_count=sum(row["format"] == "elf" for row in result["elf"]))
    return size, dict(manifest=manifest, **result)


def process_maven(candidate):
    base = candidate["registry_url"]
    prefix = f"{candidate['artifact_id']}-{candidate['version']}"
    choices, skipped = jar_choices(candidate)
    retained, failures = [], []
    downloaded = 0
    total_bytes = 0
    for artifact, classifier, checksum in choices:
        try:
            with TemporaryDirectory(prefix="maven-", dir=TMP) as directory:
                size, part = maven_jar(candidate, artifact, classifier, checksum, Path(directory))
            downloaded += 1
            total_bytes += size
            if part:
                retained.append(part)
        except Exception as error:
            failures.append(failed_download(error, artifact, base + quote(artifact)))
    has_elf = any(part["manifest"]["elf_count"] for part in retained)
    if retained:
        try:
            details = pom_details(f"{base}{quote(prefix)}.pom", candidate)
        except Exception as error:
            details = dict(repository_url=None, build_metadata=None, metadata_error=str(error)[:800])
        for part in retained:
            part["manifest"].update(details, package_has_elf=has_elf,
                                    population="elf_jar" if part["manifest"]["elf_count"] else "other_platform_jar")
    return dict(status="partial" if failures else "native" if retained else "no_native",
                planned=len(choices), full_downloads=downloaded, full_bytes=total_bytes,
                skipped_supplementary=skipped, failures=failures, artifacts=retained)


def process_nuget(candidate):
    url, artifact = candidate["url"], candidate["artifact"]
    fallback = None
    try:
        probe = nuget_probe(url, candidate["name"])
    except (HTTPStatus, ValueError, zipfile.BadZipFile) as error:
        if isinstance(error, HTTPStatus) and error.status not in {200, 416}:
            raise
        fallback = str(error)
        probe = dict(candidate_members=None, size=None, range_bytes=None, archive_members=None)
    if probe["candidate_members"] == 0:
        return dict(status="screened", full_downloads=0, probe=probe, failures=[], artifacts=[])
    with TemporaryDirectory(prefix="nuget-", dir=TMP) as directory:
        scratch = Path(directory)
        target = scratch / "archive.zip"
        size, digest, registry_sha = stream_archive(url, target, expected_size=probe["size"])
        integrity = None
        if registry_sha:
            with target.open("rb") as stream:
                actual = base64.b64encode(hashlib.file_digest(stream, "sha512").digest()).decode("ascii")
            if actual != registry_sha:
                raise ValueError("NuGet registry SHA-512 mismatch")
            integrity = dict(algorithm="sha512", value=registry_sha,
                             source=f"{url} (x-ms-meta-SHA512)", verified=True)
        extract_root = scratch / "files"
        extract_root.mkdir()
        with zipfile.ZipFile(target) as archive:
            details = nuspec_details(archive, candidate)
            formats = extract_native(archive, extract_root)
        if not formats:
            return dict(status="no_native", full_downloads=1, full_bytes=size, probe=probe,
                        range_fallback=fallback, failures=[], artifacts=[])
        result = scan_artifact(candidate, artifact, extract_root, scratch)
    elf_count = sum(row["format"] == "elf" for row in result["elf"])
    manifest = dict(artifact=artifact, url=url, size=size, sha256=digest, integrity=integrity,
                    binary_count=len(result["elf"]), elf_count=elf_count,
                    population="elf_nupkg" if elf_count else "other_platform_nupkg", **details)
    return dict(status="native", full_downloads=1, full_bytes=size, probe=probe, range_fallback=fallback,
                failures=[], artifacts=[dict(manifest=manifest, **result)])


def sample(candidate):
    process = process_maven if candidate["ecosystem"] == "maven" else process_nuget
    try:
        return process(candidate)
    except Exception as error:
        return dict(status="error", failures=[failed_download(error, candidate.get("artifact"),
                                                              candidate.get("url") or candidate.get("registry_url"))],
                    full_downloads=None, artifacts=[])


def selected_key(candidate):
    return candidate["name"], candidate["version"]


def publish(db, ecosystem, candidates):
    output = result_dir(ecosystem)
    manifests, binaries, libs, done = [], [], [], []
    for candidate in candidates:
        row = db.execute("SELECT payload FROM results WHERE name = ? AND version = ?", selected_key(candidate)).fetchone()
        if row is None:
            continue
        result = json.loads(row[0])
        parts = result.pop("artifacts")
        done.append({**{key: candidate[key] for key in ("rank", "name", "version")},
                     **result, "retained_artifacts": len(parts)})
        identity = {key: candidate[key] for key in ("ecosystem", "rank", "name", "version", "popularity",
                                                    "popularity_metric", "popularity_source", "popularity_date")}
        for part in parts:
            manifests.append(dict(identity, **part["manifest"]))
            for binary in part["elf"]:
                target = f"{binary['artifact']}/{binary['path']}".lower()
                if binary["path"].lower().endswith(DEBUG_SUFFIX):
                    binary["platform"] = f"{binary['format']} debug companion"
                    binary["platform_evidence"] = "member suffix"
                elif "-bionic-" in target and binary.get("platform", "").endswith("libc unresolved"):
                    binary["platform"] = binary["platform"].replace("libc unresolved", "other OS/libc")
                    binary["platform_evidence"] = "artifact/member target"
                binaries.append(binary)
            libs.extend(part["bundled_libs"])
    write_rows(manifest_dir() / f"{ecosystem}.jsonl", manifests)
    for filename, rows in (("elf", binaries), ("bundled_libs", libs), ("done", done)):
        write_rows(output / f"{filename}.jsonl", rows)


def collect(ecosystem, candidates, workers, retry_errors, retry_packages, stop):
    output = result_dir(ecosystem)
    with sqlite3.connect(output / "checkpoints.sqlite3") as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("CREATE TABLE IF NOT EXISTS results (name TEXT, version TEXT, payload TEXT, PRIMARY KEY(name, version))")
        previous = {(name, version): status for name, version, status in db.execute(
            "SELECT name, version, json_extract(payload, '$.status') FROM results"
        )}
        remaining = [row for row in candidates if selected_key(row) not in previous
                     or row["name"] in retry_packages
                     or retry_errors and previous[selected_key(row)] in {"error", "partial"}]
        print(f"{ecosystem}: {len(remaining)} to process, {len(candidates) - len(remaining)} checkpointed", flush=True)
        with ThreadPoolExecutor(workers) as pool:
            def submit(row):
                if not stop.is_set():
                    try:
                        return sample(row)
                    except SystemExit:
                        stop.set()
                        raise
                return None

            futures = {pool.submit(submit, row): row for row in remaining}
            for index, future in enumerate(as_completed(futures), 1):
                if future.cancelled():
                    continue
                row = futures[future]
                try:
                    result = future.result()
                except SystemExit:
                    for pending in futures:
                        pending.cancel()
                    publish(db, ecosystem, candidates)
                    raise
                if result is None:
                    continue
                db.execute("INSERT OR REPLACE INTO results VALUES (?, ?, ?)",
                           (*selected_key(row), json.dumps(result, ensure_ascii=True)))
                if index % 20 == 0:
                    db.commit()
                if result["failures"]:
                    print(row["name"], result["failures"], flush=True)
                if index % 100 == 0:
                    print(f"{ecosystem}: processed {index}/{len(remaining)}", flush=True)
                    publish(db, ecosystem, candidates)
                if stop.is_set():
                    for pending in futures:
                        pending.cancel()
        publish(db, ecosystem, candidates)
        if stop.is_set():
            raise SystemExit("Collection interrupted after saving active results")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ecosystem", choices=("maven", "nuget"))
    parser.add_argument("action", choices=("discover", "collect", "run"))
    parser.add_argument("--workers", type=int, choices=range(1, 5), default=4)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--include-maven-seeds", action="store_true")
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--retry-package", action="append", default=[])
    args = parser.parse_args()
    if Path.cwd().resolve() != PIPELINE:
        parser.error(f"Run from {PIPELINE}")
    check_space(baseline=True)
    manifest_dir().mkdir(parents=True, exist_ok=True)
    output = result_dir(args.ecosystem)
    output.mkdir(parents=True, exist_ok=True)
    stop = Event()
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    with (output / ".collect.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        path = manifest_dir() / f"{args.ecosystem}_candidates.jsonl"
        if args.action in {"discover", "run"} and (args.refresh or not path.exists()):
            rows = candidate_snapshot(args.ecosystem, args.workers)
        elif path.exists():
            rows = list(read_rows(path))
        else:
            parser.error(f"Candidate snapshot missing at {path}")
        if args.include_maven_seeds:
            if args.ecosystem != "maven":
                parser.error("--include-maven-seeds applies to Maven")
            rows = include_maven_seeds(rows, args.workers)
            retain_classifier_policy(rows, output)
            write_rows(path, rows)
        if args.ecosystem == "nuget":
            changed = False
            for row in rows:
                artifact, url = nuget_artifact(row["name"], row["version"])
                if row["url"] != url:
                    changed = True
                    row.update(artifact=artifact, url=url)
            if changed:
                write_rows(path, rows)
        if args.action != "discover":
            candidates = [row for row in rows if row["selected"]]
            if args.limit is not None:
                candidates = candidates[:args.limit]
            collect(args.ecosystem, candidates, args.workers, args.retry_errors, set(args.retry_package), stop)


if __name__ == "__main__":
    main()
