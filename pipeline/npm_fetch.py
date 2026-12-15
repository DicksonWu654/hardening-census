import argparse
import base64
import concurrent.futures
import contextlib
import ctypes
import fcntl
import hashlib
import http.client
import io
import json
import os
import re
import shutil
import ssl
import stat
import subprocess
import sys
import tarfile
import tempfile
import threading
import time
import zipfile
from email.utils import parsedate_to_datetime
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urljoin, urlsplit


USER_AGENT = "hardening-census/0.1"
MAX_DOWNLOAD = 512 * 1024**2
MAX_UNPACKED = 2 * 1024**3
MAX_EXTRACTED = 1024**3
MIN_FREE = 50_000_000_000
MAX_DATA = 40_000_000_000
MACHO = {bytes.fromhex(magic) for magic in (
    "feedface", "cefaedfe", "feedfacf", "cffaedfe",
    "cafebabe", "bebafeca", "cafebabf", "bfbafeca",
)}
PACKAGE_RE = re.compile(r"(?:@[a-zA-Z0-9_.~-]+/)?[a-zA-Z0-9_.~-]+\Z")
SSL_CONTEXT = ssl.create_default_context()
CONNECTIONS = threading.local()
DOWNLOADS_PACE = threading.Lock()
downloads_next = 0.0
PUBLIC_HOSTS = {
    "registry.npmjs.org", "api.npmjs.org", "packages.ecosyste.ms",
    "github.com", "api.github.com", "objects.githubusercontent.com",
    "release-assets.githubusercontent.com", "github-releases.githubusercontent.com",
    "storage.googleapis.com", "dl.mapbox.com", "node-pre-gyp-binaries.s3.amazonaws.com",
    "node-precompiled-binaries.grpc.io",
    "npm.duckdb.org",
    "cdn-static.ada.support", "cdn.playwright.dev", "playwright.azureedge.net",
}
S3_HOST = re.compile(r"(?:[a-z0-9.-]+\.)?s3(?:[.-][a-z0-9-]+)?\.amazonaws\.com\Z")


class HTTPStatus(Exception):
    def __init__(self, status, url):
        self.status = status
        super().__init__(f"HTTP {status} {url}")


class DiskLimit(RuntimeError):
    pass


def package_name(name):
    if (not isinstance(name, str) or not PACKAGE_RE.fullmatch(name)
            or any(part in {".", "..", "@.", "@.."} for part in name.split("/"))):
        raise ValueError(f"invalid npm package name {name!r}")
    return name


def public_url(url, registry=False):
    parts = urlsplit(url)
    host = parts.hostname
    if (parts.scheme != "https" or parts.netloc != host or parts.fragment
            or any(ord(char) < 33 for char in url) or "\\" in url
            or (registry and host != "registry.npmjs.org")
            or not host or (host not in PUBLIC_HOSTS and not S3_HOST.fullmatch(host))):
        raise ValueError(f"unsupported public URL {url!r}")
    return parts


def retry_delay(header, attempt):
    delay = 1.5 * 2**attempt
    if header:
        try:
            delay = max(delay, float(header))
        except ValueError:
            try:
                delay = max(delay, parsedate_to_datetime(header).timestamp() - time.time())
            except (TypeError, ValueError, OverflowError):
                pass
    return min(delay, 60)


def pace_downloads(delay=0):
    global downloads_next
    while True:
        with DOWNLOADS_PACE:
            now = time.monotonic()
            if delay:
                downloads_next = max(downloads_next, now + delay)
                return
            wait = downloads_next - now
            if wait <= 0:
                downloads_next = now + 0.075
                return
        time.sleep(wait)


def request(url, method="GET", consume=lambda response: response.read(), registry=False, gzip=False):
    initial = url
    attempts = 7 if urlsplit(url).hostname == "api.npmjs.org" else 4
    for attempt in range(attempts):
        retry_after = None
        url = initial
        connection = None
        try:
            for _ in range(6):
                parts = public_url(url, registry)
                if parts.hostname == "api.npmjs.org":
                    pace_downloads()
                pool = vars(CONNECTIONS)
                connection = pool.get(parts.hostname)
                if connection is None:
                    if len(pool) >= 8:
                        pool.pop(next(iter(pool))).close()
                    connection = http.client.HTTPSConnection(parts.hostname, timeout=25, context=SSL_CONTEXT)
                    pool[parts.hostname] = connection
                target = parts.path or "/"
                if parts.query:
                    target += "?" + parts.query
                headers = {"User-Agent": USER_AGENT}
                if gzip:
                    headers["Accept-Encoding"] = "gzip"
                connection.request(method, target, headers=headers)
                with connection.getresponse() as response:
                    status = response.status
                    if status in {301, 302, 303, 307, 308} and response.getheader("Location"):
                        response.read(8192)
                        if not response.isclosed():
                            connection.close()
                        url = urljoin(url, response.getheader("Location"))
                        continue
                    if 200 <= status < 300:
                        try:
                            result = consume(response)
                        finally:
                            if not response.isclosed():
                                connection.close()
                        return result
                    retry_after = response.getheader("Retry-After")
                    response.read(8192)
                    if not response.isclosed():
                        connection.close()
                    raise HTTPStatus(status, url)
            raise ValueError(f"too many redirects for {initial}")
        except (OSError, http.client.HTTPException, HTTPStatus) as error:
            if connection is not None:
                connection.close()
            if isinstance(error, HTTPStatus) and error.status != 429 and not 500 <= error.status < 600:
                raise
            if isinstance(error, DiskLimit) or attempt == attempts - 1:
                raise
            delay = retry_delay(retry_after, attempt)
            if urlsplit(initial).hostname == "api.npmjs.org" and isinstance(error, HTTPStatus) and error.status == 429:
                pace_downloads(delay)
            time.sleep(delay)


def json_response(url, limit=64 * 1024**2):
    def consume(response):
        payload = response.read(limit + 1)
        if len(payload) > limit:
            raise ValueError(f"response too large for {url}")
        return json.loads(payload)
    return request(url, consume=consume)


def disk_check(data, jobs=8, extracting=True, reserved=None):
    if reserved is None:
        reserved = jobs * (MAX_DOWNLOAD + (MAX_UNPACKED if extracting else 0))
    available = shutil.disk_usage(data.parent).free
    if available < MIN_FREE:
        raise DiskLimit("insufficient space on the checkout filesystem for the 50 GB free-space floor")
    if available - MIN_FREE < reserved:
        raise DiskLimit("insufficient temporary space above the checkout filesystem free-space floor")
    total = 0
    for root, dirs, files in os.walk(data):
        dirs[:] = [name for name in dirs if not Path(root, name).is_symlink()]
        for name in files:
            try:
                total += Path(root, name).lstat().st_size
            except FileNotFoundError:
                continue
    if total >= MAX_DATA - reserved:
        raise DiskLimit("insufficient census space for the 40 GB data cap")


def artifact_reserve(artifact):
    stored = artifact.get("size")
    unpacked = artifact.get("unpacked_size")
    stored = stored if isinstance(stored, int) and stored >= 0 else MAX_DOWNLOAD
    unpacked = unpacked if isinstance(unpacked, int) and unpacked >= 0 else MAX_EXTRACTED
    return stored + min(unpacked, MAX_EXTRACTED)


def integrity_values(artifact):
    values = {}
    for token in (artifact.get("integrity") or "").split():
        algorithm, dash, digest = token.partition("-")
        if not dash or algorithm not in {"sha512", "sha384", "sha256", "sha1"}:
            continue
        values.setdefault(algorithm, set()).add(base64.b64decode(digest.split("?", 1)[0], validate=True).hex())
    if artifact.get("integrity") and not values:
        raise ValueError("artifact has no supported integrity algorithm")
    if values:
        strongest = max(values, key=lambda name: hashlib.new(name).digest_size)
        values = {strongest: values[strongest]}
    for field, algorithm in (("sha1", "sha1"), ("sha256", "sha256")):
        if artifact.get(field):
            values[algorithm] = values.get(algorithm, {artifact[field].lower()}) & {artifact[field].lower()}
    return values


def download(artifact, destination):
    url = artifact["download_url"]
    registry = artifact.get("asset_type", "registry") == "registry"
    values = integrity_values(artifact)

    def consume(response):
        stated = response.getheader("Content-Length")
        expected = artifact.get("size")
        if stated and int(stated) > MAX_DOWNLOAD or expected and expected > MAX_DOWNLOAD:
            raise ValueError("artifact exceeds download limit")
        hashes = {algorithm: hashlib.new(algorithm) for algorithm in values.keys() | {"sha256"}}
        size = 0
        with destination.open("wb") as output:
            while chunk := response.read(256 * 1024):
                size += len(chunk)
                if size > MAX_DOWNLOAD:
                    raise ValueError("artifact exceeds download limit")
                output.write(chunk)
                for digest in hashes.values():
                    digest.update(chunk)
        if stated and size != int(stated):
            raise http.client.IncompleteRead(b"", int(stated) - size)
        if expected is not None and size != expected:
            raise ValueError(f"manifest size mismatch ({expected} versus {size})")
        for algorithm, accepted in values.items():
            if hashes[algorithm].hexdigest() not in accepted:
                raise ValueError(f"{algorithm} integrity mismatch")
        return size, hashes["sha256"].hexdigest()

    return request(url, consume=consume, registry=registry)


def native_magic(prefix):
    if prefix.startswith(b"\x7fELF"):
        return "ELF"
    if prefix.startswith(b"MZ"):
        return "PE"
    if prefix[:4] in MACHO:
        if prefix[:4] == bytes.fromhex("cafebabe") and int.from_bytes(prefix[4:8], "big") > 64:
            return None
        return "Mach-O"
    return None


def linux_x64(prefix):
    return prefix.startswith(b"\x7fELF\x02\x01") and prefix[18:20] == b"\x3e\x00"


def member_path(name):
    if "\\" in name or "\x00" in name:
        return None
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or not path.parts or len(path.parts) > 60:
        return None
    return path


def unpack_brotli(source):
    library = ctypes.CDLL("libbrotlidec.so.1")
    decompress = library.BrotliDecoderDecompress
    decompress.argtypes = (ctypes.c_size_t, ctypes.c_char_p,
                           ctypes.POINTER(ctypes.c_size_t), ctypes.c_void_p)
    decompress.restype = ctypes.c_int
    if source.stat().st_size > 32 * 1024**2:
        raise ValueError("Brotli asset exceeds compressed size limit")
    compressed = source.read_bytes()
    size = ctypes.c_size_t(64 * 1024**2)
    output = ctypes.create_string_buffer(size.value)
    if decompress(len(compressed), compressed, ctypes.byref(size), output) != 1:
        raise ValueError("invalid or oversized Brotli asset")
    return output.raw[:size.value]


def inventory(source, destination=None, raw_name=None, nested=False):
    result = {"native": [], "binding_gyp": False, "package_json": {}}
    unpacked = 0
    entries = 0
    extracted = set()
    extracted_size = 0

    def inspect(name, size, opened, inside=False):
        nonlocal unpacked, entries
        entries += 1
        unpacked += size
        if unpacked > MAX_UNPACKED or entries > 300_000:
            raise ValueError("artifact exceeds archive limits")
        path = member_path(name)
        if path is None:
            return
        primary_json = len(path.parts) <= 2 and path.name == "package.json"
        listed_json = path.name == "package.json"
        if path.name == "binding.gyp" and "node_modules" not in path.parts:
            result["binding_gyp"] = True
        with opened() as member:
            prefix = member.read(64)
            kind = native_magic(prefix)
            if (nested and not inside and not kind and prefix.startswith(b"PK\x03\x04")
                    and path.suffix.lower() == ".zip" and size <= 64 * 1024**2):
                with zipfile.ZipFile(io.BytesIO(prefix + member.read())) as archive:
                    inspect_zip(archive, str(path) + ".contents/", inside=True)
                return
            if kind == "PE":
                offset = int.from_bytes(prefix[60:64], "little")
                if not 64 <= offset <= min(size - 4, 1024 * 1024):
                    kind = None
                else:
                    dos_stub = member.read(offset - 60)
                    if dos_stub[-4:] == b"PE\0\0":
                        prefix += dos_stub
                    else:
                        kind = None
            if kind:
                result["native"].append({"path": str(path), "format": kind, "linux_x64": linux_x64(prefix)})
            if listed_json and size <= 4 * 1024**2:
                body = prefix + member.read()
                if primary_json and (len(path.parts) == 1 or not result["package_json"]):
                    try:
                        metadata = json.loads(body)
                    except (ValueError, UnicodeError):
                        metadata = None
                    if isinstance(metadata, dict):
                        result["package_json"] = metadata
                if destination is not None:
                    write(path, size, body, None)
            elif kind and destination is not None:
                write(path, size, prefix, member)

    def write(path, size, prefix, member):
        nonlocal extracted_size
        extracted_size += size
        if extracted_size > MAX_EXTRACTED:
            raise ValueError("native files and package metadata exceed extraction limit")
        if path in extracted:
            raise ValueError(f"duplicate native or package.json member {path}")
        extracted.add(path)
        target = destination.joinpath(*path.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("xb") as output:
            output.write(prefix)
            if member is not None:
                shutil.copyfileobj(member, output, length=256 * 1024)

    def inspect_zip(archive, prefix="", inside=False):
        for member in archive.infolist():
            mode = member.external_attr >> 16
            if not member.is_dir() and not stat.S_ISLNK(mode) and member_path(member.filename):
                inspect(prefix + member.filename, member.file_size, lambda: archive.open(member), inside)

    with source.open("rb") as input_file:
        prefix = input_file.read(64)
    if raw_name and raw_name.endswith(".br"):
        payload = unpack_brotli(source)
        inspect(raw_name.removesuffix(".br") + ".node", len(payload), lambda: io.BytesIO(payload))
    elif native_magic(prefix):
        if not raw_name:
            raise ValueError("raw native binary does not have a manifest filename")
        inspect(raw_name, source.stat().st_size, lambda: source.open("rb"))
    elif zipfile.is_zipfile(source):
        with zipfile.ZipFile(source) as archive:
            inspect_zip(archive)
    else:
        with tarfile.open(source, "r|*", bufsize=256 * 1024) as archive:
            for member in archive:
                if member.isfile():
                    inspect(member.name, member.size, lambda: archive.extractfile(member))
    result["unpacked_size"] = unpacked
    return result


@contextlib.contextmanager
def scratch_artifact(root, name):
    label = package_name(name).replace("/", "_")[:100]
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f"{label}-", dir=root) as directory:
        yield Path(directory)


def append_line(path, line):
    with path.open("a", encoding="utf-8") as output:
        fcntl.flock(output, fcntl.LOCK_EX)
        output.write(line + "\n")
        output.flush()
        os.fsync(output.fileno())


def filename(artifact):
    name = artifact.get("artifact_filename") or unquote(urlsplit(artifact["download_url"]).path.rsplit("/", 1)[-1])
    if not name or "/" in name or "\\" in name or name in {".", ".."} or any(ord(c) < 32 for c in name):
        raise ValueError(f"invalid artifact filename {name!r}")
    return name


def artifact_id(artifact):
    return f"{artifact['artifact_package']}@{artifact['version']} {artifact['download_url']}"


def fetch_one(artifact, args):
    with scratch_artifact(args.tmp, artifact["artifact_package"]) as directory:
        source = directory / "download"
        unpacked = directory / "extracted"
        unpacked.mkdir()
        download(artifact, source)
        evidence = inventory(source, unpacked, filename(artifact), nested=artifact.get("nested_zip", False))
        if not evidence["native"]:
            raise ValueError("artifact has no native binaries")
        if args.verify_only:
            return len(evidence["native"])
        command = [
            sys.executable, "-I", str(args.scanner), "--ecosystem", "npm",
            "--package", artifact["artifact_package"], "--version", artifact["version"],
            "--artifact", filename(artifact), "--root", str(unpacked),
            "--out-elf", str(directory / "elf.jsonl"), "--out-libs", str(directory / "bundled_libs.jsonl"),
        ]
        subprocess.run(command, cwd=args.scanner.parent, check=True)
        elf = (directory / "elf.jsonl").read_bytes()
        libs = (directory / "bundled_libs.jsonl").read_bytes()
        if not elf:
            raise ValueError("scanner emitted no native records")
        return len(evidence["native"]), elf, libs


def record_scan(artifact, count_and_rows, args):
    _, elf, libs = count_and_rows
    for path, payload in ((args.out_elf, elf), (args.out_libs, libs)):
        if payload:
            with path.open("ab") as output:
                fcntl.flock(output, fcntl.LOCK_EX)
                output.write(payload)
                output.flush()
    append_line(args.done, artifact_id(artifact))


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=root / "data/manifests/npm.jsonl")
    parser.add_argument("--tmp", type=Path, default=root / "data/tmp/npm")
    parser.add_argument("--scanner", type=Path, default=root / "pipeline/scan.py")
    parser.add_argument("--out-elf", type=Path, default=root / "data/results/elf.jsonl")
    parser.add_argument("--out-libs", type=Path, default=root / "data/results/bundled_libs.jsonl")
    parser.add_argument("--done", type=Path, default=root / "data/results/done_npm.txt")
    parser.add_argument("--errors", type=Path, default=root / "data/results/fetch_errors_npm.jsonl")
    parser.add_argument("--jobs", type=int, choices=range(1, 9), default=8)
    parser.add_argument("--verify-only", action="store_true")
    parser.add_argument("--package", action="append", default=[])
    args = parser.parse_args()
    for field in ("manifest", "tmp", "scanner", "out_elf", "out_libs", "done", "errors"):
        setattr(args, field, getattr(args, field).resolve())
    with args.manifest.open(encoding="utf-8") as stream:
        artifacts = [json.loads(line) for line in stream if line.strip()]
    identifiers = {artifact_id(artifact) for artifact in artifacts}
    if len(identifiers) != len(artifacts):
        parser.error("manifest contains duplicate artifact identities")
    if args.package:
        artifacts = [artifact for artifact in artifacts
                     if {artifact["parent_package"], artifact["artifact_package"]}.intersection(args.package)]
    if not args.verify_only and not args.scanner.is_file():
        parser.error(f"missing scanner {args.scanner}")
    disk_check(root / "data", reserved=0)
    for path in (args.done, args.errors, args.out_elf, args.out_libs):
        path.parent.mkdir(parents=True, exist_ok=True)
    if not args.verify_only:
        args.errors.touch(exist_ok=True)
    lock_path = args.tmp.parent / "npm-fetch.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    with lock_path.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        done = set(args.done.read_text().splitlines()) if args.done.exists() and not args.verify_only else set()
        pending = [artifact for artifact in artifacts if artifact_id(artifact) not in done]
        failed = 0
        completed = len(artifacts) - len(pending)
        print(f"npm fetch: {len(artifacts)} artifacts, {completed} already done", flush=True)
        reserves = [artifact_reserve(artifact) for artifact in pending]
        with concurrent.futures.ThreadPoolExecutor(args.jobs) as executor:
            start = 0
            while start < len(pending):
                batch = min(args.jobs, len(pending) - start)
                while batch > 1:
                    try:
                        disk_check(root / "data", reserved=sum(reserves[start:start + batch]))
                        break
                    except DiskLimit:
                        batch -= 1
                if batch == 1:
                    disk_check(root / "data", reserved=reserves[start])
                futures = {executor.submit(fetch_one, artifact, args): artifact
                           for artifact in pending[start:start + batch]}
                for job in concurrent.futures.as_completed(futures):
                    artifact = futures[job]
                    key = artifact_id(artifact)
                    try:
                        outcome = job.result()
                        if args.verify_only:
                            count = outcome
                        else:
                            record_scan(artifact, outcome, args)
                            count = outcome[0]
                    except Exception as error:
                        failed += 1
                        record = {"id": key, "package": artifact["artifact_package"],
                                  "error": f"{type(error).__name__}: {error}"}
                        if not args.verify_only:
                            append_line(args.errors, json.dumps(record, ensure_ascii=True))
                        print(json.dumps(record, ensure_ascii=True), flush=True)
                        continue
                    completed += 1
                    print(f"{completed}/{len(artifacts)} {key} ({count} native files)", flush=True)
                start += batch
        print(f"npm fetch: {completed}/{len(artifacts)} complete, {failed} errors", flush=True)
        return int(bool(failed))


if __name__ == "__main__":
    raise SystemExit(main())
