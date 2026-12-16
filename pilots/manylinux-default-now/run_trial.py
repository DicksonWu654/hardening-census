import argparse
import concurrent.futures
import fcntl
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TMP = ROOT / "tmp"
LOGS = ROOT / "logs"
STOCK = "quay.io/pypa/manylinux_2_28_x86_64@sha256:a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e"
NOW = "manylinux-relro-trial:20261216-a68affc83eb8"
RUNNER = TMP / "runner/bin/python"
LABEL = "org.hardening-census.trial"
SCHEDULER = [tuple(range(4)), tuple(range(4, 8)), tuple(range(8, 12))]
sys.dont_write_bytecode = True


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


GATE = load("host_gate")
SCAN = load("scan_wheel")
DISCOVER = load("discover")


def gate():
    while True:
        status = GATE.read_status()
        if status["minimum_available_bytes"] != {"/work": 60 * 1024 ** 3, "/": 30 * 1024 ** 3}:
            raise RuntimeError("Unexpected host free-space thresholds")
        with (LOGS / "build-gate.jsonl").open("a") as stream:
            stream.write(json.dumps(status, sort_keys=True) + "\n")
        if not status["blockers"]:
            return
        time.sleep(30)


def command(args, log, *, cwd=ROOT, env=None, timeout=7200):
    with log.open("w") as stream:
        stream.write(json.dumps([str(arg) for arg in args]) + "\n")
        stream.flush()
        try:
            return subprocess.run(args, cwd=cwd, env=env, stdout=stream, stderr=subprocess.STDOUT, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            stream.write(f"Trial timeout after {timeout} seconds.\n")
            return 124


def container_cleanup(project):
    selector = f"label={LABEL}={project}"
    listed = subprocess.run(["docker", "ps", "-aq", "--filter", selector], capture_output=True, text=True, timeout=45)
    if listed.returncode == 0 and listed.stdout.strip():
        subprocess.run(["docker", "rm", "-fv", *listed.stdout.split()], capture_output=True, timeout=45)


def start_database(project, variant, major, cpuset):
    image = json.loads((LOGS / "postgres-images.json").read_text())[major]
    test_name = f"relro-{project}-{variant}-pg"
    tag = f"{LABEL}={project}-db"
    log = LOGS / f"{project}-{variant}-db.log"
    if subprocess.run(["docker", "image", "inspect", image], capture_output=True, timeout=45).returncode:
        with (LOGS / "trial-added-db-images.txt").open("a") as stream:
            stream.write(image + "\n")
    args = [
        "docker", "run", "--rm", "--detach", "--name", test_name, "--platform=linux/amd64",
        f"--cpuset-cpus={cpuset}", f"--label={tag}", "--env", "POSTGRES_PASSWORD=password",
        "--health-cmd=pg_isready -U postgres", "--health-interval=2s", "--health-start-period=2s",
        "--health-retries=25", image,
    ]
    gate()
    if command(args, log, timeout=420):
        raise RuntimeError(f"PostgreSQL start failed. See {log.relative_to(ROOT)}")
    for _ in range(30):
        health = subprocess.check_output(["docker", "inspect", "--format", "{{.State.Health.Status}}", test_name], text=True, timeout=30).strip()
        if health == "healthy":
            return test_name
        if health == "unhealthy":
            break
        time.sleep(2)
    raise RuntimeError(f"{test_name} did not become healthy")


def find_one(path):
    wheels = sorted(path.glob("*.whl"))
    return wheels[0] if len(wheels) == 1 else None


def error_lines(body):
    matches = [line.strip() for line in body.splitlines() if re.search(
        r"(?:Error:|ERROR:|fatal error:|undefined symbol|FAILED |Could not|Failed to|error:|No such file|Trial timeout|pure Python wheel was generated)",
        line, re.I,
    )]
    return matches[-25:]


def status_from_log(body, exit_code, raw, repaired):
    body = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", body)
    success = bool(re.search(r"\b1 wheel produced\b", body))
    started_test = "\nTesting wheel..." in body
    testing_step = body.split("\nTesting wheel...", 1)[1] if started_test else ""
    summaries = [line.strip() for line in testing_step.splitlines()
                 if re.search(r"\d+ (passed|failed)|^Ran \d+ tests|^OK( \(|$)", line)]
    failed_test = (
        exit_code != 0 and "Copying wheels back to host" not in testing_step
    ) or any(re.search(r"\b[1-9]\d* (failed|errors?)\b", line) for line in summaries)
    if started_test:
        tests = "fail" if failed_test else "ok"
    else:
        tests = "not_run"
    auditwheel_invoked = bool(re.search(r"^\s*\+ .*\bauditwheel repair\b|INFO:auditwheel\.main_repair", body, re.M))
    if auditwheel_invoked:
        repair = "ok" if repaired and "Fixed-up wheel written" in body else "fail"
    else:
        repair = "not_run"
    return {
        "exit_code": exit_code,
        "cibuildwheel": "ok" if success else "fail",
        "abi3_audit": ("fail" if "Audit command failed" in body else
                       "ok" if "Running audit command:" in body and (started_test or success) else "not_run"),
        "build": {"status": "ok" if raw and not raw.name.endswith("-none-any.whl")
                  else "fail" if "Building wheel" in body else "not_run"},
        "tests": {"status": tests, "summaries": summaries,
                  "command": next((line.removeprefix("test_command: ").strip() for raw_line in body.splitlines()
                                   if (line := raw_line.strip()).startswith("test_command: ")), "")},
        "auditwheel_repair": {
            "status": repair,
            "cibuildwheel_repair_step": "ok" if repaired else "fail" if "\nRepairing wheel..." in body else "not_run",
            "log_lines": [line.strip() for line in body.splitlines()
                          if "auditwheel repair" in line or "Fixed-up wheel written to" in line],
        },
        "errors": error_lines(body) if exit_code else [],
    }


def result_record(project, stock, now, timings):
    name = project["name"]
    old_size = stock["wheel_size_bytes"]
    new_size = now["wheel_size_bytes"]
    if now["cibuildwheel"] == "ok":
        classification = "no_cibuildwheel_failure"
    elif stock["cibuildwheel"] == "ok":
        classification = "test_image_failure_needs_root_cause"
    elif stock["errors"] == now["errors"] and stock["errors"]:
        classification = "same_errors_in_both_variants"
    else:
        classification = "both_variants_failed_needs_review"
    return {
        "name": name,
        "stock": stock,
        "specs_default_now": now,
        "paired_import_timings": timings,
        "wheel_size_delta_bytes": new_size - old_size if old_size and new_size else None,
        "wheel_size_delta_percent": 100 * (new_size / old_size - 1) if old_size and new_size else None,
        "regression_classification": classification,
    }


def build_variant(project, variant, image, profile, checkout, scratch, config, cpus, pilot=False, sdist=None):
    name = project["name"]
    suffix = "-benchmark-rebuild" if profile.get("benchmark_only") else ""
    log = LOGS / f"{name}-{variant}{suffix}.log"
    if pilot:
        capture = TMP / f"{name}-{variant}"
        body = log.read_text()
        exit_code = int(match.group(1)) if (match := re.search(r"cibuildwheel exit (\d+)", body)) else 0
    else:
        capture = scratch / variant
        cache = scratch / "cache"
        env = {k: v for k, v in os.environ.items() if not k.startswith("CIBW_")}
        env.update(profile.get("environment", {}))
        cpuset = ",".join(map(str, cpus))
        options = f"--cpus={len(cpus)} --cpuset-cpus={cpuset} --label={LABEL}={name}"
        if profile.get("test_driver"):
            test_driver = ROOT / profile["test_driver"]
            options += f" --mount=type=bind,source={test_driver},target=/trial-lxml-tests.py,readonly"
        if profile.get("test_input"):
            test_input = ROOT / profile["test_input"]
            options += f" --mount=type=bind,source={test_input},target=/trial-psutil-constraints.txt,readonly"
        if profile.get("libpq_cache"):
            dependency_dir = scratch / "libpq"
            options += f" --mount=type=bind,source={dependency_dir},target=/host/tmp/libpq.build,readonly"
        major = None if profile.get("skip_project_tests") else profile.get("postgres")
        if major:
            database = start_database(name, variant, major, cpuset)
            options += f" --link={database}:postgres"
        env.update({
            "TMPDIR": str(TMP),
            "CIBW_BUILD": "cp313-manylinux_x86_64",
            "CIBW_ARCHS": "x86_64",
            "CIBW_CACHE_PATH": str(cache),
            "CIBW_CONTAINER_ENGINE": f"docker; disable-host-mount: true; create_args: {options}",
            "CIBW_MANYLINUX_X86_64_IMAGE": image,
            "TRIAL_CAPTURE": str(capture),
        })
        if profile.get("source_date_epoch"):
            env["SOURCE_DATE_EPOCH"] = subprocess.check_output(
                ["git", "-C", checkout, "show", "-s", "--format=%ct", "HEAD"], text=True
            ).strip()
        version = profile.get("cibuildwheel")
        python = TMP / f"cibw-{version}/bin/python" if version else RUNNER
        args = [python, "-IB", ROOT / "cibw_capture.py", "--platform", "linux", "--output-dir", capture / "wheelhouse"]
        if config:
            args.extend(["--config-file", config])
        if package := sdist or profile.get("package_dir"):
            args.append(package)
        gate()
        settings = {k: v for k, v in env.items() if k.startswith("CIBW_")}
        (LOGS / f"{name}-{variant}{suffix}-settings.json").write_text(
            json.dumps(settings, sort_keys=True, indent=2) + "\n"
        )
        exit_code = command(args, log, cwd=checkout, env=env)
        container_cleanup(name)
        if major:
            container_cleanup(f"{name}-db")
        body = log.read_text(errors="replace")
    raw = find_one(capture / "built_wheel")
    repaired = find_one(capture / "repaired_wheel") or find_one(capture / "wheelhouse")
    row = status_from_log(body, exit_code, raw, repaired)
    row["log"] = str(log.relative_to(ROOT))
    row["repaired_wheel"] = SCAN.scan(repaired, raw, profile.get("vendored_paths", [])) if repaired else None
    if row["repaired_wheel"]:
        row["repaired_wheel"]["built_wheel_sha256"] = SCAN.sha256(raw) if raw else None
    row["wheel_size_bytes"] = repaired.stat().st_size if repaired else None
    return row, repaired


def timing(project, profile, stock, now, cpu, checkout, pilot=False):
    name = project["name"]
    suffix = "-replay" if profile.get("benchmark_only") else ""
    log = LOGS / f"{name}-benchmark{suffix}.log"
    output = LOGS / f"{name}-import{suffix}.json"
    if pilot and output.is_file() and output.stat().st_size:
        return json.loads(output.read_text())
    args = [
        "docker", "run", "--rm", "--platform=linux/amd64", "--pull=never", "--cpus=1",
        f"--cpuset-cpus={cpu}", f"--label={LABEL}={name}", "--env", "TMPDIR=/var/tmp",
        "--mount", f"type=bind,source={ROOT},target=/trial,readonly",
    ]
    for key, value in profile.get("benchmark_environment", {}).items():
        args.extend(["--env", f"{key}={value}"])
    if name == "websockets":
        args.extend(["--env", f"TRIAL_WEBSOCKETS_SOURCE=/trial/{checkout.relative_to(ROOT)}"])
    args.extend([
        STOCK, "bash", "/trial/benchmark_pair.sh", f"/trial/{stock.parent.relative_to(ROOT)}",
        f"/trial/{now.parent.relative_to(ROOT)}", profile.get("import_module", project["import_module"]),
    ])
    if extra := profile.get("benchmark_dependencies"):
        args.extend(extra)
    with log.open("w") as errors, output.open("w") as samples:
        try:
            run = subprocess.run(args, stdout=samples, stderr=errors, timeout=360)
        except subprocess.TimeoutExpired:
            return {"error": "Import benchmark timed out", "log": str(log.relative_to(ROOT))}
    if run.returncode:
        return {"error": f"Import benchmark exited {run.returncode}", "log": str(log.relative_to(ROOT))}
    try:
        return json.loads(output.read_text())
    except json.JSONDecodeError:
        return {"error": "Import benchmark did not produce valid JSON", "log": str(log.relative_to(ROOT))}


def archive_config(profile, checkout, scratch):
    config = profile.get("config")
    if config and config.startswith("https://"):
        target = scratch / "cibuildwheel.toml"
        with DISCOVER.request(config) as source, target.open("wb") as output:
            shutil.copyfileobj(source, output)
        return target
    return checkout / config if config else None


def prepare_sdist(project, checkout, scratch, cpus, setup):
    name = project["name"]
    output = scratch / "sdist"
    output.mkdir()
    cpuset = ",".join(map(str, cpus))
    args = [
        "docker", "run", "--rm", "--platform=linux/amd64", "--pull=never", f"--cpus={len(cpus)}",
        f"--cpuset-cpus={cpuset}", f"--label={LABEL}={name}",
        "--mount", f"type=bind,source={checkout},target=/input,readonly",
        "--mount", f"type=bind,source={output},target=/sdist",
        "-e", "TMPDIR=/var/tmp", STOCK, "bash", "-euc",
        "mkdir /var/tmp/source; cp -a /input/. /var/tmp/source/; cd /var/tmp/source; "
        "git -c safe.directory=/var/tmp/source status --short; "
        "export GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=safe.directory GIT_CONFIG_VALUE_0=/var/tmp/source; "
        f"{setup}; "
        "/opt/python/cp313-cp313/bin/python -Im pip install build; "
        "/opt/python/cp313-cp313/bin/python -Im build --sdist --outdir /sdist",
    ]
    gate()
    if command(args, LOGS / f"{name}-sdist.log", timeout=1800):
        raise RuntimeError("source distribution preparation failed")
    files = list(output.glob("*.tar.gz"))
    if len(files) != 1:
        raise RuntimeError("source distribution preparation did not produce exactly one archive")
    return files[0]


def prepare_tree(project, checkout, cpus, setup):
    name = project["name"]
    owner = f"{os.getuid()}:{os.getgid()}"
    cpuset = ",".join(map(str, cpus))
    args = [
        "docker", "run", "--rm", "--platform=linux/amd64", "--pull=never", f"--cpus={len(cpus)}",
        f"--cpuset-cpus={cpuset}", f"--label={LABEL}={name}", "--user", owner,
        "--mount", f"type=bind,source={checkout},target=/source", "--workdir", "/source", STOCK,
        "bash", "-euc", setup,
    ]
    gate()
    if command(args, LOGS / f"{name}-prepare.log", timeout=1800):
        raise RuntimeError("repository preparation failed")


def prepare_libpq(project, checkout, scratch, cpus, profile):
    name = project["name"]
    dependency_dir = scratch / "libpq"
    dependency_dir.mkdir()
    cpuset = ",".join(map(str, cpus))
    versions = profile["environment"]
    script = profile["libpq_cache"]
    args = [
        "docker", "run", "--rm", "--platform=linux/amd64", "--pull=never", f"--cpus={len(cpus)}",
        f"--cpuset-cpus={cpuset}", f"--label={LABEL}={name}",
        "--mount", f"type=bind,source={checkout},target=/project,readonly",
        "--mount", f"type=bind,source={dependency_dir},target=/host/tmp/libpq.build",
        "--env", "LIBPQ_BUILD_PREFIX=/host/tmp/libpq.build",
        "--env", f"LIBPQ_VERSION={versions['LIBPQ_VERSION']}",
        "--env", f"OPENSSL_VERSION={versions['OPENSSL_VERSION']}",
        "--env", f"MAKEFLAGS=-j{len(cpus)}",
        "--env", "TMPDIR=/var/tmp", "--workdir", "/var/tmp", STOCK,
        "bash", "-euc", f"trap 'chown -R {os.getuid()}:{os.getgid()} /host/tmp/libpq.build' EXIT; bash /project/{script}",
    ]
    gate()
    suffix = "-benchmark-rebuild" if profile.get("benchmark_only") else ""
    if command(args, LOGS / f"{name}-libpq-cache{suffix}.log", timeout=3600):
        raise RuntimeError("shared libpq build failed")


def save_result(project, stock, now, timings):
    name = project["name"]
    row = result_record(project, stock, now, timings)
    target = LOGS / f"{name}-pair.json"
    staged = target.with_suffix(".tmp")
    staged.write_text(json.dumps(row, indent=2, sort_keys=True) + "\n")
    staged.replace(target)
    print(name, stock["cibuildwheel"], now["cibuildwheel"], row["regression_classification"], flush=True)


def run(project, profile, cpus):
    name = project["name"]
    previous = LOGS / f"{name}-pair.json"
    if previous.exists() and not profile.get("benchmark_only"):
        return
    with tempfile.TemporaryDirectory(prefix=f"{name}.", dir=TMP) as location:
        scratch = Path(location)
        checkout = scratch / "src"
        pilot = name == "msgpack" and (TMP / "msgpack-stock/repaired_wheel").exists()
        if not pilot:
            clone = ["git", "-c", f"http.userAgent={DISCOVER.USER_AGENT}", "-c", "advice.detachedHead=false",
                     "clone", "--quiet", "--depth", "1", "--single-branch", "--branch", project["tag"]]
            if profile.get("submodules"):
                clone.extend(["--recurse-submodules", "--shallow-submodules", "--jobs", "1"])
            clone.extend([project["repository"] + ".git", checkout])
            if command(clone, LOGS / f"{name}-checkout.log", timeout=900):
                raise RuntimeError("tag checkout failed")
            commit = subprocess.check_output(["git", "-C", checkout, "rev-parse", "HEAD"], text=True).strip()
            if commit != project["commit"]:
                raise RuntimeError(f"tag resolved to unexpected commit {commit}")
        config = archive_config(profile, checkout, scratch)
        if setup := profile.get("prepare_tree"):
            prepare_tree(project, checkout, cpus, setup)
        if profile.get("libpq_cache"):
            prepare_libpq(project, checkout, scratch, cpus, profile)
        sdist = (prepare_sdist(project, checkout, scratch, cpus, profile.get("prepare_sdist", "true"))
                 if profile.get("sdist") else None)
        stock, stock_wheel = build_variant(project, "stock", STOCK, profile, checkout, scratch, config, cpus, pilot, sdist)
        now, now_wheel = build_variant(project, "now", NOW, profile, checkout, scratch, config, cpus, pilot, sdist)
        timings = timing(project, profile, stock_wheel, now_wheel, cpus[0], checkout, pilot) if stock_wheel and now_wheel else None
        if profile.get("benchmark_only"):
            final = json.loads(previous.read_text())
            final["benchmark_rebuild"] = result_record(project, stock, now, timings)
            if timings and timings.get("pairs"):
                if (final["paired_import_timings"] or {}).get("error"):
                    final["initial_benchmark_error"] = final["paired_import_timings"]
                final["paired_import_timings"] = timings
            staged = previous.with_suffix(".tmp")
            staged.write_text(json.dumps(final, indent=2, sort_keys=True) + "\n")
            staged.replace(previous)
            print(name, "benchmark replay", bool(timings and timings.get("pairs")), flush=True)
        else:
            save_result(project, stock, now, timings)
        container_cleanup(name)


def pipeline(lane, profiles, cpus):
    with (TMP / f"lane-{SCHEDULER.index(cpus)}.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        os.sched_setaffinity(0, cpus)
        for project in lane:
            name = project["name"]
            try:
                run(project, profiles.get(name, {}), cpus)
            except Exception as error:
                print(name, type(error).__name__, error, flush=True)
                (LOGS / f"{name}-pipeline-error.txt").write_text(f"{type(error).__name__}: {error}\n")
                container_cleanup(name)
                container_cleanup(f"{name}-db")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("names", nargs="+")
    parser.add_argument("--lanes", type=int, choices=[1, 2, 3], default=3)
    parser.add_argument("--lane-offset", type=int, choices=[0, 1, 2], default=0)
    parser.add_argument("--retry", action="append", default=[])
    parser.add_argument("--skip-project-tests", action="store_true")
    parser.add_argument("--benchmark-only", action="store_true")
    args = parser.parse_args()
    if args.lane_offset + args.lanes > len(SCHEDULER):
        parser.error("The requested lane set exceeds the 12-CPU allocation")
    profiles = json.loads((ROOT / "profiles.json").read_text())
    if args.skip_project_tests:
        for name in args.names:
            profile = profiles.setdefault(name, {})
            profile.setdefault("environment", {}).update({"CIBW_TEST_SKIP": "*", "CIBW_TEST_COMMAND": ""})
            profile["skip_project_tests"] = True
    if args.benchmark_only and not args.skip_project_tests:
        parser.error("--benchmark-only requires --skip-project-tests")
    if args.benchmark_only:
        for name in args.names:
            profiles.setdefault(name, {})["benchmark_only"] = True
    projects = {project["name"]: project for project in json.loads((ROOT / "results.json").read_text())["projects"]}
    for name in args.retry:
        suffixes = ("stock.log", "now.log", "pair.json", "import.json", "benchmark.log", "pipeline-error.txt",
                    "stock-settings.json", "now-settings.json", "sdist.log", "prepare.log", "checkout.log")
        previous_files = [LOGS / f"{name}-{suffix}" for suffix in suffixes]
        sequence = 1
        while any(path.with_name(f"{path.name}.attempt-{sequence}").exists() for path in previous_files):
            sequence += 1
        for previous in previous_files:
            if previous.is_file():
                previous.rename(previous.with_name(f"{previous.name}.attempt-{sequence}"))
    chosen = [projects[name] for name in args.names]
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.lanes) as pool:
        work = [pool.submit(pipeline, chosen[i::args.lanes], profiles, SCHEDULER[args.lane_offset + i])
                for i in range(args.lanes)]
        for slot in work:
            slot.result()


if __name__ == "__main__":
    main()
