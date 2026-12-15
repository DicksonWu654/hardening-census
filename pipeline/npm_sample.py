import argparse
import concurrent.futures
import datetime
import fcntl
import gzip
import http.client
import io
import json
import re
import sys
import tarfile
import zipfile
from collections import Counter, defaultdict
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
from npm_fetch import (
    HTTPStatus, artifact_id, disk_check, download, filename, inventory,
    json_response, package_name, public_url, request, scratch_artifact,
)


ROOT = Path(__file__).resolve().parents[1]
RANKING = "https://packages.ecosyste.ms/api/v1/registries/npmjs.org/packages?sort=downloads&order=desc&per_page=1000"
DOWNLOADS = "https://api.npmjs.org/downloads/point/"
REGISTRY = "https://registry.npmjs.org/"
PAGE_SIZE = 1000
PLATFORM_NAME = re.compile(r"(?:^|[/_-])(?:linux[-_](?:x64|x86_64|amd64)|(?:x64|x86_64|amd64)[-_](?:unknown[-_])?linux)(?:$|[-_.])", re.I)
PLATFORM_ANY = re.compile(r"(?:^|[/_-])(?:linux(?:musl)?|win32|windows|darwin|freebsd|android|openbsd|netbsd|sunos|aix|osx|wasm32)(?:[-_]|$)", re.I)
PREBUILD_PATH = re.compile(r"(?:^|/)prebuilds/linux[-_]x64(?:/[^/]+)?\.node$")
GITHUB = re.compile(r"github\.com[:/]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")
VERSION = re.compile(r"v?(\d+\.\d+\.\d+(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?)\Z")
NODE_ABIS = (153, 147, 141, 137, 131, 127, 120, 115, 111, 108, 102, 93, 88, 83, 79, 72, 67, 64, 59, 57, 51, 48, 46)
ASSET_EXTENSION = re.compile(r"\.(?:tar\.gz|tgz|tar|zip|node|so|gz|xz|bz2|br)$", re.I)
CHECKPOINT_ERRORS = {"error", "partial", "unresolved_installer", "source_only"}
SAMPLE_ERRORS = (ValueError, OSError, HTTPStatus, EOFError, http.client.HTTPException,
                 tarfile.TarError, zipfile.BadZipFile)
MISSING_STATUS = {404, 410}


def read_jsonl(path):
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as source:
        return [json.loads(line) for line in source if line.strip()]


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".new")
    with temporary.open("w", encoding="utf-8") as output:
        for row in rows:
            output.write(json.dumps(row, ensure_ascii=True, separators=(",", ":")) + "\n")
    temporary.replace(path)


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".new")
    temporary.write_text(json.dumps(value, ensure_ascii=True, indent=2) + "\n")
    temporary.replace(path)


def ranking_page(address):
    def consume(response):
        compressed = response.getheader("Content-Encoding") == "gzip"
        source = gzip.GzipFile(fileobj=response) if compressed else response
        reader = io.TextIOWrapper(source, encoding="utf-8")
        decoder = json.JSONDecoder()
        buffer = reader.read(65536).lstrip()
        if not buffer.startswith("["):
            raise ValueError("ecosyste.ms did not return a JSON array")
        buffer = buffer[1:].lstrip()
        selected = []
        while True:
            if buffer.startswith("]"):
                return selected
            try:
                entry, end = decoder.raw_decode(buffer)
            except json.JSONDecodeError:
                chunk = reader.read(65536)
                if not chunk or len(buffer) > 32 * 1024**2:
                    raise
                buffer += chunk
                continue
            selected.append({key: entry.get(key) for key in (
                "name", "downloads", "downloads_period", "last_synced_at",
            )})
            buffer = buffer[end:].lstrip()
            while not buffer:
                buffer = reader.read(65536).lstrip()
                if not buffer:
                    raise ValueError("truncated ranking response")
            if buffer.startswith(","):
                buffer = buffer[1:].lstrip()
                if not buffer:
                    buffer = reader.read(65536).lstrip()
    return request(address, consume=consume, gzip=True)


def collect_pages(args):
    pages = list(range(1, (args.pool + PAGE_SIZE - 1) // PAGE_SIZE + 1))

    def page(number):
        path = args.state / f"ecosystems-{number:03}.json"
        if path.exists():
            return json.loads(path.read_text())
        entries = ranking_page(f"{RANKING}&page={number}")
        if len(entries) != PAGE_SIZE:
            raise ValueError(f"ecosyste.ms page {number} returned {len(entries)} entries")
        write_json(path, entries)
        print(f"ecosyste.ms page {number}: {len(entries)} names", flush=True)
        return entries

    with concurrent.futures.ThreadPoolExecutor(args.jobs) as executor:
        entries = [entry for page_rows in executor.map(page, pages) for entry in page_rows]
    names = {}
    for index, entry in enumerate(entries, 1):
        try:
            name = package_name(entry["name"])
        except ValueError:
            continue
        names.setdefault(name, {"source_rank": index, **entry})
    return dict(list(names.items())[:args.pool]), len(entries)


def download_counts(names, args):
    path = args.state / "downloads.jsonl"
    cached = {row["package"]: row for row in read_jsonl(path)}
    unscoped = [name for name in names if "/" not in name and name not in cached]
    scoped = [(name,) for name in names if "/" in name and name not in cached]
    chunks = [tuple(unscoped[index:index + 128]) for index in range(0, len(unscoped), 128)] + scoped
    date_path = args.state / "ranking-window.json"
    if date_path.exists():
        window = json.loads(date_path.read_text())
    else:
        reference = json_response(DOWNLOADS + "last-week/lodash")
        window = {key: reference[key] for key in ("start", "end")}
        window["retrieved_at"] = datetime.datetime.now(datetime.UTC).isoformat()
        write_json(date_path, window)
    period = f"{window['start']}:{window['end']}"

    def counts(chunk):
        endpoint = ",".join(quote(name, safe="@/") for name in chunk)
        try:
            response = json_response(DOWNLOADS + period + "/" + endpoint)
        except HTTPStatus as error:
            if error.status not in MISSING_STATUS:
                raise
            response = {}
        if len(chunk) == 1 and "package" in response:
            response = {response["package"]: response}
        rows = []
        for name in chunk:
            result = response.get(name) or {}
            count = result.get("downloads")
            if count is not None and (result.get("start"), result.get("end")) != (window["start"], window["end"]):
                raise ValueError(f"unexpected download date for {name}")
            rows.append({"package": name, "weekly_downloads": count})
        return rows

    with path.open("a", encoding="utf-8") as output, concurrent.futures.ThreadPoolExecutor(args.jobs) as executor:
        for index, rows in enumerate(executor.map(counts, chunks), 1):
            for row in rows:
                cached[row["package"]] = row
                output.write(json.dumps(row) + "\n")
            if index % 250 == 0 or index == len(chunks):
                output.flush()
                print(f"npm downloads: {index}/{len(chunks)} requests, {len(cached)} names", flush=True)
    return cached, window


def ranking(args):
    target = args.state / "universe.jsonl"
    metadata = args.state / "universe-source.json"
    if target.exists() and metadata.exists():
        previous = json.loads(metadata.read_text())
        if (previous["requested_universe"], previous["requested_pool"]) != (args.limit, args.pool):
            raise ValueError("use a separate --state directory for a different universe size")
        return read_jsonl(target)
    names, raw_entries = collect_pages(args)
    counts, window = download_counts(names, args)
    eligible = sorted((row for name, row in counts.items()
                       if name in names and row["weekly_downloads"] is not None),
                      key=lambda row: (-row["weekly_downloads"], row["package"]))
    universe = [{"rank": rank, "name": row["package"], "weekly_downloads": row["weekly_downloads"],
                 "source_rank": names[row["package"]]["source_rank"]}
                for rank, row in enumerate(eligible[:args.limit], 1)]
    provenance = {
        "ranking_source": RANKING, "ranking_periods": dict(Counter(
            entry["downloads_period"] for entry in names.values() if entry["downloads_period"] is not None)),
        "download_counts_source": DOWNLOADS + "last-week",
        "requested_universe": args.limit, "requested_pool": args.pool, "ranking_rows": raw_entries,
        "candidate_names": len(names), "confirmed_counts": len(eligible),
        "missing_counts": len(names) - len(eligible), "universe": len(universe), **window,
    }
    write_jsonl(target, universe)
    write_json(metadata, provenance)
    print(json.dumps(provenance), flush=True)
    return universe


def registry_metadata(name, version="latest"):
    address = REGISTRY + quote(package_name(name), safe="@") + "/" + quote(version, safe="")
    metadata = json_response(address, limit=16 * 1024**2)
    if not isinstance(metadata, dict) or metadata.get("name") != name or not VERSION.fullmatch(metadata.get("version") or ""):
        raise ValueError(f"unexpected registry response for {name}@{version}")
    return metadata


def object_value(metadata, field):
    value = metadata.get(field)
    return value if isinstance(value, dict) else {}


def repository(metadata):
    value = metadata.get("repository")
    if isinstance(value, dict):
        value = value.get("url")
    if not isinstance(value, str):
        return None
    value = value.removeprefix("git+")
    match = GITHUB.search(value)
    if match:
        return f"https://github.com/{match[1]}/{match[2].removesuffix('.git')}"
    if value.startswith("github:"):
        return "https://github.com/" + value.removeprefix("github:")
    if "/" in value and ":" not in value and value.count("/") == 1:
        return "https://github.com/" + value
    return value


def registry_artifact(metadata):
    dist = object_value(metadata, "dist")
    if not isinstance(dist.get("tarball"), str):
        raise ValueError(f"missing registry tarball for {metadata['name']}@{metadata['version']}")
    return {
        "artifact_package": metadata["name"], "version": metadata["version"],
        "download_url": dist["tarball"], "size": None, "sha256": None,
        "integrity": dist.get("integrity"), "sha1": dist.get("shasum"),
        "asset_type": "registry", "repository_url": repository(metadata),
        **({"nested_zip": True} if metadata["name"] == "ibm_db" else {}),
    }


def release_artifact(metadata, url, mechanism, runtime=None, abi=None):
    return {
        "artifact_package": metadata["name"], "version": metadata["version"], "download_url": url,
        "asset_type": "release", "size": None, "sha256": None, "integrity": None, "sha1": None,
        "repository_url": repository(metadata), "mechanism": mechanism,
        "runtime": runtime, "abi": abi,
    }


def inspect_artifact(artifact, tmp):
    with scratch_artifact(tmp, artifact["artifact_package"]) as scratch:
        path = scratch / "download"
        artifact["size"], artifact["sha256"] = download(artifact, path)
        artifact["artifact_filename"] = filename(artifact)
        return inventory(path, raw_name=artifact["artifact_filename"], nested=artifact.get("nested_zip", False))


def platform_candidates(metadata):
    optional = metadata.get("optionalDependencies")
    if not isinstance(optional, dict):
        return []
    platform = [name for name in optional if PLATFORM_ANY.search(name)]
    if len(platform) < 2:
        return []
    return [(name, optional[name]) for name in optional
            if PLATFORM_NAME.search(name) and "musl" not in name.lower()]


def pick_platform(name, requirement):
    if not isinstance(requirement, str):
        raise ValueError(f"invalid platform requirement for {name}")
    alias = re.fullmatch(r"npm:((?:@[^/]+/)?[^@]+)@(.+)", requirement)
    if alias:
        name, requirement = alias.groups()
    requirement = requirement.strip()
    match = VERSION.fullmatch(requirement.removeprefix("=").strip())
    if match:
        return registry_metadata(name, match[1])
    packument = json_response(REGISTRY + quote(package_name(name), safe="@"))
    versions = packument.get("versions", {})
    if not versions:
        raise ValueError(f"missing versions for {name}")
    from packaging.version import InvalidVersion, Version

    def version_key(text):
        try:
            return Version(text)
        except InvalidVersion:
            return Version("0.dev0")

    requested = re.fullmatch(r"([~^]|>=)?\s*(\d+)(?:\.(\d+|x|\*))?(?:\.(\d+|x|\*))?(-[0-9A-Za-z.-]+)?", requirement)
    if requirement in {"*", "latest"}:
        return versions[packument["dist-tags"]["latest"]]
    if not requested:
        raise ValueError(f"unsupported platform version requirement {requirement!r}")
    operator, major, minor, patch, prerelease = requested.groups()
    major = int(major)
    minor = int(minor) if minor and minor.isdigit() else None
    patch = int(patch) if patch and patch.isdigit() else None
    lower = version_key(f"{major}.{minor or 0}.{patch or 0}{prerelease or ''}")
    if operator == ">=":
        upper = None
    elif operator == "~" and minor is not None or operator == "^" and major == 0 and minor:
        upper = Version(f"{major}.{minor + 1}.0")
    elif operator == "^" and major == 0 and minor == 0 and patch is not None:
        upper = Version(f"0.0.{patch + 1}")
    elif operator is None and minor is not None:
        upper = Version(f"{major}.{minor + 1}.0")
    else:
        upper = Version(f"{major + 1}.0.0")
    matching = [version for version in versions if version_key(version) >= lower
                and (upper is None or version_key(version) < upper)
                and (not version_key(version).is_prerelease or
                     (prerelease and version_key(version).release == lower.release))]
    if not matching:
        raise ValueError(f"no version of {name} matches {requirement!r}")
    return versions[max(matching, key=version_key)]


def is_linux_platform(metadata):
    return all(not metadata.get(field) or (
        f"!{value}" not in metadata[field] and (value in metadata[field] or
        all(item.startswith("!") for item in metadata[field]))
    ) for field, value in (("os", "linux"), ("cpu", "x64"), ("libc", "glibc")))


class ReleaseHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []

    def handle_starttag(self, tag, attributes):
        if tag == "a":
            href = dict(attributes).get("href")
            if href and "/releases/download/" in href:
                self.assets.append(urljoin("https://github.com", href))


def github_project(metadata):
    address = repository(metadata) or ""
    if not address.startswith("https://github.com/"):
        address = object_value(metadata, "binary").get("host") or ""
    match = GITHUB.search(address)
    return f"https://github.com/{match[1]}/{match[2].removesuffix('.git')}" if match else None


@lru_cache(maxsize=512)
def github_assets(project, tag):
    parser = ReleaseHTML()
    address = f"{project}/releases/expanded_assets/{quote(tag, safe='')}"
    try:
        body = request(address, consume=lambda response: response.read(8 * 1024**2))
    except HTTPStatus as error:
        if error.status in MISSING_STATUS:
            return ()
        raise
    parser.feed(body.decode("utf-8", errors="replace"))
    return tuple(dict.fromkeys(parser.assets))


def asset_rank(address):
    path = unquote(urlsplit(address).path).rsplit("/", 1)[-1].lower()
    if not ASSET_EXTENSION.search(path) or not PLATFORM_NAME.search(path) or "musl" in path:
        return None
    if re.search(r"(?:^|[-_.])(?:electron|nw|node-webkit)(?:[-_.]|$)", path):
        return None
    match = re.search(r"(?:^|[-_.])(node|napi)[-_.]?v?(\d+)(?:[-_.]|$)", path)
    if not match:
        implicit = re.search(r"linux[-_](?:x64|x86_64|amd64)[-_](\d+)(?:[-_.]|$)", path)
        return (2, int(implicit[1]), "node") if implicit else (0, 0, None)
    runtime, abi = match.groups()
    return (2 if runtime == "node" else 1), int(abi), runtime


def expand_template(template, values):
    return re.sub(r"\{([^{}]+)\}", lambda match: str(values[match[1]]), template)


def templated_packages(metadata, mechanism):
    binary = object_value(metadata, "binary")
    if not isinstance(binary.get("host"), str):
        return
    host = binary["host"]
    if host.startswith("http://"):
        host = "https://" + host.removeprefix("http://")
    public_url(host)
    module = binary.get("module_name", metadata["name"].rsplit("/", 1)[-1])
    prebuild_install = mechanism == "prebuild-install"
    fallback = ("{name}-v{version}-{runtime}-v{abi}-{platform}{libc}-{arch}.tar.gz" if prebuild_install
                else "{module_name}-v{version}-{node_abi}-{platform}-{arch}.tar.gz")
    package_template = binary.get("package_name") or fallback
    remote_template = binary.get("remote_path") or ""
    variables = host + remote_template + package_template
    raw_napi = binary.get("napi_versions")
    napi = sorted({n for n in raw_napi if isinstance(n, int)}, reverse=True) if isinstance(raw_napi, list) else []
    if prebuild_install and napi:
        targets = [("napi", n) for n in napi]
    elif not any(text in variables for text in ("{node_abi}", "{node_napi_label}", "{node_abi_napi}",
                                                "{napi_build_version}", "{abi}")):
        targets = [(None, None)]
    elif napi and any(text in variables for text in ("{node_napi_label}", "{node_abi_napi}", "{napi_build_version}")):
        targets = [("napi", n) for n in napi]
    else:
        targets = [("node", n) for n in NODE_ABIS]
    version = metadata["version"]
    version_match = re.match(r"(\d+)\.(\d+)\.(\d+)", version)
    major, minor, patch = version_match.groups()
    for runtime, abi in targets:
        node_label = f"node-v{abi}"
        abi_label = f"napi-v{abi}" if runtime == "napi" else node_label
        values = {
            "name": metadata["name"].rsplit("/", 1)[-1] if prebuild_install else metadata["name"],
            "version": version, "module_name": module, "runtime": runtime or "node",
            "abi": abi or "", "tag_prefix": "v", "toolset": "",
            "platform": "linux", "target_platform": "linux", "arch": "x64", "target_arch": "x64",
            "libc": "" if prebuild_install else "glibc",
            "node_abi": (abi or "") if prebuild_install else (node_label if runtime != "napi" else "napi"),
            "node_napi_label": abi_label, "node_abi_napi": "napi" if runtime == "napi" else node_label,
            "napi_build_version": abi if runtime == "napi" else "",
            "napi_version": abi if runtime == "napi" else "",
            "configuration": "Release", "major": major, "minor": minor, "patch": patch,
            "prerelease": version.partition("-")[2].split("+", 1)[0], "build": version.partition("+")[2],
        }
        try:
            base = expand_template(host, values).rstrip("/") + "/"
            remote = expand_template(remote_template, values).strip("/")
            package = expand_template(package_template, values).lstrip("/")
        except KeyError as error:
            raise ValueError(f"unsupported node-pre-gyp template field {error.args[0]!r}") from error
        url = urljoin(base, "/".join(part for part in (remote, package) if part))
        yield release_artifact(metadata, url, mechanism, runtime, abi)


def install_mechanisms(metadata, binding_gyp):
    deps = {name for field in ("dependencies", "optionalDependencies")
            for name in object_value(metadata, field)}
    scripts = object_value(metadata, "scripts")
    lifecycle = " ".join(str(scripts.get(name) or "") for name in ("preinstall", "install", "postinstall"))
    if "install-artifact-from-github" in deps or "install-from-cache" in lifecycle or metadata["name"] == "node-sass":
        return "other_install_release"
    binary = object_value(metadata, "binary")
    if binary.get("host"):
        if "@mapbox/node-pre-gyp" in deps or "@mapbox/node-pre-gyp" in lifecycle:
            return "@mapbox/node-pre-gyp"
        if "prebuild-install" in deps or re.search(r"\bprebuild-install\b", lifecycle):
            return "prebuild-install"
        return "node-pre-gyp"
    uses_installer = binding_gyp or metadata.get("gypfile") is True or lifecycle.strip()
    if (uses_installer and "prebuild-install" in deps) or re.search(r"\bprebuild-install\b", lifecycle):
        return "prebuild-install"
    if (uses_installer and "node-pre-gyp" in deps) or re.search(r"\bnode-pre-gyp\b", lifecycle):
        return "@mapbox/node-pre-gyp" if "@mapbox/node-pre-gyp" in deps else "node-pre-gyp"
    if uses_installer and "@mapbox/node-pre-gyp" in deps:
        return "@mapbox/node-pre-gyp"
    return None


def release_candidates(metadata, mechanism):
    if mechanism != "other_install_release":
        yield from templated_packages(metadata, mechanism)
    project = github_project(metadata)
    if not project:
        return
    version = metadata["version"]
    for tag in (f"v{version}", version):
        ranked = [(asset_rank(address), address) for address in github_assets(project, tag)]
        for (priority, abi, runtime), address in sorted(
            (item for item in ranked if item[0]), key=lambda item: item[0][:2], reverse=True,
        ):
            yield release_artifact(metadata, address, mechanism, runtime, abi or None)


def install_package_json(metadata, contents):
    package = {**metadata, **contents}
    package.update(name=metadata["name"], version=metadata["version"])
    if (package["name"] in {"@tensorflow/tfjs-node", "@tensorflow/tfjs-node-gpu"} and
            object_value(package, "binary").get("host") == "https://storage.googleapis.com/tf-builds/pre-built-binary"):
        kind = "GPU" if package["name"].endswith("-gpu") else "CPU"
        package["binary"] = {**package["binary"], "package_name": kind + "-{platform}-{version}.tar.gz"}
    return package


def add_evidence(artifact, proof):
    artifact["native_files"] = proof["native"]
    artifact["unpacked_size"] = proof["unpacked_size"]
    return artifact


def classify(candidate, args):
    name = candidate["name"]
    metadata = registry_metadata(name)
    artifact = registry_artifact(metadata)
    proof = inspect_artifact(artifact, args.tmp)
    package = install_package_json(metadata, proof["package_json"])
    result = {**candidate, "version": metadata["version"], "repository_url": repository(metadata),
              "registry_url": artifact["download_url"], "binding_gyp": proof["binding_gyp"],
              "gypfile": package.get("gypfile") is True, "artifacts": [], "notes": []}
    artifacts = result["artifacts"]
    notes = result["notes"]
    platform = platform_candidates(package)
    for dependency, requirement in platform:
        try:
            target = pick_platform(dependency, requirement)
            if not is_linux_platform(target):
                continue
            selected = registry_artifact(target)
            target_proof = inspect_artifact(selected, args.tmp)
            if any(item["linux_x64"] for item in target_proof["native"]):
                selected["mechanism"] = "platform_package"
                artifacts.append(add_evidence(selected, target_proof))
        except SAMPLE_ERRORS as error:
            notes.append(f"{dependency}: {type(error).__name__}: {error}")

    elf = [item for item in proof["native"] if item["format"] == "ELF"]
    prebuilds = [item for item in elf if item["linux_x64"] and PREBUILD_PATH.search(item["path"])
                 and "musl" not in item["path"].lower()]
    if elf:
        artifact["mechanism"] = "prebuildify" if prebuilds else "other_bundled_elf"
        artifacts.append(add_evidence(artifact, proof))

    mechanism = install_mechanisms(package, proof["binding_gyp"])
    result["installer"] = mechanism
    if mechanism and not prebuilds and not any(item["mechanism"] == "platform_package" for item in artifacts):
        tried = set()
        try:
            for selected in release_candidates(package, mechanism):
                address = selected["download_url"]
                if address in tried:
                    continue
                tried.add(address)
                try:
                    target_proof = inspect_artifact(selected, args.tmp)
                except HTTPStatus as error:
                    if error.status in MISSING_STATUS:
                        continue
                    notes.append(f"{address}: {error}")
                    continue
                except SAMPLE_ERRORS as error:
                    notes.append(f"{address}: {type(error).__name__}: {error}")
                    continue
                if any(item["linux_x64"] for item in target_proof["native"]):
                    artifacts.append(add_evidence(selected, target_proof))
                    break
        except SAMPLE_ERRORS as error:
            notes.append(f"{mechanism}: {type(error).__name__}: {error}")
        result["release_urls_tried"] = len(tried)
    if artifacts:
        status = "partial" if notes else "native"
    elif notes:
        status = "error"
    elif proof["native"]:
        status = "non_elf_native"
    elif platform:
        status = "platform_without_target"
    elif mechanism:
        status = "unresolved_installer"
    elif result["binding_gyp"] or result["gypfile"]:
        status = "source_only"
    else:
        status = "no_native"
    return {**result, "status": status}


def build_manifest(universe, results, args):
    links = defaultdict(list)
    for row in results:
        for artifact in row.get("artifacts", []):
            links[artifact_id(artifact)].append((row, artifact))
    manifest = []
    for linked in links.values():
        linked.sort(key=lambda pair: (pair[1]["mechanism"] != "platform_package", pair[0]["rank"]))
        parent, artifact = linked[0]
        related = sorted({row["name"]: row for row, _ in linked}.values(), key=lambda row: row["rank"])
        direct = next((row for row in related if row["name"] == artifact["artifact_package"]), None)
        row = {
            "rank": parent["rank"], "parent_package": parent["name"], "parent_version": parent["version"],
            "weekly_downloads": parent["weekly_downloads"], **artifact,
            "repository_url": artifact["repository_url"] or parent["repository_url"],
            "artifact_rank": direct["rank"] if direct else None,
            "artifact_weekly_downloads": direct["weekly_downloads"] if direct else None,
            "related_packages": [
                {"name": row["name"], "rank": row["rank"], "weekly_downloads": row["weekly_downloads"]}
                for row in related
            ],
        }
        manifest.append(row)
    manifest.sort(key=lambda row: (row["rank"], row["artifact_package"], row["artifact_filename"]))
    write_jsonl(args.manifest, manifest)
    by_mechanism = defaultdict(set)
    for row in results:
        for artifact in row.get("artifacts", []):
            canonical = next(item[1] for item in links[artifact_id(artifact)])
            by_mechanism[canonical["mechanism"]].add(row["name"])
    stats = {
        "universe": len(universe), "classified": len(results), "artifacts": len(manifest),
        "package_statuses": dict(Counter(row["status"] for row in results)),
        "artifacts_by_mechanism": dict(Counter(row["mechanism"] for row in manifest)),
        "packages_by_mechanism": {key: len(value) for key, value in sorted(by_mechanism.items())},
        "native_packages": sum(bool(row.get("artifacts")) for row in results),
        "artifacts_with_linux_x64_elf": sum(
            any(item["linux_x64"] for item in row["native_files"]) for row in manifest),
    }
    write_json(args.state / "summary.json", stats)
    print(json.dumps(stats), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=20_000)
    parser.add_argument("--pool", type=int, default=25_000)
    parser.add_argument("--state", type=Path, default=ROOT / "logs/npm-sample")
    parser.add_argument("--tmp", type=Path, default=ROOT / "data/tmp/npm")
    parser.add_argument("--manifest", type=Path, default=ROOT / "data/manifests/npm.jsonl")
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=8)
    parser.add_argument("--rank-only", action="store_true")
    parser.add_argument("--inventory-only", action="store_true")
    parser.add_argument("--package", action="append", default=[])
    parser.add_argument("--retry-errors", action="store_true")
    parser.add_argument("--refresh", action="append", default=[])
    args = parser.parse_args()
    if not 1 <= args.limit <= args.pool:
        parser.error("expected 1 <= --limit <= --pool")
    if args.rank_only and args.inventory_only:
        parser.error("--rank-only and --inventory-only are mutually exclusive")
    if args.package and args.manifest.resolve() == ROOT / "data/manifests/npm.jsonl":
        parser.error("--package requires a separate --manifest")
    args.state = args.state.resolve()
    args.tmp = args.tmp.resolve()
    args.manifest = args.manifest.resolve()
    args.state.mkdir(parents=True, exist_ok=True)
    disk_check(ROOT / "data", args.jobs, extracting=False)
    phase = "ranking" if args.rank_only else "classification"
    with (args.state / f"{phase}.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if args.package:
            universe = [{"name": package_name(name), "rank": index, "weekly_downloads": None}
                        for index, name in enumerate(dict.fromkeys(args.package), 1)]
        elif args.inventory_only:
            names, _ = collect_pages(args)
            universe = [{"name": name, "rank": row["source_rank"], "weekly_downloads": None}
                        for name, row in names.items()]
        elif args.rank_only:
            universe = ranking(args)
        else:
            with (args.state / "ranking.lock").open("a") as ranking_lock:
                fcntl.flock(ranking_lock, fcntl.LOCK_EX)
                universe = ranking(args)
        if args.rank_only:
            return
        checkpoint = args.state / "classifications.jsonl"
        results = {row["name"]: row for row in read_jsonl(checkpoint)}
        refresh = set(args.refresh)
        pending = [row for row in universe if row["name"] in refresh or row["name"] not in results or
                   (args.retry_errors and results[row["name"]]["status"] in CHECKPOINT_ERRORS)]

        def one(candidate):
            try:
                return classify(candidate, args)
            except SAMPLE_ERRORS as error:
                if isinstance(error, HTTPStatus) and error.status in MISSING_STATUS:
                    status = "registry_missing"
                else:
                    status = "error"
                return {**candidate, "status": status, "artifacts": [],
                        "notes": [f"{type(error).__name__}: {error}"]}

        print(f"npm classification: {len(pending)} pending of {len(universe)}", flush=True)
        with checkpoint.open("a", encoding="utf-8", buffering=1) as output:
            with concurrent.futures.ThreadPoolExecutor(args.jobs) as executor:
                for start in range(0, len(pending), 128):
                    disk_check(ROOT / "data", args.jobs, extracting=False)
                    futures = [executor.submit(one, row) for row in pending[start:start + 128]]
                    for job in concurrent.futures.as_completed(futures):
                        row = job.result()
                        results[row["name"]] = row
                        output.write(json.dumps(row, ensure_ascii=True, separators=(",", ":")) + "\n")
                    print(f"npm classification: {min(start + 128, len(pending))}/{len(pending)} pending processed",
                          flush=True)
        if not args.inventory_only:
            build_manifest(universe, [{**results[row["name"]], **row} for row in universe], args)


if __name__ == "__main__":
    main()
