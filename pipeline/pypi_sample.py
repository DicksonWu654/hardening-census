import argparse
import concurrent.futures
import json
import os
import re
import shutil
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

from packaging.utils import InvalidWheelFilename, canonicalize_name, parse_wheel_filename
from packaging.version import InvalidVersion, Version


PIPELINE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.append(str(PIPELINE))
from fetchlib import HTTPStatus, MIN_FREE, read_json


RANKINGS_HOST = "hugovk.github.io"
RANKINGS = f"https://{RANKINGS_HOST}/top-pypi-packages/top-pypi-packages.min.json"
RANKINGS_REDIRECT_HOST = "hugovk.dev"
PYPI_HOST = "pypi.org"
PYPI_ROOT = f"https://{PYPI_HOST}/pypi"
DATA = PIPELINE.parent / "data"
CPYTHON = re.compile(r"cp(3)(\d+)")
MANYLINUX = re.compile(r"manylinux_(\d+)_(\d+)_x86_64")
LEGACY_GLIBC = {
    "manylinux1_x86_64": (2, 5),
    "manylinux2010_x86_64": (2, 12),
    "manylinux2014_x86_64": (2, 17),
}
TAG_PREFIXES = ("manylinux", "musllinux", "win", "macosx")


def latest_release(project):
    releases = {}
    for label, files in project["releases"].items():
        available = [file for file in files if not file["yanked"]]
        if available:
            try:
                releases[label] = (Version(label), available)
            except InvalidVersion:
                continue
    if not releases:
        return None, []
    current = project["info"]["version"]
    label = max(releases, key=lambda label: (releases[label][0], label == current, label))
    return label, releases[label][1]


def glibc_version(platform):
    match = MANYLINUX.fullmatch(platform)
    if match:
        return tuple(map(int, match.groups()))
    return LEGACY_GLIBC.get(platform)


def wheel_priority(tag, glibc):
    match = CPYTHON.fullmatch(tag.interpreter)
    if match:
        version = tuple(map(int, match.groups()))
        if tag.abi.startswith(tag.interpreter):
            return 3, version, glibc, tag.abi == tag.interpreter, tag.platform.startswith("manylinux_")
        if tag.abi in {"abi3", "abi3t", "none"}:
            return 2, version, glibc, tag.abi == "abi3", tag.platform.startswith("manylinux_")
    if tag.interpreter == "py3" and tag.abi == "none":
        return 1, (3, 0), glibc, False, tag.platform.startswith("manylinux_")
    return 0, (0, 0), glibc, False, tag.platform.startswith("manylinux_")


def select_wheel(files):
    all_tags = set()
    choices = []
    for file in files:
        if file["packagetype"] != "bdist_wheel":
            continue
        try:
            _, _, build, tags = parse_wheel_filename(file["filename"])
        except InvalidWheelFilename:
            continue
        for tag in tags:
            if not tag.platform.startswith(TAG_PREFIXES):
                continue
            all_tags.add(str(tag))
            glibc = glibc_version(tag.platform)
            if glibc is not None:
                key = wheel_priority(tag, glibc), build, file["filename"], str(tag)
                choices.append((key, tag, file))
    if not choices:
        return None, None, []
    _, tag, file = max(choices, key=lambda choice: choice[0])
    return tag, file, sorted(all_tags)


def built_by_hints(file, info):
    hints = {}
    if file.get("comment_text"):
        hints["upload_comment"] = file["comment_text"]
    for source in (file, info, info.get("project_urls") or {}):
        for key, value in source.items():
            if key.lower().replace("_", " ").replace("-", " ") == "built by" and value:
                hints[key] = value
    return hints


def evaluate(entry, snapshot):
    rank, ranking = entry
    ranked_name = ranking["project"]
    project_url = f"{PYPI_ROOT}/{quote(ranked_name, safe='')}"
    try:
        project = read_json(f"{project_url}/json", PYPI_HOST)
    except HTTPStatus as error:
        if error.status in {404, 410}:
            return "unavailable", None
        raise
    version, files = latest_release(project)
    tag, wheel, all_tags = select_wheel(files)
    if wheel is None:
        return "no_wheel", None
    info = project["info"]
    if info["version"] != version:
        info = read_json(f"{project_url}/{quote(version, safe='')}/json", PYPI_HOST)["info"]
    project_urls = dict(info.get("project_urls") or {})
    if info.get("home_page") and not any(
        label.lower() in {"home", "homepage", "home page"} for label in project_urls
    ):
        project_urls["Homepage"] = info["home_page"]
    return "qualifies", {
        "rank": rank,
        "name": canonicalize_name(ranked_name),
        "version": version,
        "wheel_filename": wheel["filename"],
        "url": wheel["url"],
        "sha256": wheel["digests"]["sha256"],
        "size": wheel["size"],
        "python_tag": tag.interpreter,
        "abi_tag": tag.abi,
        "platform_tag": tag.platform,
        "all_tags": all_tags,
        "project_urls": project_urls,
        "downloads": ranking["download_count"],
        "sdist_present": any(file["packagetype"] == "sdist" for file in files),
        "upload_time": wheel["upload_time_iso_8601"],
        "requires_python": wheel.get("requires_python") or info.get("requires_python"),
        "built_by": built_by_hints(wheel, info),
        "snapshot_date": snapshot.split()[0],
        "snapshot_last_update": snapshot,
    }


def sample(args):
    if shutil.disk_usage(DATA.parent).free < MIN_FREE:
        raise RuntimeError(f"less than {MIN_FREE // 10**9} GB free on the checkout filesystem")
    try:
        rankings = read_json(RANKINGS, RANKINGS_HOST)
    except HTTPStatus as error:
        if error.status not in {301, 302, 307, 308}:
            raise
        rankings = read_json(RANKINGS.replace(RANKINGS_HOST, RANKINGS_REDIRECT_HOST),
                             RANKINGS_REDIRECT_HOST)
    entries = list(enumerate(rankings["rows"][:args.top], 1))
    if len(entries) != args.top:
        raise ValueError(f"ranking only has {len(entries)} of the requested {args.top} projects")
    snapshot = rankings["last_update"]
    counts = Counter()
    rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(evaluate, entry, snapshot): entry for entry in entries}
        for future in concurrent.futures.as_completed(futures):
            rank, ranking = futures[future]
            try:
                status, row = future.result()
            except Exception as error:
                status, row = "error", None
                print(json.dumps({"rank": rank, "name": ranking["project"], "error": str(error)}),
                      file=sys.stderr, flush=True)
            counts[status] += 1
            if row is not None:
                rows.append(row)
            finished = sum(counts.values())
            if finished % 500 == 0:
                print(f"{finished}/{args.top} examined, {counts['qualifies']} qualify", flush=True)
    rows = sorted(rows, key=lambda row: row["rank"])[:args.cap]
    print(json.dumps({
        "snapshot_last_update": snapshot, "examined": len(entries), "qualify": counts["qualifies"],
        "written": len(rows) if not counts["error"] else 0, "no_wheel": counts["no_wheel"],
        "unavailable": counts["unavailable"], "errors": counts["error"],
    }), flush=True)
    if counts["error"]:
        raise RuntimeError("sampling encountered unexpected errors")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_name(f".{args.output.name}.{os.getpid()}.partial")
    try:
        with temporary.open("x", encoding="utf-8") as output:
            for row in rows:
                output.write(json.dumps(row) + "\n")
        temporary.replace(args.output)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DATA / "manifests/pypi.jsonl")
    parser.add_argument("--top", type=int, default=8000)
    parser.add_argument("--cap", type=int, default=5000)
    parser.add_argument("--workers", type=int, default=8, choices=range(1, 9))
    args = parser.parse_args()
    if args.top < 1 or args.cap < 1:
        parser.error("--top and --cap must be positive")
    sample(args)


if __name__ == "__main__":
    main()
