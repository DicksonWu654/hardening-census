import concurrent.futures
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tarfile

from run_trial import COHORT, SOURCES, call, stage_test_peer, test_suite, unpack
from scan_published import artifact

SUITES = {
    "bufferutil": ("package/prebuilds/linux-x64/bufferutil.node", "bufferutil.node", "node_modules/.bin/mocha"),
    "utf-8-validate": ("package/prebuilds/linux-x64/utf-8-validate.node", "validation.node", "node_modules/.bin/mocha"),
    "bcrypt": ("package/prebuilds/linux-x64/bcrypt.glibc.node", "bcrypt_lib.node", "node_modules/.bin/jest --runInBand"),
    "msgpackr-extract": ("package/node.napi.glibc.node", "extract.node", "node index.js && node test/range.cjs && node test/strings.cjs"),
    "cbor-extract": ("package/node.napi.glibc.node", "cbor-extract.node", "node index.js && node test/scan.cjs && node test/strings.cjs"),
    "secp256k1": ("package/prebuilds/linux-x64/secp256k1.glibc.node", "addon.node", "make test-tap"),
    "keccak": ("package/prebuilds/linux-x64/node.napi.glibc.node", "keccak.node", "make test-tap"),
    "argon2": ("package/prebuilds/linux-x64/argon2.glibc.node", "argon2.node", "node --test test.cjs"),
    "@parcel__watcher": ("package/watcher.node", "watcher.node", COHORT["@parcel__watcher"]["test"]),
    "@mongodb-js__zstd": ("build/Release/zstd.node", "zstd.node", "node_modules/.bin/mocha test/*.js"),
    "canvas": ("build/Release/canvas.node", "canvas.node", "node_modules/.bin/mocha test/*.test.js"),
    "sqlite3": ("build/Release/node_sqlite3.node", "node_sqlite3.node", COHORT["sqlite3"]["test"]),
    "keytar": ("build/Release/keytar.node", "keytar.node", COHORT["keytar"]["test"]),
    "re2": ("re2.node", "re2.node", "node_modules/.bin/tape6 --flags FO"),
    "tree-sitter": ("package/prebuilds/linux-x64/tree-sitter.node", "tree-sitter.node", "node --test 'test/**/*.js'"),
    "tree-sitter-bash": ("package/prebuilds/linux-x64/tree-sitter-bash.node", "tree-sitter-bash.node", "node --test bindings/node/*_test.js"),
    "tree-sitter-javascript": ("package/prebuilds/linux-x64/tree-sitter-javascript.node", "tree-sitter-javascript.node", "node --test bindings/node/*_test.js"),
}

def run(case):
    source = SOURCES[case]
    old_path, new_name, command = SUITES[case]
    work = pathlib.Path("/trial/published-suites") / case
    log = pathlib.Path("/logs/published-suites") / case
    work.mkdir(parents=True, exist_ok=True)
    log.mkdir(parents=True, exist_ok=True)
    result = {"name": source["name"], "version": source["version"], "cases": {}}
    env = {"PATH": "/trial/node/lts/bin:" + os.environ["PATH"], "HOME": "/trial/home",
           "TMPDIR": "/trial/tmp", "npm_config_cache": "/trial/npm-cache", "CI": "true"}
    try:
        unpack(pathlib.Path("/trial/archives") / (case + ".tgz"), source["sha256"], work)
        for module in source.get("submodules", []):
            unpack(pathlib.Path("/trial/archives") / module["archive"], module["sha256"], work / module["path"])
        package = json.loads((work / "package.json").read_text())
        extra = COHORT[case].get("install_extra", [])
        peer_mode = [] if extra else ["--legacy-peer-deps"]
        result["install"] = call(["npm", "install", "--ignore-scripts", "--no-fund", "--no-audit",
                                  *peer_mode, *extra], log / "install.log", work, env, 180)
        if result["install"]["rc"]:
            return
        stage_test_peer(COHORT[case], work)
        shutil.rmtree(work / "prebuilds", ignore_errors=True)
        url, sha, archive = artifact(case, source, work)
        result.update(artifact=url, sha256=sha)
        binary = work / "build" / "Release" / new_name
        binary.parent.mkdir(parents=True, exist_ok=True)
        if archive.suffix == ".br":
            subprocess.run(["brotli", "-d", archive, "-o", binary], check=True)
        else:
            with tarfile.open(archive) as files:
                names = [m for m in files.getmembers() if m.isfile() and m.name.removeprefix("./") == old_path]
                if not names:
                    raise RuntimeError("Published addon path missing: " + old_path)
                with files.extractfile(names[0]) as src, binary.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                if case == "canvas":
                    files.extractall(work, members=[m for m in files if ".so" in m.name], filter="data")
        order = ("eager", "lazy") if case == "sqlite3" else ("lazy", "eager")
        result["order"] = order
        for mode in order:
            local_env = env | ({"TRIAL_EAGER_ADDON": str(binary)} if mode == "eager" else {})
            if case == "keytar":
                home = work / ("home-" + mode)
                home.mkdir(mode=0o700)
                local_env.update(HOME=str(home), XDG_RUNTIME_DIR=str(home))
            suite_config = COHORT[case] | {"test": command}
            result["cases"][mode] = test_suite(package, suite_config, work, {binary}, log, mode, local_env)
    except (OSError, RuntimeError, subprocess.SubprocessError, tarfile.TarError) as error:
        result["error"] = str(error)
    finally:
        (log / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        shutil.rmtree(work)
    print(case, {k:v["status"] for k,v in result["cases"].items()}, result.get("error", ""), flush=True)

if __name__ == "__main__":
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(run, sys.argv[1:] or SUITES))
