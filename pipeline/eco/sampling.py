import argparse
import base64
import fcntl
import gzip
import hashlib
import http.client
import io
import json
import math
import re
import sys
import tarfile
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import quote, urlencode

sys.dont_write_bytecode = True
PIPELINE = Path(__file__).resolve().parents[1]
sys.path.extend((str(PIPELINE), str(Path(__file__).resolve().parent)))
from fetchlib import read_json, request
from transport import Budget, get, paths, read_rows, write_rows

RUBY = "rubygems.org"
INDEX = "index.rubygems.org"
BREW = "formulae.brew.sh"
RUBY_SEARCH = f"https://{RUBY}/api/v1/search.json"
BREW_INSTALL = f"https://{BREW}/api/analytics/install/homebrew-core/365d.json"
BREW_FORMULAE = f"https://{BREW}/api/formula.json"
GEM_NAME = re.compile(r"[a-zA-Z0-9_.-]+")
GEM_PLATFORM = re.compile(r"[^\s-]+-(?:linux(?:-[^\s]+)?|darwin(?:-[^\s]+)?|mingw[^\s]*|mswin[^\s]*)")
NATIVE_NAME = re.compile(r"(?:\.so(?:\.\d+)*|\.dylib|\.dll|\.bundle|\.exe)$", re.I)
C_SOURCE = re.compile(r"\.(?:c|cc|cpp|cxx|c\+\+|m|mm|C)$")


def popularity(rank, name, count, metric, source, date, **extra):
    return dict(rank=rank, name=name, popularity=count, popularity_metric=metric,
                popularity_source=source, popularity_date=date, **extra)


def ruby_ranking(limit, pool):
    def page(number):
        url = f"{RUBY_SEARCH}?" + urlencode({"query": "*", "page": number})
        return read_json(url, RUBY)

    candidates = [row for page_rows in pool.map(page, range(1, math.ceil(limit / 30) + 2))
                  for row in page_rows]
    by_name = {row["name"]: row for row in candidates}
    ordered = sorted(by_name.values(), key=lambda row: (-row["downloads"], row["name"]))
    if len(ordered) < limit:
        raise ValueError(f"RubyGems search produced {len(ordered)} unique names for {limit} ranks")
    date = datetime.now(UTC).isoformat()
    return [popularity(rank, row["name"], row["downloads"], "lifetime RubyGems downloads",
                       f"{RUBY_SEARCH}?query=%2A", date, search_version=row["version"],
                       search_info=row.get("info"), search_platform=row["platform"],
                       repository_url=row.get("source_code_uri") or row.get("homepage_uri"),
                       registry_metadata=row.get("metadata", {}))
            for rank, row in enumerate(ordered[:limit], 1)]


def gem_versions(name):
    def consume(response):
        with gzip.GzipFile(fileobj=response) if response.getheader("Content-Encoding") == "gzip" else response as stream:
            for raw in stream:
                text = raw.decode("utf-8").strip()
                if not text or text == "---":
                    continue
                identity, _, rest = text.partition(" ")
                number, _, platform = identity.partition("-")
                metadata = dict(item.split(":", 1) for item in rest.partition("|")[2].split(",") if ":" in item)
                if "checksum" in metadata:
                    yield number, platform or "ruby", metadata["checksum"]

    return request(f"https://{INDEX}/info/{quote(name)}", INDEX,
                   lambda response: list(consume(response)), accept_encoding="gzip")


def ruby_version_key(version):
    tokens = re.findall(r"\d+|[a-zA-Z]+", version)
    return tuple((1, int(token)) if token.isdigit() else (0, token) for token in tokens)


def gem_url(name, version, platform):
    for value in (name, version, platform):
        if not GEM_NAME.fullmatch(value):
            raise ValueError(f"invalid gem coordinate {value!r}")
    suffix = "" if platform == "ruby" else f"-{platform}"
    artifact = f"{name}-{version}{suffix}.gem"
    return artifact, f"https://{RUBY}/downloads/{quote(artifact)}"


def gem_spec(name, version, sha256):
    _, url = gem_url(name, version, "ruby")

    def consume(response, full=False):
        registry_sha = response.headers.get("x-amz-meta-sha256")
        if registry_sha and base64.b64decode(registry_sha).hex() != sha256:
            raise ValueError(f"registry checksum differs from compact index for {name}")
        size = int(response.headers.get("content-range", "/0").rsplit("/", 1)[-1])
        size = size or int(response.headers.get("content-length", "0"))
        cap = 64 * 1024**2 if full else 1024**2
        payload = response.read(cap + 1)
        if len(payload) > cap:
            raise ValueError("gem metadata response exceeds read limit")
        if full and hashlib.sha256(payload).hexdigest() != sha256:
            raise ValueError("gem checksum mismatch during metadata lookup")
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r|") as package:
            for item in package:
                if item.name == "metadata.gz" and item.isfile():
                    with gzip.GzipFile(fileobj=package.extractfile(item)) as spec:
                        raw = spec.read(16_777_217)
                    if len(raw) > 16_777_216:
                        raise ValueError("oversized gem specification")
                    return raw.decode("utf-8", "replace"), size
        raise ValueError("missing metadata.gz")

    for length in (32_768, 1_048_576):
        try:
            return get(url, {RUBY}, consume, headers={"Range": f"bytes=0-{length - 1}"}, statuses=(200, 206))
        except (ValueError, tarfile.ReadError, EOFError) as error:
            if isinstance(error, ValueError) and str(error) != "missing metadata.gz":
                raise
    return get(url, {RUBY}, lambda response: consume(response, full=True))


def spec_entries(spec, field):
    match = re.search(rf"^{field}: *(.*)\n((?:[ \t]*- [^\n]*\n)*)", spec, re.M)
    if not match:
        raise ValueError(f"gem specification lacks {field}")
    value, entries = match.groups()
    if value.strip() == "[]":
        return []
    if not entries or value.strip():
        raise ValueError(f"unrecognized gem specification {field} representation")
    return [line.strip()[2:].strip("\"'") for line in entries.splitlines()]


def ruby_one(row):
    name = row["name"]
    versions = gem_versions(name)
    stable = [number for number, _, _ in versions if not re.search(r"[a-zA-Z]", number)]
    version = (max(stable, key=ruby_version_key) if stable else
               read_json(f"https://{RUBY}/api/v1/gems/{quote(name)}.json", RUBY)["version"])
    variants = {platform: digest for number, platform, digest in versions if number == version}
    if not variants:
        raise ValueError(f"{name} {version} is missing from the compact index")
    selected = {platform for platform in variants if GEM_PLATFORM.fullmatch(platform)}
    row = dict(row, version=version, available_platforms=sorted(variants), source_extensions=[],
               source_c_files=[], source_native_filenames=[], build_tool_evidence=[])
    source_size = None
    if "ruby" in variants:
        spec, source_size = gem_spec(name, version, variants["ruby"])
        extensions = spec_entries(spec, "extensions")
        files = spec_entries(spec, "files")
        parents = {str(Path(path).parent) for path in extensions}
        c_files = [path for path in files if C_SOURCE.search(path)
                   and any(parent == "." or path.startswith(parent + "/") for parent in parents)]
        native = [path for path in files if NATIVE_NAME.search(path)]
        evidence = sorted(set(re.findall(r"(?im)^.*rake-compiler(?:-dock)?.*$", spec)))[:8]
        row.update(source_extensions=extensions, source_c_files=c_files,
                   source_native_filenames=native, build_tool_evidence=evidence)
        if extensions or native:
            selected.add("ruby")
    artifacts = []
    for platform in sorted(selected):
        artifact, url = gem_url(name, version, platform)
        artifacts.append(dict(
            **row, platform=platform, artifact=artifact, url=url, sha256=variants[platform],
            size=source_size if platform == "ruby" else None,
            build_method=("publisher-provided RubyGems platform gem" if platform != "ruby"
                          else "RubyGems extension hooks run on the user's system at install time"
                          if row["source_extensions"] else None),
        ))
    return row, artifacts


def count(value):
    return int(value.replace(",", ""))


def brew_inventory(limit, mac_limit):
    payload = read_json(BREW_INSTALL, BREW)
    formulae = {row["name"]: row for row in read_json(BREW_FORMULAE, BREW)}
    candidates = [(name, count(item["count"]))
                  for name, items in payload["formulae"].items() if name in formulae
                  for item in items if item["formula"] == name]
    candidates.sort(key=lambda row: (-row[1], row[0]))
    mac_preference = ("arm64_golden_gate", "arm64_tahoe", "arm64_sequoia", "arm64_sonoma",
                      "arm64_ventura", "arm64_monterey", "arm64_big_sur")
    for rank, (name, installs) in enumerate(candidates[:limit], 1):
        formula = formulae[name]
        version = formula["versions"]["stable"]
        if version and formula["revision"]:
            version += f"_{formula['revision']}"
        stable = (formula.get("bottle") or {}).get("stable") or {}
        stable_source = formula["urls"].get("stable") or {}
        tag_url = f"https://github.com/Homebrew/homebrew-core/blob/{formula['tap_git_head']}/{formula['ruby_source_path']}"
        project_repo = (formula["urls"].get("head") or {}).get("url")
        if not project_repo and stable_source.get("tag"):
            project_repo = stable_source.get("url")
        files = stable.get("files", {})
        mac = next((tag for tag in mac_preference if tag in files), None)
        if mac is None:
            mac = next(iter(sorted(tag for tag in files if tag.startswith("arm64_") and tag != "arm64_linux")), None)
        tags = [tag for tag in ("x86_64_linux", mac if rank <= mac_limit else None) if tag in files]
        row = popularity(
            rank, name, installs, "365-day Homebrew/core stable formula installs",
            BREW_INSTALL, payload["end_date"], popularity_start_date=payload["start_date"],
            version=version, available_platforms=sorted(files), mac_requested=rank <= mac_limit,
            repository_url=project_repo or "https://github.com/Homebrew/homebrew-core",
            upstream_repository_url=project_repo, upstream_source_url=stable_source.get("url"),
            homepage=formula["homepage"], formula_api=f"https://{BREW}/api/formula/{quote(name)}.json",
            formula_source_url=tag_url,
        )
        rebuild = stable.get("rebuild", 0)
        artifacts = [dict(
            **row, artifact=f"{name}-{version}.{tag}.bottle{'.' + str(rebuild) if rebuild else ''}.tar.gz",
            platform=tag, url=files[tag]["url"], sha256=files[tag]["sha256"], size=None,
            bottle_rebuild=rebuild, build_method="Homebrew/core central bottle CI",
        ) for tag in tags]
        yield row, artifacts


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ecosystem", choices=("rubygems", "homebrew"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--retry-inventory", action="store_true")
    parser.add_argument("--mac-limit", type=int, default=200)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    results, manifest = paths(args.ecosystem)
    with (results / "collect.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        sample(args, results, manifest)


def sample(args, results, manifest):
    ranking = results / "ranking.jsonl"
    inventory = results / "inventory.jsonl"
    budget = Budget()
    budget.check()
    if manifest.exists() and inventory.exists() and (not args.retry_inventory or args.ecosystem == "homebrew"):
        print(f"Existing inventory at {inventory}")
        return
    limit = args.limit or (5000 if args.ecosystem == "rubygems" else 1000)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        if args.ecosystem == "homebrew":
            pairs = list(brew_inventory(limit, args.mac_limit))
        else:
            if not ranking.exists():
                write_rows(ranking, ruby_ranking(limit, pool))
            ranked = list(read_rows(ranking))
            cache = results / "inventory-progress.jsonl"
            artifacts_by_name = {}
            if manifest.exists():
                for artifact in read_rows(manifest):
                    artifacts_by_name.setdefault(artifact["name"], []).append(artifact)
            saved = {row["name"]: (row, artifacts_by_name.get(row["name"], []))
                     for row in read_rows(inventory)} if manifest.exists() else {}
            for row, artifacts in read_rows(cache):
                if row["name"] not in saved or saved[row["name"]][0].get("inventory_error"):
                    saved[row["name"]] = row, artifacts

            def inspect(row):
                if row["name"] in saved and not saved[row["name"]][0].get("inventory_error"):
                    return saved[row["name"]]
                try:
                    return ruby_one(row)
                except (ValueError, OSError, RuntimeError, http.client.HTTPException, tarfile.TarError) as error:
                    return dict(row, inventory_error=str(error)), []

            pairs = []
            with cache.open("a", encoding="utf-8") as progress:
                for row, artifacts in pool.map(inspect, ranked):
                    pairs.append((row, artifacts))
                    if (row, artifacts) != saved.get(row["name"]):
                        progress.write(json.dumps((row, artifacts), ensure_ascii=True) + "\n")
                        progress.flush()
                    if len(pairs) % 250 == 0:
                        print(f"RubyGems inventory {len(pairs)}/{len(ranked)}", flush=True)
    write_rows(inventory, (row for row, _ in pairs))
    write_rows(manifest, (item for _, artifacts in pairs for item in artifacts))
    errors = [(row["name"], row["inventory_error"]) for row, _ in pairs if "inventory_error" in row]
    print(f"{args.ecosystem}: {len(pairs)} packages, {sum(len(a) for _, a in pairs)} artifacts, "
          f"{len(errors)} inventory errors")
    for name, error in errors:
        print(f"{name}: {error}")
    if not errors and args.ecosystem == "rubygems":
        cache.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
