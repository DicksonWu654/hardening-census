import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import threading
import time

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / "results.json"
TMP = ROOT / "tmp"
LOGS = ROOT / "logs/colo1"
PINS = json.loads(SOURCE.read_text())["metadata"]["pins"]
IMAGE = PINS["official_image"]
LABEL = "org.homebrew.census=brew-top100-colo1"
ROOT_FREE_GIB = 15
WORK_FREE_GIB = 60
MAX_PACKAGE_TEMP_C = 85
SIDES = ("stock", "patched")
STAGES = ("build", "test", "linkage")
ACTIVE = set()
LOCK = threading.Lock()
STOP = threading.Event()
STOP_REASON = "runner_stop"
HEAVY = ("llvm", "gcc", "rust", "node", "openjdk", "ffmpeg", "z3", "ollama", "imagemagick", "poppler")
BRIDGE_FORMULAE = {"awscli", "node", "ollama", "openjdk", "curl", "glib", "gnutls", "yt-dlp"}
ERROR = re.compile(r"error:|symbol lookup error|undefined symbol|undefined reference|failed|missing|timeout|timed out|not found|no space left|killed|broken|dial tcp", re.I)
DOWNLOAD = re.compile(r"Failed to download|curl: \(\d+\)|Could not resolve|Cannot resolve|Temporary failure in name resolution|Name or service not known|ENETUNREACH|EAI_AGAIN|ENOTFOUND|Network is unreachable|Couldn't resolve host|Could not connect|Connection timed out|dial tcp|network disabled", re.I)


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def note(message):
    with LOCK:
        print(f"{now()} {message}", flush=True)


def command(args, **kwargs):
    return subprocess.run(args, check=False, **kwargs)


def space(path):
    s = os.statvfs(path)
    return s.f_frsize * s.f_bavail / 1024**3


def health():
    try:
        temperatures = command(["sensors"], capture_output=True, text=True, timeout=3).stdout
    except subprocess.TimeoutExpired:
        temperatures = ""
    values = re.findall(r"^Package id \d+:\s+\+?(\d+(?:\.\d+)?)", temperatures, re.M)
    return space("/"), space("/work"), max(map(float, values)) if values else None


def ready(deadline):
    last_notice = 0
    while not STOP.is_set() and time.time() < deadline:
        root, work, temp = health()
        if root >= ROOT_FREE_GIB and work >= WORK_FREE_GIB and temp is not None and temp <= MAX_PACKAGE_TEMP_C:
            return True
        if time.monotonic() - last_notice > 60:
            note(f"Waiting to start: / {root:.2f} GiB, /work {work:.2f} GiB, CPU package {temp} C")
            last_notice = time.monotonic()
        STOP.wait(5)
    return False


def clean_container(name):
    docker_control("rm", "-f", name)


def docker_control(action, *names):
    try:
        return command(["docker", action, *names], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12).returncode == 0
    except subprocess.TimeoutExpired:
        return False


def monitor(deadline):
    global STOP_REASON
    next_sample = 0
    disk_low = False
    while True:
        root, work, temp = health()
        sample_time = time.monotonic()
        if sample_time > next_sample:
            note(f"Host: / {root:.2f} GiB, /work {work:.2f} GiB, CPU package {temp} C")
            next_sample = sample_time + 60
        below_floor = root < ROOT_FREE_GIB or work < WORK_FREE_GIB
        if below_floor and not disk_low:
            note(f"Disk guard: / {root:.2f} GiB, /work {work:.2f} GiB. Holding new starts.")
        elif disk_low and not below_floor:
            note(f"Disk guard resumed starts at / {root:.2f} GiB and /work {work:.2f} GiB.")
        disk_low = below_floor
        if time.time() >= deadline and not STOP.is_set():
            STOP_REASON = "deadline"
            note("Wall-clock deadline reached")
            STOP.set()
        if STOP.is_set():
            with LOCK:
                names = tuple(ACTIVE)
            if not names:
                return
            with ThreadPoolExecutor(max_workers=len(names)) as pool:
                list(pool.map(clean_container, names))
            time.sleep(1)
            continue
        STOP.wait(1)


def mount(source, destination, readonly=False):
    value = f"type=bind,src={source},dst={destination}"
    return ["--mount", value + (",readonly" if readonly else "")]


def workspace(path):
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["setfacl", "-m", f"u:1000:rwx,d:u:1000:rwx,d:u:{os.getuid()}:rwx", str(path)],
        check=True,
    )
    return path


def discard(path):
    try:
        shutil.rmtree(path)
    except PermissionError:
        subprocess.run([
            "docker", "run", "--rm", "--pull=never", "--read-only", "--network", "none", "--log-driver", "none",
            "--label", LABEL, "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
            *mount(path, "/study-cleanup"), IMAGE, "/bin/bash", "-euc",
            'find /study-cleanup -mindepth 1 -type d -uid "$(id -u)" -exec chmod u+rwx -- {} \\;\n'
            'find /study-cleanup -mindepth 1 -maxdepth 1 -exec rm -rf -- {} +',
        ], check=True)
        shutil.rmtree(path)


def parse(log, formula):
    result = dict(
        stages={}, shared_objects={}, scan_errors=[], outside_stage_error_lines=[],
        target_receipt=None, dependency_receipts={}, complete_marker=False,
    )
    current = None
    with gzip.open(log, "rt", encoding="utf-8", errors="replace") as lines:
        for raw in lines:
            line = raw.strip()
            if line.startswith("@@start "):
                _, current, started = line.split()
                result["stages"][current] = dict(started=started, error_lines=[])
            elif line.startswith("@@end "):
                _, stage, code, ended = line.split()
                entry = result["stages"][stage]
                entry.update(exit_code=int(code), ended=ended)
                if not code == "0":
                    entry["error_lines"] = entry["error_lines"][-25:]
                else:
                    entry.pop("error_lines")
                current = None
            elif line.startswith("@@pins "):
                _, brew, core = line.split()
                result.update(brew_git_head=brew, core_git_head=core)
            elif line.startswith("@@dso "):
                status, path = line.removeprefix("@@dso ").split("\t", 1)
                result["shared_objects"][path] = status
            elif line.startswith("@@scan_error "):
                result["scan_errors"].append(line.removeprefix("@@scan_error "))
            elif line.startswith("@@receipt "):
                path, raw_receipt = line.removeprefix("@@receipt ").split("\t", 1)
                receipt = json.loads(raw_receipt)
                keys = ("built_as_bottle", "poured_from_bottle", "loaded_from_api", "used_options", "source", "compiler", "built_on")
                receipt = {key: receipt.get(key) for key in keys}
                if path.split("/")[0] == formula:
                    result["target_receipt"] = {"path": path, **receipt}
                else:
                    result["dependency_receipts"][path] = receipt
            elif line.startswith("@@done "):
                result["complete_marker"] = True
            elif line and ERROR.search(line):
                if current is not None:
                    errors = result["stages"][current]["error_lines"]
                else:
                    errors = result["outside_stage_error_lines"]
                errors.append(line[:2500])
                if len(errors) > 125:
                    del errors[:1]
    if result["stages"].get("scan", {}).get("exit_code") == 0 and not result["scan_errors"]:
        counts = Counter(result["shared_objects"].values())
        result["relro"] = {tag: counts[tag] for tag in ("partial", "full", "none")}
    else:
        result["relro"] = None
    return result


def status(result, stage):
    info = (result or {}).get("stages", {}).get(stage)
    if info is None:
        return "not_run"
    code = info.get("exit_code")
    if code is None:
        return "interrupted"
    return "ok" if code == 0 else "fail"


def invoke(row, tag, side, root, network, seeded, deadline):
    formula = row["formula"]
    slug = formula.replace("@", "-").replace("+", "-")
    name = f"census100-colo1-{row['sample_rank']}-{tag}-{side}"
    log = LOGS / f"{slug}.{tag}.{side}.log.gz"
    path = workspace(root / side)
    home_dir = workspace(path / "home")
    system_tmp = workspace(path / "system-tmp")
    system_var_tmp = workspace(path / "system-var-tmp")
    make_jobs = 4 if formula in HEAVY else 3
    args = [
        "docker", "run", "--rm", "--pull=never", "--name", name, "--label", LABEL,
        "--platform", "linux/amd64", "--network", network, "--log-driver", "none", "--read-only",
        "--cap-drop", "ALL", "--security-opt", "no-new-privileges", "--init",
        "--cpus", str(make_jobs), "--cpu-shares", "256", "--pids-limit", "4096",
        "-e", f"HOMEBREW_MAKE_JOBS={make_jobs}",
        "-e", "HOMEBREW_CACHE=/study-work/cache",
        "-e", "HOMEBREW_LOGS=/study-work/logs",
        "-e", "HOMEBREW_TEMP=/study-work/build",
        "-e", "TMPDIR=/study-work/tmp",
        "-e", "XDG_CACHE_HOME=/study-work/xdg-cache",
        *mount(TMP / f"lane-{tag.split('-retry')[0]}.sh", "/study-lane.sh", True),
        *mount(TMP / "setup/core", "/study-core-seed", True),
        *mount(TMP / "setup/home-seed", "/study-home-seed", True),
        *mount(path, "/study-work"),
        *mount(home_dir, "/home/linuxbrew"),
        *mount(system_tmp, "/tmp"),
        *mount(system_var_tmp, "/var/tmp"),
    ]
    if side == "patched":
        args += mount(TMP / "setup/candidate.bundle", "/study-patch.bundle", True)
    if seeded:
        args += mount(root / "fetch/cache", "/seed", True)
    args += [IMAGE, "nice", "-n", "10", "/bin/bash", "/study-lane.sh", side, formula]
    if not ready(deadline):
        return None
    start = time.monotonic()
    with LOCK:
        if STOP.is_set():
            return None
        ACTIVE.add(name)
    note(f"{formula} {tag} {side} starting ({network})")
    try:
        with log.open("wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=3, mtime=0) as stream:
                stream.write((json.dumps(args) + "\n").encode())
                with subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT) as process:
                    for chunk in iter(lambda: process.stdout.read1(65536), b""):
                        stream.write(chunk)
                        stream.flush()
                    code = process.wait()
    finally:
        with LOCK:
            ACTIVE.discard(name)
        clean_container(name)
    result = parse(log, formula)
    result.update(
        mode=side, host="colo1", container_exit_code=code, make_jobs=make_jobs,
        elapsed_seconds=round(time.monotonic() - start, 2), network=network,
        log=str(log.relative_to(ROOT)),
    )
    result["stop_reason"] = STOP_REASON if STOP.is_set() and not result["complete_marker"] else None
    stages = ("fetch",) if side == "fetch" else STAGES
    note(f"{formula} {tag} {side}: " + "/".join(status(result, stage) for stage in stages))
    return result


def save_attempt(row, result):
    out = TMP / "attempts" / f"{row['sample_rank']}-{result['attempt']}.json"
    partial = out.with_suffix(".tmp")
    partial.write_text(json.dumps(result, indent=2) + "\n")
    partial.replace(out)


def reusable_stock(row):
    for previous in reversed(row["attempts"]):
        lane = previous.get("stock") or {}
        if (previous["host"] == "colo1" and lane.get("brew_git_head") == PINS["brew_stock"]
            and lane.get("core_git_head") == PINS["homebrew_core"]
            and lane.get("complete_marker") and lane.get("relro") is not None
            and all(status(lane, stage) == "ok" for stage in STAGES)
            and (ROOT / lane["log"]).is_file()):
            return {**lane, "reused_from_attempt": lane.get("reused_from_attempt", previous["attempt"])}
    return None


def attempt(row, tag, bridge, deadline, stock=None):
    root = TMP / f"{row['sample_rank']}-{tag}"
    root.mkdir(exist_ok=False)
    workspace(root)
    result = dict(attempt=tag, host="colo1", fetch=None, stock=stock, patched=None)
    try:
        result["fetch"] = invoke(row, tag, "fetch", root, "bridge", False, deadline)
        seeded = status(result["fetch"], "fetch") == "ok"
        save_attempt(row, result)
        if stock:
            note(f"{row['formula']} {tag}: reusing stock lane from {stock['reused_from_attempt']}")
        for side in ("patched",) if stock else SIDES:
            if STOP.is_set() or (result["fetch"] or {}).get("stop_reason") or (result["stock"] or {}).get("stop_reason"):
                break
            result[side] = invoke(row, tag, side, root, "bridge" if bridge or not seeded else "none", seeded, deadline)
            save_attempt(row, result)
            if (root / side).is_dir():
                discard(root / side)
    finally:
        save_attempt(row, result)
        discard(root)
    return result


def should_retry(result):
    for lane in SIDES:
        value = result[lane]
        if value is None:
            return True
        if value["stop_reason"] or status(value, "build") in {"not_run", "interrupted"}:
            return True
        for name in STAGES:
            errors = value["stages"].get(name, {}).get("error_lines", [])
            if status(value, name) == "fail" and any(DOWNLOAD.search(e) for e in errors):
                return True
    return False


def run_formula(row, first_tag, bridge, retries, deadline, reuse_stock):
    stock = reusable_stock(row) if reuse_stock else None
    result = attempt(row, first_tag, bridge or row["formula"] in BRIDGE_FORMULAE, deadline, stock)
    if retries and not STOP.is_set() and should_retry(result):
        interruption = any(lane is None or lane.get("stop_reason") for lane in (result[side] for side in SIDES))
        attempt(row, first_tag + "-retry", bridge or row["formula"] in BRIDGE_FORMULAE or not interruption, deadline, stock)


def pending(row):
    if row.get("verdict") in {"infrastructure", "unresolved"}:
        return True
    return any(
        lane["build"] not in {"ok", "fail"} or (
            lane["build"] == "ok" and any(lane[stage] not in {"ok", "fail"} for stage in ("test", "linkage"))
        )
        for lane in row["status"].values()
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("formula", nargs="*")
    parser.add_argument("--tag", default="c1")
    parser.add_argument("--deadline", required=True)
    parser.add_argument("--jobs", type=int, choices=range(1, 4), default=3)
    parser.add_argument("--heavy-slots", type=int, choices=range(1, 4), default=2)
    parser.add_argument("--small-first", action="store_true")
    parser.add_argument("--bridge", action="store_true")
    parser.add_argument("--no-retry", action="store_true")
    parser.add_argument("--reuse-stock", action="store_true")
    args = parser.parse_args()
    if not re.fullmatch(r"[a-z0-9-]+", args.tag):
        parser.error("invalid tag")
    deadline = datetime.fromisoformat(args.deadline).timestamp()
    rows = json.loads(SOURCE.read_text())["formulae"]
    if args.formula:
        named = set(args.formula)
        if named - {r["formula"] for r in rows}:
            parser.error(f"unknown formula: {named - {r['formula'] for r in rows}}")
        rows = [r for r in rows if r["formula"] in named]
        rows.sort(key=lambda r: args.formula.index(r["formula"]))
    else:
        rows = [r for r in rows if pending(r)]
        order = HEAVY
        rows.sort(key=lambda row: (
            args.small_first and row["formula"] in HEAVY,
            order.index(row["formula"]) if row["formula"] in order else len(order),
        ))
    (TMP / "attempts").mkdir(exist_ok=True)
    lane = TMP / f"lane-{args.tag}.sh"
    subprocess.run(["bash", "-n", str(ROOT / "lane.sh")], check=True)
    with lane.open("xb") as output:
        output.write((ROOT / "lane.sh").read_bytes())
    os.environ["TMPDIR"] = str(TMP)

    def stop(*_):
        STOP.set()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    guard = threading.Thread(target=monitor, args=(deadline,), daemon=True)
    guard.start()
    note(f"Queued {len(rows)} formulae, {args.jobs} slots, deadline {args.deadline}")
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        outstanding = {}
        while (rows and not STOP.is_set()) or outstanding:
            done = [future for future in outstanding if future.done()]
            for future in done:
                row = outstanding.pop(future)
                try:
                    future.result()
                except Exception as error:
                    note(f"{row['formula']}: runner error {error!r}")
            while rows and not STOP.is_set() and len(outstanding) < args.jobs:
                large_active = sum(r["formula"] in HEAVY for r in outstanding.values())
                pos = next((i for i, r in enumerate(rows) if r["formula"] not in HEAVY or large_active < args.heavy_slots), None)
                if pos is None:
                    break
                row = rows.pop(pos)
                future = pool.submit(run_formula, row, args.tag, args.bridge, not args.no_retry, deadline, args.reuse_stock)
                outstanding[future] = row
            if rows or outstanding:
                time.sleep(1)
    STOP.set()
    note(f"Runner accounted for all attempted jobs, {len(rows)} remained in queue")


if __name__ == "__main__":
    main()
