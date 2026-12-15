import hashlib
import http.client
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
from urllib.parse import urlsplit
import zipfile

from elftools.elf.elffile import ELFFile
from elftools.elf.gnuversions import GNUVerNeedSection


PIPELINE = Path(__file__).resolve().parents[1]
ROOT = PIPELINE.parent
DATA = ROOT / "data"
TMP = DATA / "tmp"
sys.path.insert(0, str(PIPELINE))
from fetchlib import (
    CHUNK_SIZE, CONNECTIONS, HTTPStatus, MAX_DATA, MIN_FREE, SSL_CONTEXT,
    USER_AGENT, member_path, native_magic, request, retry_delay,
)
sys.path.pop(0)

ARCHIVE_LIMIT = 1_800_000_000
EXTRACT_LIMIT = 1_700_000_000
META_LIMIT = 36 * CHUNK_SIZE
TAIL_SIZE = 8192
CAPACITY = 28_000_000_000
SPACE_LOCK = threading.Lock()
NEXT_DATA_CHECK = 0.0
CLASS_MAGIC = b"\xca\xfe\xba\xbe"
FAT_CPUS = {6, 7, 12, 13, 14, 18, 0x1000007, 0x100000C, 0x1000012, 0x200000C}
LIBRARY_SUFFIX = re.compile(r"\.so(?:\.[^/]*)?$|\.(?:dylib|jnilib|bundle)$", re.I)
NATIVE_DIRECTORY = re.compile(r"(?:^|/)(?:native(?:assets|binaries)?|natives|nativeaot)(?:/|$)", re.I)
OTHER_OS = re.compile(r"(?:^|[/. _-])(?:android|bionic|freebsd|netbsd|openbsd|solaris|sunos|illumos)(?=$|[/. _-])")
GNU_LABEL = re.compile(r"(?:^|[/._-])(?:glibc|gnu|manylinux)(?=$|[/._-]|\d)")
DEBUG_SUFFIX = (".dbg", ".debug", ".dwarf", ".pdb")


def read_rows(path):
    if path.exists():
        with path.open(encoding="utf-8") as stream:
            yield from map(json.loads, stream)


def write_rows(path, rows):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     prefix=f".{path.name}.", delete=False) as stream:
        temporary = Path(stream.name)
        try:
            for row in rows:
                stream.write(json.dumps(row, ensure_ascii=True, sort_keys=True) + "\n")
            stream.flush()
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def check_space(baseline=False):
    global NEXT_DATA_CHECK
    if shutil.disk_usage(DATA.parent).free < MIN_FREE:
        raise SystemExit("Less than 50 GB free on the checkout filesystem")
    with SPACE_LOCK:
        now = time.monotonic()
        if baseline or now >= NEXT_DATA_CHECK:
            total = 0
            for directory, _, names in os.walk(DATA):
                for name in names:
                    try:
                        total += (Path(directory) / name).lstat().st_blocks * 512
                    except FileNotFoundError:
                        continue
            reserved = CAPACITY if baseline else 1_000_000_000
            if total + reserved >= MAX_DATA:
                raise SystemExit(f"Data is using {total} bytes with {reserved} bytes reserved below 40 GB")
            NEXT_DATA_CHECK = now + 5


def bounded_read(stream, limit):
    data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"response exceeded {limit} bytes")
    return data


def metadata(url):
    return request(url, urlsplit(url).netloc, lambda response: bounded_read(response, META_LIMIT))


def range_read(url, interval):
    parts = urlsplit(url)
    pool = vars(CONNECTIONS)
    for attempt in range(5):
        connection = pool.get(parts.netloc)
        if connection is None:
            connection = http.client.HTTPSConnection(parts.netloc, timeout=25, context=SSL_CONTEXT)
            pool[parts.netloc] = connection
        try:
            connection.request("GET", parts.path, headers={
                "User-Agent": USER_AGENT, "Accept-Encoding": "identity", "Range": f"bytes={interval}",
            })
            with connection.getresponse() as response:
                if response.status != 206:
                    raise HTTPStatus(response.status, url, response.getheader("Retry-After"))
                match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", response.getheader("Content-Range") or "")
                if not match:
                    raise ValueError("invalid Content-Range")
                start, end, length = map(int, match.groups())
                expected_start, _, expected_end = interval.partition("-")
                expected = ((int(expected_start), min(int(expected_end), length - 1)) if expected_start
                            else (max(0, length - int(expected_end)), length - 1))
                if (start, end) != expected:
                    raise ValueError("unexpected Content-Range")
                body = bounded_read(response, end - start + 1)
                if len(body) != end - start + 1:
                    raise http.client.IncompleteRead(body, end - start + 1 - len(body))
                return start, length, body
        except (HTTPStatus, OSError, http.client.HTTPException, ValueError) as error:
            connection.close()
            pool.pop(parts.netloc, None)
            if isinstance(error, ValueError) or attempt == 4:
                raise
            if isinstance(error, HTTPStatus) and error.status != 429 and not 500 <= error.status <= 599:
                raise
            time.sleep(retry_delay(attempt, getattr(error, "retry_after", None)))


class RemoteZip(io.RawIOBase):
    def __init__(self, url):
        super().__init__()
        self.url = url
        self.offset = 0
        start, self.length, block = range_read(url, f"-{TAIL_SIZE}")
        self.blocks = [(start, block)]
        self.bytes_read = len(block)

    def tell(self):
        return self.offset

    def seek(self, offset, whence=os.SEEK_SET):
        bases = {os.SEEK_SET: 0, os.SEEK_CUR: self.offset, os.SEEK_END: self.length}
        self.offset = max(0, bases[whence] + offset)
        return self.offset

    def seekable(self):
        return True

    def read(self, size=-1):
        start = self.offset
        end = self.length if size < 0 else min(self.length, start + size)
        if end <= start:
            return b""
        for block_start, block in self.blocks:
            if block_start <= start and end <= block_start + len(block):
                self.offset = end
                return block[start - block_start:end - block_start]
        if end - start > META_LIMIT:
            raise ValueError("ZIP directory exceeds the metadata limit")
        _, size, body = range_read(self.url, f"{start}-{end - 1}")
        if size != self.length:
            raise ValueError("archive size changed during range reads")
        self.blocks.append((start, body))
        self.bytes_read += len(body)
        self.offset = end
        return body


def regular_member(info):
    return not info.is_dir() and stat.S_IFMT(info.external_attr >> 16) in (0, stat.S_IFREG)


def native_candidate(name, package):
    path = name.lower()
    if NATIVE_DIRECTORY.search(path) or LIBRARY_SUFFIX.search(path):
        return True
    if path.endswith((".dll", ".exe")):
        return (bool(re.search(r"(?:^|[./_-])(?:native\w*|redist|sni)(?:[./_-]|$)", package.lower()))
                or bool(re.search(r"(?:^|/)(?:x86|x64|amd64|arm64|win-x64|win-x86)(?:/|$)", path))
                and not path.startswith(("lib/", "ref/", "runtimes/")))
    return False


def nuget_probe(url, package):
    with RemoteZip(url) as remote, zipfile.ZipFile(remote) as archive:
        candidates = [info.filename for info in archive.infolist()
                      if regular_member(info) and native_candidate(info.filename, package)]
        return dict(candidate_members=len(candidates), size=remote.length,
                    range_bytes=remote.bytes_read, archive_members=len(archive.infolist()))


def stream_archive(url, target, expected_size=None, expected_sha256=None):
    def consume(response):
        check_space()
        length = response.getheader("Content-Length")
        if length is not None:
            length = int(length)
            if length > ARCHIVE_LIMIT or (expected_size is not None and length != expected_size):
                raise ValueError(f"unexpected archive length {length}")
        sha256 = hashlib.sha256()
        count = 0
        with target.open("wb") as stream:
            while chunk := response.read(CHUNK_SIZE):
                count += len(chunk)
                if count > ARCHIVE_LIMIT or (expected_size is not None and count > expected_size):
                    raise ValueError(f"archive length exceeded the allowed size at {count} bytes")
                if count % (64 * CHUNK_SIZE) < CHUNK_SIZE:
                    check_space()
                stream.write(chunk)
                sha256.update(chunk)
        if (length is not None and count != length) or (expected_size is not None and count != expected_size):
            raise http.client.IncompleteRead(b"")
        digest = sha256.hexdigest()
        if expected_sha256 is not None and digest != expected_sha256:
            raise ValueError("archive SHA-256 differs from the previous download")
        return count, digest, response.getheader("x-ms-meta-SHA512")

    return request(url, urlsplit(url).netloc, consume)


def binary_kind(stream, size):
    header = stream.read(8)
    kind = native_magic(header)
    if kind == "Mach-O" and header[:4] == CLASS_MAGIC:
        count = int.from_bytes(header[4:], "big")
        cpu_header = stream.read(20)
        if not 0 < count <= 64 or len(cpu_header) != 20:
            return None
        cpu, _, offset, length, _ = struct.unpack(">IIIII", cpu_header)
        return kind if cpu in FAT_CPUS and 8 + count * 20 <= offset <= size - length else None
    if kind != "PE":
        return kind
    if size < 64:
        return None
    stream.seek(60)
    offset = int.from_bytes(stream.read(4), "little")
    if not 64 <= offset <= min(size - 24, CHUNK_SIZE):
        return None
    stream.seek(offset)
    header = stream.read(24)
    if header[:4] != b"PE\0\0" or len(header) != 24:
        return None
    optional_size = struct.unpack_from("<H", header, 20)[0]
    optional = stream.read(optional_size)
    start = {b"\x0b\x01": 96, b"\x0b\x02": 112}.get(optional[:2])
    if start and len(optional) >= start + 15 * 8:
        directory_count = struct.unpack_from("<I", optional, start - 4)[0]
        clr_rva, clr_size = struct.unpack_from("<II", optional, start + 14 * 8)
        if directory_count >= 15 and clr_rva and clr_size:
            return None
    return kind


def extract_native(archive, root, only=None):
    formats = {}
    used = 0
    for info in archive.infolist():
        if not regular_member(info) or info.file_size < 4:
            continue
        if only is not None and info.filename != only:
            continue
        with archive.open(info) as stream:
            kind = binary_kind(stream, info.file_size)
            if kind is None:
                continue
            path = member_path(info.filename)
            target = root.joinpath(*path.parts)
            if target.exists():
                raise ValueError(f"duplicate binary ZIP member {info.filename!r}")
            used += info.file_size
            if used > EXTRACT_LIMIT:
                raise ValueError(f"binary extraction exceeds {EXTRACT_LIMIT} bytes")
            check_space()
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as contents, target.open("xb") as output:
                while chunk := contents.read(CHUNK_SIZE):
                    if output.tell() + len(chunk) > info.file_size:
                        raise ValueError(f"expanded ZIP member exceeds declared size {info.filename!r}")
                    output.write(chunk)
                    if output.tell() % (64 * CHUNK_SIZE) < CHUNK_SIZE:
                        check_space()
            if target.stat().st_size != info.file_size:
                raise ValueError(f"expanded ZIP member differs from declared size {info.filename!r}")
            formats[path.as_posix()] = kind
    return formats


def scan_artifact(candidate, artifact, extract_root, scratch):
    elf = scratch / "elf.jsonl"
    libs = scratch / "bundled_libs.jsonl"
    subprocess.run(
        [sys.executable, "-I", str(PIPELINE / "scan.py"), "--ecosystem", "npm",
         "--package", candidate["name"], "--version", candidate["version"], "--artifact", artifact,
         "--root", str(extract_root), "--out-elf", str(elf), "--out-libs", str(libs)],
        check=True, cwd=PIPELINE, timeout=1200,
    )
    result = {}
    for key, source in (("elf", elf), ("bundled_libs", libs)):
        result[key] = [dict(row, ecosystem=candidate["ecosystem"]) for row in read_rows(source)]
    for row in result["elf"]:
        try:
            row["platform"], row["platform_evidence"] = platform(row, extract_root / row["path"])
        except (OSError, ValueError, TypeError, AttributeError, KeyError) as error:
            row["platform"] = "ELF libc unresolved"
            row["platform_evidence"] = f"{type(error).__name__}: {error}"[:500]
    return result


def platform(row, path):
    kind, machine = row["format"], row.get("machine")
    if row["path"].lower().endswith(DEBUG_SUFFIX):
        return f"{kind} debug companion", "member suffix"
    if kind != "elf":
        return kind, machine
    if row["parse_error"]:
        return "ELF parse error", machine
    if row["elf_type"] not in {"DYN", "EXEC"}:
        return f"ELF {row['elf_type']}", machine
    arch = {"EM_X86_64": "x86-64", "EM_AARCH64": "aarch64", "EM_386": "x86"}.get(machine, machine)
    target = f"{row['artifact']}/{row['path']}".lower()
    with path.open("rb") as stream:
        elf = ELFFile(stream)
        if machine == "EM_X86_64" and elf.elfclass != 64:
            return "x86-64 ELF32", "ELF class"
        osabi = elf["e_ident"]["EI_OSABI"]
        if osabi not in {"ELFOSABI_SYSV", "ELFOSABI_GNU", "ELFOSABI_LINUX"}:
            return f"{arch} other OS/libc", osabi
        interp = next((segment.get_interp_name() for segment in elf.iter_segments()
                       if segment["p_type"] == "PT_INTERP"), "")
        dependencies = [*row["needed"], Path(interp).name, row.get("soname") or ""]
        if OTHER_OS.search(target) or any(name in {"libc.so.7", "ld-elf.so.1", "linker64", "linker"}
                                         for name in dependencies):
            return f"{arch} other OS/libc", "target, interpreter or dependency"
        if match := next((name for name in dependencies if name.startswith(("libc.musl", "ld-musl"))), None):
            return f"{arch} Linux musl", match
        if match := next((name for name in dependencies if name == "libc.so.6" or name.startswith("ld-linux")), None):
            return f"{arch} Linux glibc", match
        versions = elf.get_section_by_name(".gnu.version_r")
        if isinstance(versions, GNUVerNeedSection) and any(
            aux.name.startswith("GLIBC_") for _, records in versions.iter_versions() for aux in records
        ):
            return f"{arch} Linux glibc", "GLIBC_* version need"
    if "musl" in target or "alpine" in target:
        return f"{arch} Linux musl", "artifact/member target"
    if GNU_LABEL.search(target):
        return f"{arch} Linux glibc", "artifact/member target"
    return f"{arch} libc unresolved", "no explicit libc evidence"
