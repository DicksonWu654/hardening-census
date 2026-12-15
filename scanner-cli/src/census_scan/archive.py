from contextlib import contextmanager
import gzip
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path, PurePosixPath
import stat
import tarfile
import zipfile
import zlib

from .binary import binary_format, mach_slices, read_elf, read_mach, read_pe
from .observations import FEATURES, elf_observations, mach_observations, pe_observations, producer_role


ARCHIVE_LIMIT = 512 * 1024**2
TAR_STREAM_LIMIT = 2 * 1024**3
MEMBER_LIMIT = 256 * 1024**2
METADATA_LIMIT = 1024**2
ENTRY_LIMIT = 100_000
NATIVE_LIMIT = 4096
READ_ERRORS = (EOFError, OSError, RuntimeError, ValueError, NotImplementedError, zipfile.BadZipFile, zlib.error)
READERS = {
    "elf": (read_elf, elf_observations),
    "pe": (read_pe, pe_observations),
    "mach_o": (read_mach, mach_observations),
}


class ArchiveError(ValueError):
    pass


class BoundedTarInfo(tarfile.TarInfo):
    @classmethod
    def fromtarfile(cls, archive):
        try:
            return super().fromtarfile(archive)
        except tarfile.EOFHeaderError:
            if archive.fileobj.read(tarfile.BLOCKSIZE) != bytes(tarfile.BLOCKSIZE):
                raise ArchiveError("tar archive is missing its second end block") from None
            raise
        except tarfile.HeaderError as error:
            raise ArchiveError(f"invalid tar header: {error}") from error

    @classmethod
    def frombuf(cls, buf, encoding, errors):
        info = super().frombuf(buf, encoding, errors)
        if info.size < 0:
            raise ArchiveError("negative tar size")
        if info.type == tarfile.GNUTYPE_SPARSE:
            raise ArchiveError("GNU sparse tar entries are unsupported")
        if info.size > METADATA_LIMIT and info.type in {
            tarfile.GNUTYPE_LONGNAME, tarfile.GNUTYPE_LONGLINK, tarfile.XHDTYPE, tarfile.XGLTYPE, tarfile.SOLARIS_XHDTYPE,
        }:
            raise ArchiveError("tar metadata entry exceeds 1 MiB")
        return info

    def _proc_gnusparse_10(self, *args, **kwargs):
        raise ArchiveError("GNU sparse tar entries are unsupported")


class BoundedTarStream:
    def __init__(self, stream):
        self.stream = stream
        self.total = 0

    def read(self, size):
        self.total += size
        if self.total > TAR_STREAM_LIMIT:
            raise ArchiveError("tar stream exceeds 2 GiB")
        return self.stream.read(size)


@contextmanager
def archive_members(stream, kind):
    if kind == "wheel":
        with zipfile.ZipFile(stream) as archive:
            def entries():
                for info in archive.infolist():
                    mode = stat.S_IFMT(info.external_attr >> 16)
                    directory = info.is_dir() or mode == stat.S_IFDIR
                    regular = not directory and mode in {0, stat.S_IFREG}
                    yield info.orig_filename, info.file_size, directory, archive.open if regular else None, info
            yield entries()
    else:
        raw = gzip.GzipFile(fileobj=stream) if stream.peek(2)[:2] == b"\x1f\x8b" else stream
        bounded = BoundedTarStream(raw)
        try:
            with tarfile.open(fileobj=bounded, mode="r|", tarinfo=BoundedTarInfo) as archive:
                def entries():
                    for info in archive:
                        directory = info.isdir()
                        regular = info.isreg() and not info.issparse()
                        yield info.name, info.size, directory, archive.extractfile if regular else None, info
                yield entries()
                while trailer := archive.fileobj.read(64 * 1024):
                    if trailer.strip(b"\0"):
                        raise ArchiveError("unexpected data after the tar end blocks")
        finally:
            if raw is not stream:
                raw.close()


def member_path(name):
    path = PurePosixPath(name)
    if (len(name) > 4096 or path.is_absolute() or "\\" in name or ".." in path.parts
            or ":" in name or any(ord(char) < 32 or ord(char) == 127 for char in name)):
        raise ArchiveError(f"invalid archive member path {name[:160]!r}")
    return path.as_posix()


def error_details(stage, error):
    return {"stage": stage, "message": f"{type(error).__name__}: {error}"[:500]}


def architecture(raw):
    if not raw.get("machine"):
        return "unknown"
    fields = [raw["machine"], str(raw["bits"]), raw["endianness"]]
    if "cpu_subtype" in raw:
        fields.append(str(raw["cpu_subtype"]))
    return "/".join(fields)


def make_slice(path, kind, raw, errors, index):
    _, classify = READERS[kind]
    observations = ({feature: {"state": "parse-error", "evidence": "See slice analysis errors"}
                     for feature in FEATURES[kind]} if errors else classify(raw))
    return {
        "architecture": architecture(raw), "slice_index": index,
        "target": {key: raw[key] for key in ("machine", "bits", "endianness", "cpu_subtype", "os_abi", "libc_hint")
                   if key in raw},
        "producer_role": producer_role(path, kind, raw),
        "raw": raw, "observations": observations, "analysis_errors": errors,
    }


def scan_binary(data, path, kind):
    stream = BytesIO(data)
    reader, _ = READERS[kind]
    slices = []
    if kind == "mach_o":
        try:
            ranges = mach_slices(stream, len(data))
        except ValueError as error:
            return [make_slice(path, kind, {}, [error_details("binary-parse", error)], 0)]
    else:
        ranges = [()]
    seen = set()
    for index, args in enumerate(ranges):
        stream.seek(0)
        raw = {"size": len(data)}
        errors = []
        try:
            reader(stream, raw, *args)
            key = architecture(raw)
            if key in seen:
                raise ValueError("duplicate decoded Mach-O architecture slice")
            seen.add(key)
        except Exception as error:
            errors.append(error_details("binary-parse", error))
            if architecture(raw) in seen:
                raw = {"size": len(data)}
        slices.append(make_slice(path, kind, raw, errors, index))
    return slices


def package_metadata(contents):
    data = json.loads(contents)
    if not isinstance(data, dict):
        raise ValueError("package.json must be an object")
    return {
        key: value for key in ("name", "version", "os", "cpu", "libc")
        if isinstance(value := data.get(key), str)
        or isinstance(value, list) and all(isinstance(item, str) for item in value)
    }


def inventory(entries, kind, target):
    counts = dict(regular_members=0, non_native_members=0, skipped_members=0, unclassified_members=0)
    members, errors = [], []
    seen = set()
    for index, (name, size, directory, opener, token) in enumerate(entries):
        if index >= ENTRY_LIMIT:
            raise ArchiveError("archive exceeds 100,000 entries")
        path = member_path(name)
        if directory:
            continue
        if path == "." or path in seen:
            raise ArchiveError(f"empty or duplicate archive member path {path!r}")
        seen.add(path)
        if opener is None:
            counts["skipped_members"] += 1
            continue
        counts["regular_members"] += 1
        if not 0 <= size <= MEMBER_LIMIT:
            counts["unclassified_members"] += 1
            errors.append({"path": path, "stage": "archive-read", "message": "Member size is outside 0–256 MiB"})
            continue
        magic_format = None
        try:
            with opener(token) as stream:
                prefix = stream.read(8)
                if prefix.startswith(b"MZ") or binary_format(BytesIO(prefix), size):
                    contents = prefix + stream.read()
                    if len(contents) != size:
                        raise EOFError("member size does not match archive header")
                    magic_format = binary_format(BytesIO(contents), size)
                elif kind == "npm-tarball" and path in {"package/package.json", "package.json"}:
                    if size > METADATA_LIMIT:
                        raise ValueError("package.json exceeds 1 MiB")
                    try:
                        target.update(package_metadata(prefix + stream.read()))
                    except (ValueError, RecursionError) as error:
                        errors.append(dict(error_details("archive-metadata", error), path=path))
        except ArchiveError:
            raise
        except READ_ERRORS as error:
            counts["unclassified_members"] += 1
            errors.append(dict(error_details("archive-read", error), path=path))
            continue
        if not magic_format:
            counts["non_native_members"] += 1
            continue
        if len(members) >= NATIVE_LIMIT:
            raise ArchiveError("archive exceeds 4,096 native members")
        members.append({
            "path": path, "sha256": hashlib.sha256(contents).hexdigest(), "size": size, "format": magic_format,
            "slices": scan_binary(contents, path, magic_format),
        })
        del contents
    counts["native_members"] = len(members)
    counts["architecture_slices"] = sum(len(member["slices"]) for member in members)
    counts["parsed_slices"] = sum(not item["analysis_errors"] for member in members for item in member["slices"])
    return sorted(members, key=lambda member: member["path"]), counts, errors


def scan_archive(path, origin_kind, origin, scanner):
    if path.suffix == ".whl":
        kind = "wheel"
        tags = path.name[:-4].rsplit("-", 3)
        target = (dict(zip(("python_tags", "abi_tags", "platform_tags"), (tag.split(".") for tag in tags[1:])))
                  if len(tags) == 4 else {})
    elif path.name.endswith((".tgz", ".tar.gz", ".tar")):
        kind = "npm-tarball"
        target = {}
    else:
        raise ArchiveError("expected a .whl, .tgz, .tar.gz or .tar archive")
    if origin_kind == "external-npm" and kind != "npm-tarball":
        raise ArchiveError("external-npm origin requires an npm tarball")
    if (origin_kind == "pypi" and kind != "wheel") or (origin_kind == "npm-registry" and kind != "npm-tarball"):
        raise ArchiveError("origin kind does not match the archive format")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NONBLOCK), "rb") as stream:
        initial = os.fstat(stream.fileno())
        if not stat.S_ISREG(initial.st_mode) or initial.st_size > ARCHIVE_LIMIT:
            raise ArchiveError("expected a regular archive of at most 512 MiB")
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
        stream.seek(0)
        with archive_members(stream, kind) as entries:
            members, coverage, errors = inventory(entries, kind, target)
        final = os.fstat(stream.fileno())
        if (initial.st_size, initial.st_mtime_ns, initial.st_ctime_ns) != (
            final.st_size, final.st_mtime_ns, final.st_ctime_ns,
        ):
            raise ArchiveError("archive changed during scanning")
    return {
        "schema_version": 1,
        "scanner": scanner,
        "archive": {
            "filename": path.name, "format": kind, "sha256": digest, "size": initial.st_size,
            "target": target, "origin": {"kind": origin_kind, "reference": origin},
        },
        "members": members, "coverage": coverage, "analysis_errors": errors,
    }
