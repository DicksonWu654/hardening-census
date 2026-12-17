import argparse
import csv
import datetime as dt
import gzip
import json
import os
import re
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from queue import Empty, Queue


ROOT = Path(__file__).resolve().parent
SCRATCH = ROOT / ".scratch"
LOGS = ROOT / "logs"
if os.environ.get("TRIAL_GST_RUNTIME_ONLY") == "1":
    LOGS = LOGS / "supplemental-gst-runtime"
IMAGE = "wave3-debian-bindnow:trial"
PREFIX = "wave3-debian-bindnow"
LABEL = "io.census.trial=debian-bindnow"
ARMS = ("stock", "now")
DISK_FLOOR = 85 * (1 << 30)



def command(*args, **options):
    return subprocess.run(args, **options)


def stamp():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def event(phase, **fields):
    with (LOGS / "run.jsonl").open("a") as log:
        log.write(json.dumps({"time": stamp(), "phase": phase, **fields}) + "\n")


def gate(phase, package, wait_minutes):
    deadline = time.monotonic() + wait_minutes * 60
    while True:
        space = shutil.disk_usage("/").free
        disk = command("df", "-h", "/", capture_output=True, text=True, check=True).stdout.splitlines()[-1]
        event("disk", consumer=phase, package=package, available_bytes=space, df=disk)
        if space >= DISK_FLOOR:
            return
        if time.monotonic() >= deadline:
            raise RuntimeError(f"{phase} for {package}: {space / (1 << 30):.2f} GiB free under 85 GiB gate")
        time.sleep(min(60, max(0, deadline - time.monotonic())))


def inspect_size(container):
    result = command(
        "docker", "exec", container, "du", "-sb", "/build", "/runtime-source", "/tmp", "/var/cache/apt/archives",
        capture_output=True, text=True, timeout=20,
    )
    return sum(int(line.split()[0]) for line in result.stdout.splitlines() if line.split()[0].isdecimal())


def task(log_path, container, phase, args, scratch, max_time, tree_limit):
    start = time.monotonic()
    event("start", operation=phase, container=container)
    serial = 1
    path = log_path
    while path.exists() or path.with_suffix(path.suffix + ".gz").exists():
        serial += 1
        path = log_path.with_name(log_path.stem + f".{serial}" + log_path.suffix)
    with path.open("wb") as log:
        process = subprocess.Popen(args, stdout=log, stderr=subprocess.STDOUT)
        reason = None
        while process.poll() is None:
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                if time.monotonic() - start > max_time:
                    reason = "phase timeout"
                else:
                    output = int(command("du", "-sb", scratch, capture_output=True, text=True).stdout.split()[0])
                    try:
                        working = inspect_size(container)
                    except subprocess.TimeoutExpired:
                        working = 0
                    if output + working >= tree_limit:
                        reason = f"working data exceeded {tree_limit / (1 << 30):g} GiB"
                    event("running", operation=phase, container=container, working_bytes=working,
                          output_bytes=output, log_bytes=path.stat().st_size)
                if reason is not None:
                    event("interrupted", operation=phase, container=container, reason=reason)
                    command("docker", "kill", container, capture_output=True, timeout=30)
                    process.terminate()
                    process.wait(timeout=15)
                    break
    with path.open("rb") as source, gzip.open(path.with_suffix(path.suffix + ".gz"), "wb", compresslevel=3) as output:
        shutil.copyfileobj(source, output)
    path.unlink()
    result = {
        "rc": process.returncode if reason is None else 124,
        "seconds": round(time.monotonic() - start, 3),
        "log": str(path.with_suffix(path.suffix + ".gz").relative_to(ROOT)),
    }
    if reason:
        result["reason"] = reason
    event("end", operation=phase, container=container, **result)
    return result


def docker_start(name, output, cpus):
    command(
        "docker", "run", "--detach", "--pull", "never", "--init", "--platform", "linux/amd64",
        "--name", name, "--label", LABEL, "--cpus", str(len(cpus)),
        "--cpuset-cpus", ",".join(map(str, cpus)), "--env", f"TRIAL_JOBS={len(cpus)}",
        "--env", f"TRIAL_GST_RUNTIME_ONLY={os.environ.get('TRIAL_GST_RUNTIME_ONLY', '0')}",
        "--mount", f"type=bind,src={ROOT},dst=/trial,readonly",
        "--mount", f"type=bind,src={output},dst=/output",
        IMAGE, "sleep", "infinity",
        check=True, capture_output=True, timeout=180,
    )


def docker_remove(name):
    try:
        result = command("docker", "rm", "-f", name, capture_output=True, text=True, timeout=90)
    except subprocess.TimeoutExpired as error:
        event("cleanup-error", name=name, reason=str(error))
        return
    if result.returncode and "No such container" not in result.stderr:
        event("cleanup-error", name=name, reason=result.stderr.strip())


def write_json(path, payload):
    temporary = path.with_suffix(".temp")
    temporary.write_text(json.dumps(payload, indent=2) + "\n")
    temporary.replace(path)


def run_package(item, wait_minutes, cpus, tree_limit):
    name = item["source"]
    suffix = re.sub(r"[^a-z0-9_.-]", "-", name)
    evidence = LOGS / name
    evidence.mkdir(exist_ok=True)
    work = SCRATCH / name
    work.mkdir(exist_ok=False)
    result_file = evidence / "status.json"
    state = {"package": name, "started": stamp(), "arms": {arm: {} for arm in ARMS}}
    builder = f"{PREFIX}-build-{suffix}"
    try:
        gate("prepare", name, wait_minutes)
        try:
            docker_start(builder, work, cpus)
            gate("prepare", name, wait_minutes)
            state["prepare"] = task(
                evidence / "prepare.log", builder, "prepare",
                ["docker", "exec", builder, "bash", "/trial/build-package.sh", "prepare", name], work, 20 * 60, tree_limit,
            )
            write_json(result_file, state)
            if state["prepare"]["rc"] != 0:
                return
            state["version"] = (work / "version").read_text().strip()
            for arm in ARMS:
                gate("build " + arm, name, wait_minutes)
                stage = state["arms"][arm]
                stage["build"] = task(
                    evidence / f"{arm}-build.log", builder, f"build-{arm}",
                    ["docker", "exec", builder, "bash", "/trial/build-package.sh", "build", arm], work, 52 * 60, tree_limit,
                )
                if (work / f"{arm}-elf.json").is_file():
                    shutil.copyfile(work / f"{arm}-elf.json", evidence / f"{arm}-elf.json")
                    for pattern in ("*.buildinfo", "*.changes"):
                        for receipt in (work / arm).glob(pattern):
                            shutil.copyfile(receipt, evidence / f"{arm}-{receipt.name}")
                write_json(result_file, state)
                if arm == "stock" and stage["build"]["rc"] == 124:
                    state["arms"]["now"]["reason"] = "stock build exceeded the duration or working-data limit"
                    break
        finally:
            docker_remove(builder)
        for arm in ARMS:
            stage = state["arms"][arm]
            if stage.get("build", {}).get("rc") != 0 or not (work / "source").is_dir():
                continue
            runtime = f"{PREFIX}-test-{suffix}-{arm}"
            try:
                gate("runtime " + arm, name, wait_minutes)
                docker_start(runtime, work, cpus)
                stage["runtime"] = task(
                    evidence / f"{arm}-runtime.log", runtime, f"runtime-{arm}",
                    ["docker", "exec", runtime, "bash", "/trial/runtime.sh", name, arm], work, 45 * 60, tree_limit,
                )
                for key in (f"{arm}-runtime.tsv", f"{arm}-autopkgtest-summary", "timing.json"):
                    if (work / key).is_file():
                        shutil.copyfile(work / key, evidence / key)
                checks = evidence / f"{arm}-runtime.tsv"
                if checks.is_file():
                    stage["checks"] = dict(line.split("\t", 1) for line in checks.read_text().splitlines())
                write_json(result_file, state)
            finally:
                docker_remove(runtime)
    except (RuntimeError, OSError, subprocess.SubprocessError) as error:
        state["blocker"] = str(error)
        raise
    finally:
        state["finished"] = stamp()
        write_json(result_file, state)
        shutil.rmtree(work)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("sources", nargs="*")
    parser.add_argument("--wait-minutes", type=int, default=10)
    parser.add_argument("--lanes", choices=(1, 2), type=int, default=2)
    parser.add_argument("--tree-limit-gib", type=int, choices=range(1, 15), default=14)
    args = parser.parse_args()
    LOGS.mkdir(exist_ok=True)
    with (ROOT / "cohort.tsv").open() as input_file:
        cohort = {row["source"]: row for row in csv.DictReader(input_file, delimiter="\t")}
    order = args.sources or list(cohort)
    if os.environ.get("TRIAL_GST_RUNTIME_ONLY") == "1" and order != ["gst-plugins-good1.0"]:
        parser.error("The runtime-only retry requires the gst-plugins-good1.0 source")
    if unknown := set(order) - set(cohort):
        parser.error(f"Unknown sources: {', '.join(sorted(unknown))}")
    queue = Queue()
    for name in dict.fromkeys(order):
        result_file = LOGS / name / "status.json"
        if result_file.is_file():
            previous = json.loads(result_file.read_text())
            if previous.get("finished") and not previous.get("blocker"):
                continue
        queue.put(name)
    lane_count = min(args.lanes, queue.qsize())
    if lane_count == 0:
        return
    available = sorted(os.sched_getaffinity(0))[:6]
    tree_limit = (args.tree_limit_gib // lane_count) * (1 << 30)

    def worker(lane):
        cpus = available[lane::lane_count]
        while True:
            try:
                name = queue.get_nowait()
            except Empty:
                return
            status_file = LOGS / name / "status.json"
            if status_file.is_file():
                previous = json.loads(status_file.read_text())
                if previous.get("finished") and not previous.get("blocker"):
                    continue
            event("source", package=name, lane=lane, cpus=cpus)
            try:
                run_package(cohort[name], args.wait_minutes, cpus, tree_limit)
            except (RuntimeError, OSError, subprocess.SubprocessError) as error:
                event("blocked", package=name, reason=str(error))
                return str(error)

    with ThreadPoolExecutor(max_workers=lane_count) as pool:
        futures = [pool.submit(worker, lane) for lane in range(lane_count)]
        errors = [error for future in as_completed(futures) if (error := future.result())]
    if errors:
        raise SystemExit("\n".join(errors))


if __name__ == "__main__":
    main()
