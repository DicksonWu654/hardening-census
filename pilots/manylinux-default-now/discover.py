import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import tarfile
import time
import tomllib
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen

from packaging.utils import InvalidWheelFilename, parse_wheel_filename
from packaging.version import InvalidVersion, Version

ROOT = Path(__file__).resolve().parent
USER_AGENT = "hardening-census/0.1"
PLATFORM = re.compile(r"manylinux(?:1|2010|2014|_\d+_\d+)_x86_64\Z")
MARKER = re.compile(r"\bcibuildwheel\b|\bCIBW_[A-Z_]+\b")


def request(url):
    for attempt in range(4):
        try:
            return urlopen(Request(url, headers={"User-Agent": USER_AGENT}), timeout=30)
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 3:
                raise
            time.sleep(max(2 ** attempt, min(int(error.headers.get("Retry-After", 0)), 90)))
        except (URLError, TimeoutError):
            if attempt == 3:
                raise
            time.sleep(2 ** attempt)


def read_json(url):
    with request(url) as response:
        return json.load(response)


def manylinux_wheel(asset):
    if asset["yanked"] or asset["packagetype"] != "bdist_wheel":
        return False
    try:
        _, _, _, tags = parse_wheel_filename(asset["filename"])
    except InvalidWheelFilename:
        return False
    for tag in tags:
        if not PLATFORM.fullmatch(tag.platform):
            continue
        if tag.interpreter == "cp313" and tag.abi in {"cp313", "abi3", "none"}:
            return True
        if tag.abi == "abi3" and re.fullmatch(r"cp3(?:[2-9]|1[0-3])", tag.interpreter):
            return True
        if tag.interpreter in {"py3", "py313"} and tag.abi == "none":
            return True
    return False


def repositories(urls):
    def priority(key):
        return (not bool(re.search(r"source|repo|code", key, re.I)), key.lower())

    repos = []
    for key in sorted(urls, key=priority):
        parsed = urlsplit(urls[key])
        if parsed.scheme != "https" or parsed.hostname != "github.com":
            continue
        parts = parsed.path.strip("/").split("/")
        if len(parts) < 2 or not all(re.fullmatch(r"[\w.-]+", part, re.ASCII) for part in parts[:2]):
            continue
        if parts[0] in {"orgs", "sponsors", "topics", "users"}:
            continue
        repo = "/".join(parts[:2]).removesuffix(".git")
        if repo not in repos:
            repos.append(repo)
    return repos


def tag_commit(repo, name, version):
    prefixes = ("v", "", f"{name}-", f"{name}_", "core-v", "release-", "Release_")
    possibilities = [f"refs/tags/{prefix}{version}" for prefix in prefixes]
    possibilities += [f"refs/tags/{name}/v{version}", f"refs/tags/{name}/{version}"]
    possibilities += [f"refs/tags/rel_{version.replace('.', '_')}", f"refs/tags/apache-arrow-{version}"]
    remote = f"https://github.com/{repo}.git"
    refs = [ref for tag in possibilities for ref in (tag, tag + "^{}")]
    completed = subprocess.run(
        ["git", "-c", f"http.userAgent={USER_AGENT}", "ls-remote", "--tags", remote, *refs],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=40,
        env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
    )
    if completed.returncode:
        raise RuntimeError(completed.stderr.strip()[:500])
    values = {ref: sha for sha, ref in (line.split("\t") for line in completed.stdout.splitlines())}
    for tag in possibilities:
        if tag in values:
            return tag.removeprefix("refs/tags/"), values.get(tag + "^{}", values[tag])
    return None, None


def configs(repo, commit):
    paths = {}
    url = f"https://codeload.github.com/{repo}/tar.gz/{commit}"
    with request(url) as response, tarfile.open(fileobj=response, mode="r|gz") as archive:
        for member in archive:
            path = member.name.partition("/")[2]
            if not member.isfile() or member.size > 512 * 1024:
                continue
            is_toml = path.endswith(".toml") and (
                path.rsplit("/", 1)[-1] == "pyproject.toml" or "cibuildwheel" in path
            )
            is_ci = path.endswith((".yml", ".yaml")) and (
                path.startswith((".github/", ".circleci/"))
                or path in {".gitlab-ci.yml", "azure-pipelines.yml", "appveyor.yml", ".travis.yml"}
                or path.startswith((".ci/", "ci/"))
            )
            if not is_toml and not is_ci:
                continue
            content = archive.extractfile(member).read().decode("utf-8", errors="replace")
            matches = [
                {"line": i, "text": line.strip()}
                for i, line in enumerate(content.splitlines(), 1)
                if MARKER.search(line)
            ]
            if not matches:
                continue
            paths[path] = {"matches": matches}
            if is_toml:
                try:
                    decoded = tomllib.loads(content)
                except tomllib.TOMLDecodeError:
                    continue
                paths[path]["options"] = decoded.get("tool", {}).get("cibuildwheel", {})
    return paths


def stable_releases(releases):
    for version, files in releases.items():
        try:
            parsed = Version(version)
        except InvalidVersion:
            continue
        if not parsed.is_prerelease and any(not f["yanked"] for f in files):
            yield parsed, version, files


def inspect(candidate):
    record = {k: candidate[k] for k in ("rank", "name", "downloads", "snapshot_date")}
    hint = candidate.get("attribution") or {}
    record["census_cibuildwheel_hint"] = hint.get("uses_cibuildwheel")
    try:
        data = read_json(f"https://pypi.org/pypi/{quote(record['name'], safe='')}/json")
        _, version, files = max(stable_releases(data["releases"]), key=lambda release: release[0])
        record["version"] = version
        wheels = [f for f in files if manylinux_wheel(f)]
        if not wheels:
            return {**record, "screen": "no_cp313_manylinux_x86_64_wheel"}
        record["published_wheel"] = min(wheels, key=lambda f: (f["size"], f["filename"]))["filename"]
        info = data["info"]
        if info["version"] != version:
            info = read_json(f"https://pypi.org/pypi/{quote(record['name'], safe='')}/{quote(version, safe='')}/json")["info"]
        urls = dict(info.get("project_urls") or {})
        urls["homepage"] = info.get("home_page") or ""
        urls.update({f"frozen {key}": value for key, value in candidate["project_urls"].items()})
        urls["census repository"] = hint.get("repository_url") or ""
        repos = repositories(urls)
        if not repos:
            return {**record, "screen": "github_repository_not_resolved", "project_urls": urls}
        errors = {}
        for repo in repos[:3]:
            try:
                tag, commit = tag_commit(repo, record["name"], version)
            except RuntimeError as error:
                errors[repo] = str(error)
                continue
            if tag:
                break
        else:
            return {**record, "screen": "release_tag_not_resolved", "repositories": repos, "repository_errors": errors}
        record.update(repository=f"https://github.com/{repo}", tag=tag, commit=commit)
        matches = configs(repo, commit)
        return {
            **record,
            "screen": "cibuildwheel_config_found" if matches else "cibuildwheel_config_not_found",
            "configuration": matches,
        }
    except (HTTPError, URLError, TimeoutError, RuntimeError, subprocess.TimeoutExpired, tarfile.TarError, ValueError, OSError) as error:
        return {**record, "screen": "inspection_error", "error": str(error)[:500]}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=155)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--attribution", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=ROOT / "screening.jsonl")
    parser.add_argument("--retry-tags", action="store_true")
    args = parser.parse_args()
    with args.manifest.open() as stream:
        candidates = sorted(map(json.loads, stream), key=lambda x: x["rank"])[:args.limit]
    with args.attribution.open() as stream:
        hints = {
            doc["name"]: doc.get("label")
            for doc in map(json.loads, stream)
            if doc["ecosystem"] == "pypi"
        }
    prior = {}
    if args.out.exists():
        with args.out.open() as stream:
            prior = {row["name"]: row for row in map(json.loads, stream)}
    remaining = []
    retry = {"inspection_error"}
    if args.retry_tags:
        retry.add("release_tag_not_resolved")
    for candidate in candidates:
        known = prior.get(candidate["name"])
        if known and known["screen"] not in retry:
            continue
        remaining.append({**candidate, "attribution": hints.get(candidate["name"])})
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        work = {pool.submit(inspect, candidate): candidate for candidate in remaining}
        for future in concurrent.futures.as_completed(work):
            result = future.result()
            prior[result["name"]] = result
            with args.out.with_suffix(".tmp").open("w") as stream:
                for row in sorted(prior.values(), key=lambda item: item["rank"]):
                    stream.write(json.dumps(row, default=str, sort_keys=True) + "\n")
            args.out.with_suffix(".tmp").replace(args.out)
            print(result["rank"], result["name"], result["screen"], flush=True)


if __name__ == "__main__":
    main()
