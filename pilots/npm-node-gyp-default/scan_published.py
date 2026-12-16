import base64
import concurrent.futures
import hashlib
import json
import os
import pathlib
import re
import resource
import shutil
import subprocess
import sys
import tarfile
import urllib.error
import urllib.parse
import urllib.request

from run_trial import COHORT, LTS, SOURCES, call, read, scan

VARIANTS = {
    "sharp": "@img/sharp-linux-x64",
    "@parcel__watcher": "@parcel/watcher-linux-x64-glibc",
    "msgpackr-extract": "@msgpackr-extract/msgpackr-extract-linux-x64",
    "lmdb": "@lmdb/lmdb-linux-x64",
    "cbor-extract": "@cbor-extract/cbor-extract-linux-x64",
    "@lydell__node-pty": "@lydell/node-pty-linux-x64",
    "@duckdb__node-bindings": "@duckdb/node-bindings-linux-x64",
    "koffi": "@koromix/koffi-linux-x64",
}
RELEASE_FILE = {
    "canvas": "canvas-v3.2.5-napi-v7-linux-x64.tar.gz",
    "@mongodb-js__zstd": "zstd-v7.0.1-napi-v9-linux-x64.tar.gz",
    "keytar": "keytar-v7.9.0-napi-v3-linux-x64.tar.gz",
    "sqlite3": "sqlite3-v6.0.1-napi-v6-linux-x64.tar.gz",
    "re2": "linux-x64-147.br",
}
EXTRA = {
    "@lydell__node-pty": "20.19.6",
    "@duckdb__node-bindings": "24.0.0",
    "koffi": "20.19.6",
}
EXCLUDE = re.compile(r"darwin|win32|linuxmusl|musl|linux-arm|android|freebsd|s390x|ppc64|riscv|linux-ia32|osx")
LOAD_JS = """var path=process.argv[1], mode=process.argv[2];
var m=new (require('module'))(path,module);
var dlopen=require('os').constants.dlopen;
if (dlopen) process.dlopen(m,path,dlopen['RTLD_'+mode]);
else m.exports=require(path);
console.log(JSON.stringify({node:process.version,napi:process.versions.napi,modules:process.versions.modules,exports:Object.keys(m.exports)}));"""

def fetch(url, dest):
    with urllib.request.urlopen(url, timeout=45) as response, dest.open("wb") as path:
        shutil.copyfileobj(response, path)
    with dest.open("rb") as path:
        return hashlib.file_digest(path, "sha256").hexdigest()

def registry(name, version):
    url = f"https://registry.npmjs.org/{urllib.parse.quote(name, safe='@')}/{version}"
    with urllib.request.urlopen(url, timeout=25) as response:
        return json.load(response)["dist"]

def artifact(case, source, work):
    version = source["version"]
    for tag in (f"v{version}", version):
        if case not in RELEASE_FILE:
            break
        url = f"https://github.com/{source['repo']}/releases/download/{tag}/{RELEASE_FILE[case]}"
        archive = work / RELEASE_FILE[case]
        try:
            sha = fetch(url, archive)
            return url, sha, archive
        except urllib.error.HTTPError as error:
            if error.code not in (403, 404):
                raise
    if case in RELEASE_FILE:
        raise RuntimeError(f"Release asset unavailable: {RELEASE_FILE[case]}")
    name = VARIANTS.get(case, source["name"])
    dist = registry(name, version)
    archive = work / "published.tgz"
    sha = fetch(dist["tarball"], archive)
    algorithm, encoded = dist["integrity"].split("-", 1)
    with archive.open("rb") as stream:
        actual = base64.b64encode(hashlib.file_digest(stream, algorithm).digest()).decode()
    if actual != encoded:
        raise RuntimeError(f"Registry integrity mismatch: {dist['tarball']}")
    return dist["tarball"], sha, archive

def runtime(version, work):
    exe = pathlib.Path(f"/trial/node/node-v{version}-linux-x64/bin/node")
    if exe.exists():
        return exe
    name = f"node-v{version}-linux-x64"
    tar_name = name + ".tar.xz"
    root = f"https://nodejs.org/dist/v{version}"
    archive = work / tar_name
    digest = fetch(f"{root}/{tar_name}", archive)
    with urllib.request.urlopen(f"{root}/SHASUMS256.txt", timeout=25) as stream:
        lines = [line.decode().split() for line in stream if line.strip()]
    expected = next(sha for sha, filename in lines if filename == tar_name)
    if digest != expected:
        raise RuntimeError(f"Node digest mismatch: {version}")
    subprocess.run(["tar", "xJf", archive, "-C", work, f"{name}/bin/node"], check=True)
    archive.unlink()
    return work / name / "bin/node"

def run(case):
    source = SOURCES[case]
    work = pathlib.Path("/trial/published") / case
    work.mkdir(parents=True, exist_ok=True)
    log = pathlib.Path("/logs/published") / case
    log.mkdir(parents=True, exist_ok=True)
    result = {"source": source["name"], "version": source["version"], "binaries": []}
    try:
        url, sha, archive = artifact(case, source, work)
        result.update(artifact=url, sha256=sha)
        if archive.suffix == ".br":
            subprocess.run(["brotli", "-d", archive, "-o", work / "re2.node"], check=True)
        else:
            with tarfile.open(archive) as stream:
                native = [m for m in stream if m.isfile() and not EXCLUDE.search(m.name)
                          and (m.name.endswith(".node") or re.search(r"\.so(?:\.[0-9]+)*$", m.name))]
                stream.extractall(work, members=native, filter="data")
        archive.unlink()
        candidates = [p for p in sorted(work.rglob("*.node")) if
                      "Advanced Micro Devices X86-64" in read(["readelf", "-h", p])]
        if not candidates:
            raise RuntimeError("No Linux x64 addon in artifact")
        env = {"PATH": os.environ["PATH"], "LANG": "C.UTF-8"}
        extras = COHORT.get(case, {}).get("extra", [])
        old = COHORT.get(case, {}).get("old", EXTRA.get(case))
        versions = sorted({version for version in [LTS, old, *extras] if version})
        paths = {version: runtime(version, work) for version in versions}
        if case == "sharp":
            dist = registry("@img/sharp-libvips-linux-x64", "1.3.5")
            lib_archive = work / "libvips.tgz"
            result["libvips"] = {"url": dist["tarball"], "sha256": fetch(dist["tarball"], lib_archive)}
            with tarfile.open(lib_archive) as stream:
                stream.extractall(work / "libvips", members=[m for m in stream if ".so" in m.name], filter="data")
            env["LD_LIBRARY_PATH"] = str(work / "libvips" / "package" / "lib")
        for index, binary in enumerate(candidates):
            relative = str(binary.relative_to(work))
            entry = scan(binary, log, relative)
            entry["loads"] = {}
            result["binaries"].append(entry)
            for version, exe in paths.items():
                observed = {}
                for mode in ("LAZY", "NOW"):
                    path = log / f"{index}-{version}-{mode}.log"
                    legacy = int(version.split(".")[0]) < 10
                    load_env = env | ({"LD_BIND_NOW": "1"} if legacy and mode == "NOW" else {})
                    row = call([str(exe), "-e", LOAD_JS, str(binary), mode], path, work, load_env, 20)
                    row["mode_control"] = "LD_BIND_NOW" if legacy else "process.dlopen flags"
                    output = path.read_text(errors="replace")
                    symbol = next(iter(re.findall(r"undefined symbol: ([^,\s]+)", output)), None)
                    row["undefined_symbol"] = symbol
                    row["abi_mismatch"] = "NODE_MODULE_VERSION" in output or "Module did not self-register" in output
                    if symbol:
                        exported = read(["nm", "-D", "--defined-only", exe])
                        row["node_exports_symbol"] = any(line.split()[-1].split("@")[0] == symbol
                                                         for line in exported.splitlines() if line.split())
                        row["is_jump_slot"] = symbol in entry["jump_slots"]
                    observed[mode.lower()] = row
                entry["loads"][version] = observed
    except (OSError, RuntimeError, subprocess.SubprocessError, tarfile.TarError) as error:
        result["error"] = str(error)
    finally:
        (log / "result.json").write_text(json.dumps(result, indent=2) + "\n")
        shutil.rmtree(work)
    print(case, len(result["binaries"]), result.get("error", ""), flush=True)

if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    ordered = ["@parcel__watcher", "msgpackr-extract", "lmdb", "cbor-extract", "sharp",
               "@datadog__pprof", "bufferutil", "utf-8-validate", "canvas", "bcrypt", "re2",
               "koffi", "@duckdb__node-bindings", "@mongodb-js__zstd", "keytar", "tree-sitter",
               "node-liblzma", "argon2", "tree-sitter-bash", "secp256k1", "@lydell__node-pty",
               "sqlite3", "keccak", "tree-sitter-javascript", "better-sqlite3"]
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(run, sys.argv[1:] or ordered))
