import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import resource
import shlex
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request

HERE = pathlib.Path(__file__).resolve().parent
LTS = "26.15.0"
CONTAINER = "npm-relro-wave3"
DISK_MINIMUM = 85 * (1024 ** 3)
STOCK = "/trial/gyp-stock"
NOW = "/trial/gyp"
COHORT = json.loads((HERE / "cohort.json").read_text())
SOURCES = {entry["id"]: entry for entry in json.loads((HERE / "inputs/sources.json").read_text())}

def disk_gate():
    while True:
        subprocess.run(["df", "-h", "/"], check=True)
        free = shutil.disk_usage("/").free
        if free >= DISK_MINIMUM:
            return
        print(f"Waiting for 85 GiB free on /, {free / 1024**3:.2f} GiB available", flush=True)
        time.sleep(20 if free >= 80 * 1024**3 else 120)

def call(command, log, cwd, env, seconds=600):
    with log.open("w") as dest:
        dest.write("$ " + shlex.join(command) + "\n")
        dest.flush()
        started = time.monotonic()
        process = subprocess.run(["timeout", "--kill-after=5s", str(seconds), *command],
                                 cwd=cwd, env=env, stdout=dest, stderr=subprocess.STDOUT)
    return {"rc": process.returncode, "seconds": round(time.monotonic() - started, 2),
            "log": str(log.relative_to("/"))}

def read(command):
    return subprocess.run(command, capture_output=True, text=True, check=True).stdout

def node(version, logdir, env):
    root = pathlib.Path(f"/trial/node/node-v{version}-linux-x64")
    archive = f"node-v{version}-linux-x64.tar.xz"
    command = rf'''
set -euo pipefail
if test -x {root}/bin/node; then exit 0; fi
cd /trial/node
base=https://nodejs.org/dist/v{version}
curl -fsSL --retry 2 "$base/{archive}" -o "{archive}"
curl -fsSL --retry 2 "$base/SHASUMS256.txt" | awk '$2=="{archive}"' | sha256sum -c
tar -xJf "{archive}"
rm "{archive}"
'''
    result = call(["flock", f"/trial/node/{version}.lock", "bash", "-c", command],
                  logdir / f"node-{version}.log", "/trial", env, 90)
    if result["rc"]:
        raise RuntimeError(f"Node {version} setup failed, {result['log']}")
    return root

def unpack(path, expected, dest):
    with path.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise RuntimeError(f"Source checksum mismatch for {path.name}")
    dest.mkdir(parents=True, exist_ok=True)
    subprocess.run(["tar", "xzf", str(path), "--strip-components=1", "-C", str(dest)], check=True)

def stage_test_peer(config, workdir):
    peer = config.get("test_peer")
    if not peer:
        return
    archive = workdir / (peer["package"] + "-test-peer.tgz")
    with urllib.request.urlopen(peer["url"], timeout=30) as response, archive.open("wb") as stream:
        shutil.copyfileobj(response, stream)
    unpack(archive, peer["sha256"], workdir / "node_modules" / peer["package"])
    archive.unlink()

def stage_wasm_fixture(fixture, workdir):
    archive = workdir / "wasm-fixture.tgz"
    with urllib.request.urlopen(fixture["url"], timeout=30) as response, archive.open("wb") as stream:
        shutil.copyfileobj(response, stream)
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != fixture["sha256"]:
        raise RuntimeError("WASM fixture archive checksum mismatch")
    with tarfile.open(archive) as files:
        for filename in ("liblzma.js", "liblzma.wasm"):
            dest = workdir / "src" / "wasm" / filename
            with files.extractfile("package/lib/wasm/" + filename) as source, dest.open("wb") as stream:
                shutil.copyfileobj(source, stream)
    archive.unlink()

def scan(binary, log, relative):
    headers = read(["readelf", "-Wl", binary])
    dynamic = read(["readelf", "-Wd", binary])
    symbols = read(["readelf", "--dyn-syms", "--wide", binary])
    relocs = read(["readelf", "-Wr", binary])
    imports = sorted({(parts[7].split("@")[0], parts[4], parts[5])
                      for line in symbols.splitlines()
                      if len(parts := line.split()) >= 8 and parts[6] == "UND"})
    path = log / (relative.replace("/", "__") + ".elf.txt")
    path.write_text(headers + dynamic + "\nUndefined dynamic symbols\n" +
                    "\n".join(" ".join(x) for x in imports) + "\n")
    with binary.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"path": relative, "sha256": sha, "gnu_relro": "GNU_RELRO" in headers,
            "bind_now": bool(re.search(r"\bBIND_NOW\b|\(FLAGS_1\).*\bNOW\b", dynamic)),
            "node_api": any("napi_register_module_v" in line and " UND " not in line for line in symbols.splitlines()),
            "jump_slots": sorted({x.split()[4] for x in relocs.splitlines() if "JUMP_SLOT" in x and len(x.split()) > 4}),
            "needed": re.findall(r"\(NEEDED\).*?\[(.*?)\]", dynamic),
            "undefined": imports}

def load(binary, cwd, runtime, log, env, eager=False):
    probe = "var a=require(process.argv[1]); console.log(JSON.stringify({node:process.version,napi:process.versions.napi,modules:process.versions.modules,exports:Object.keys(a)}))"
    command = [str(runtime / "bin/node"), "-e", probe, str(binary)]
    local = env | ({"LD_BIND_NOW": "1"} if eager else {})
    result = call(command, log, cwd, local, 30)
    content = log.read_text(errors="replace")
    result["undefined_symbol"] = next(iter(re.findall(r"undefined symbol: ([^,\s]+)", content)), None)
    result["abi_mismatch"] = "NODE_MODULE_VERSION" in content or "Module did not self-register" in content
    return result

def test_suite(package, config, cwd, binary_paths, logdir, arm, env):
    scripts = package.get("scripts", {})
    command = config.get("test") or ("npm test" if "test" in scripts else None)
    if not command:
        return {"status": "no suite command"}
    trace = logdir / f"{arm}-test.dlopen.jsonl"
    trace.unlink(missing_ok=True)
    test_env = env | {"NODE_OPTIONS": "--require=/evidence/trace-dlopen.cjs", "TRIAL_TRACE": str(trace)}
    result = call(["bash", "-c", command], logdir / f"{arm}-test.log", cwd, test_env,
                  config.get("suite_timeout", 240))
    events = [json.loads(x) for x in trace.read_text().splitlines()] if trace.exists() else []
    loaded = sorted({str(pathlib.Path(x["path"]).resolve().relative_to(cwd)) for x in events
                     if x["ok"] and pathlib.Path(x["path"]).resolve() in binary_paths})
    result["matched_loads"] = loaded
    result["status"] = "fail" if result["rc"] else ("pass" if loaded else "native build unverified")
    return result

def run_case(case, group=None):
    source = SOURCES[case]
    config = COHORT[case]
    if group and group in config.get("variants", {}):
        config = config | config["variants"][group]
    runtimes = {config["old"], LTS, *config.get("extra", [])}
    default_headers = config.get("headers", LTS)
    headers = config["old"] if group == "old-abi" else default_headers
    logdir = pathlib.Path("/logs/packages") / (case + ("--" + group if group else ""))
    logdir.mkdir(parents=True, exist_ok=True)
    result = {"source": source, "configuration": config, "headers": headers, "variant": group, "arms": {}}
    result_path = logdir / "result.json"

    def save():
        result_path.write_text(json.dumps(result, indent=2) + "\n")

    workdir = pathlib.Path("/trial/builds") / logdir.name
    if workdir.exists():
        shutil.rmtree(workdir)
    workdir.mkdir(parents=True)
    env = {key: os.environ[key] for key in ("PATH", "LANG") if key in os.environ}
    env.update(HOME="/trial/home", TMPDIR="/trial/tmp", npm_config_cache="/trial/npm-cache",
               npm_config_jobs="3", MAKEFLAGS="-j3", CMAKE_BUILD_PARALLEL_LEVEL="3",
               UV_THREADPOOL_SIZE="4", PATH="/trial/node/lts/bin:" + env["PATH"], CI="true")
    env.update(config.get("env", {}))
    try:
        unpack(pathlib.Path("/trial/archives") / (case + ".tgz"), source["sha256"], workdir)
        for module in source.get("submodules", []):
            unpack(pathlib.Path("/trial/archives") / module["archive"], module["sha256"], workdir / module["path"])
        package = json.loads((workdir / "package.json").read_text())
        result["source_package_version"] = package["version"]
        base = workdir / config.get("subdir", "")
        runtime_paths = {version: node(version, logdir, env) for version in sorted(runtimes | {headers})}
        extra = config.get("install_extra", [])
        peer_mode = [] if extra else ["--legacy-peer-deps"]
        command = ["npm", "install", "--ignore-scripts", "--no-fund", "--no-audit", *peer_mode, *extra]
        if config.get("pnpm"):
            env["PATH"] = "/trial/pnpm/node_modules/.bin:" + env["PATH"]
            command = ["pnpm", "install", "--ignore-scripts", "--frozen-lockfile", "--store-dir=/trial/pnpm-store"]
        result["install"] = call(command, logdir / "install.log", workdir, env, 240)
        if result["install"]["rc"]:
            return result
        stage_test_peer(config, workdir)
        if fixture := config.get("wasm_fixture"):
            stage_wasm_fixture(fixture, workdir)
        lock = workdir / ("pnpm-lock.yaml" if config.get("pnpm") else "package-lock.json")
        if lock.is_file():
            with lock.open("rb") as stream:
                result["dependency_lock_sha256"] = hashlib.file_digest(stream, "sha256").hexdigest()
        shutil.rmtree(workdir / "prebuilds", ignore_errors=True)
        for pattern in ("@parcel/watcher-linux-*", "@msgpackr-extract/msgpackr-extract-linux-*",
                        "@cbor-extract/cbor-extract-linux-*", "@lmdb/lmdb-linux-*", "@img/sharp-linux-*"):
            for p in (workdir / "node_modules").glob(pattern):
                shutil.rmtree(p)
        if command := config.get("prepare"):
            save()
            disk_gate()
            result["prepare"] = call(["bash", "-c", command], logdir / "prepare.log", workdir, env, 240)
        for arm, gyp in [("stock", STOCK), ("now", NOW)]:
            shutil.rmtree(base / "build", ignore_errors=True)
            shutil.rmtree(logdir / arm, ignore_errors=True)
            save()
            disk_gate()
            arm_result = {"binaries": []}
            result["arms"][arm] = arm_result
            gyp_env = env | {"npm_config_nodedir": str(runtime_paths[headers]), "npm_config_target": headers,
                             "npm_config_node_gyp": gyp + "/bin/node-gyp.js"}
            command = ["node", gyp + "/bin/node-gyp.js", "rebuild", "--jobs=3", "--verbose",
                       "--nodedir=" + str(runtime_paths[headers]), *config.get("gyp_args", [])]
            arm_result["build"] = call(command, logdir / f"{arm}-build.log", base, gyp_env, 720)
            if arm_result["build"]["rc"]:
                continue
            arm_dir = logdir / arm
            arm_dir.mkdir()
            candidates = sorted((base / "build" / config.get("build_type", "Release")).glob("*.node"))
            for binary in candidates:
                entry = scan(binary, arm_dir, str(binary.relative_to(workdir)))
                arm_result["binaries"].append(entry)
                entry["loads"] = {}
                for version in sorted(runtimes):
                    prefix = f"{arm}-{binary.stem}-{version}"
                    observed = load(binary, workdir, runtime_paths[version],
                                    logdir / (prefix + ".load.log"), env)
                    entry["loads"][version] = observed
                    if arm == "stock":
                        observed["forced_now"] = load(binary, workdir, runtime_paths[version],
                                                      logdir / (prefix + ".forced-now.log"), env, True)
                    else:
                        symbol = observed["undefined_symbol"]
                        if symbol and re.match(r"^[A-Za-z0-9_.$@]+$", symbol):
                            exported = read(["nm", "-D", "--defined-only", runtime_paths[version] / "bin/node"])
                            observed["node_exports_symbol"] = any(line.split()[-1].split("@")[0] == symbol
                                                                  for line in exported.splitlines() if line.split())
                            observed["is_jump_slot"] = symbol in entry["jump_slots"]
            if not group or config.get("test_variant"):
                arm_result["suite"] = test_suite(package, config, workdir,
                                                  {x.resolve() for x in candidates}, logdir, arm, gyp_env)
        return result
    except (OSError, RuntimeError, subprocess.SubprocessError) as error:
        result["error"] = str(error)
        return result
    finally:
        save()
        shutil.rmtree(workdir)

def launch(case, group=None):
    disk_gate()
    args = ["docker", "exec", CONTAINER, "python3", "-I", "/evidence/run_trial.py", "container", case]
    if group:
        args.append(group)
    completed = subprocess.run(args)
    print(f"{case} {group or 'primary'} exited {completed.returncode}", flush=True)
    return completed.returncode

if __name__ == "__main__":
    if sys.argv[1] == "container":
        resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
        run_case(*sys.argv[2:])
    else:
        cases = sys.argv[2:]
        if cases:
            planned = [entry.split("--", 1) for entry in cases]
        else:
            planned = [[case] for case in COHORT]
            planned += [[case, "old-abi"] for case in COHORT if COHORT[case].get("per_abi")]
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(launch, *entry) for entry in planned]
            if any(job.result() for job in jobs):
                sys.exit(1)
