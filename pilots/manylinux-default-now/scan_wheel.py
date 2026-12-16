import argparse
import hashlib
import importlib.util
import io
import json
import os
import sys
import zipfile
from pathlib import Path, PurePosixPath

from elftools.elf.elffile import ELFFile

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_file_location("census_scan", ROOT.parent / "public-repo/pipeline/scan.py")
SCANNER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def elf_members(path):
    with zipfile.ZipFile(path) as wheel:
        for member in wheel.infolist():
            with wheel.open(member) as stream:
                magic = stream.read(4)
                if magic == b"\x7fELF":
                    yield member.filename, magic + stream.read()


def scan(path, original=None, vendor_paths=()):
    original_elfs = {name for name, _ in elf_members(original)} if original else set()
    vendor_paths = set(vendor_paths)
    rows = []
    for name, blob in elf_members(path):
        parts = PurePosixPath(name).parts
        library_layout = any(part.endswith(".libs") for part in parts[:-1])
        if original and name not in original_elfs and library_layout:
            provenance = "grafted"
        elif name in vendor_paths:
            provenance = "vendored"
        elif library_layout:
            provenance = "unresolved_library_origin"
        else:
            provenance = "wheel_member"
        row = {
            "path": name,
            "size": len(blob),
            "sha256": hashlib.sha256(blob).hexdigest(),
            "provenance": provenance,
            "parse_error": None,
        }
        try:
            libraries = SCANNER.read_elf(io.BytesIO(blob), row)
            row["identified_libraries"] = sorted(libraries, key=lambda hit: hit["lib"])
            elf = ELFFile(io.BytesIO(blob))
            build_ids = {
                note["n_desc"]
                for segment in elf.iter_segments(type="PT_NOTE")
                for note in segment.iter_notes()
                if note["n_type"] == "NT_GNU_BUILD_ID" and note["n_name"] == "GNU"
            }
            row["gnu_build_ids"] = sorted(build_ids)
        except Exception as error:
            row["parse_error"] = f"{type(error).__name__}: {error}"
        fields = (
            "path", "size", "sha256", "provenance", "elf_type", "machine", "is_shared_object", "relro",
            "bind_now", "soname", "needed", "compiler_comments", "identified_libraries", "gnu_build_ids",
            "parse_error",
        )
        rows.append({field: row.get(field) for field in fields})
    return {"filename": path.name, "bytes": os.path.getsize(path), "sha256": sha256(path), "elf": rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("wheel", type=Path)
    parser.add_argument("--unrepaired", type=Path)
    parser.add_argument("--vendored-path", action="append", default=[])
    args = parser.parse_args()
    print(json.dumps(scan(args.wheel, args.unrepaired, args.vendored_path), indent=2))


if __name__ == "__main__":
    main()
