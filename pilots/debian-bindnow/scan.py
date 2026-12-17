import hashlib
import json
import posixpath
import re
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

ELF_TYPE = re.compile(r"^\s*Type:\s+(\S+)", re.M)
PROGRAM_HEADER = re.compile(r"^\s+(\S+)", re.M)
FLAGS = re.compile(r"\((FLAGS|FLAGS_1)\)\s+(.*)$", re.M)


def scan(member, stream):
    first = stream.read(4)
    if first != b"\x7fELF":
        return None
    digest = hashlib.sha256(first)
    with tempfile.NamedTemporaryFile() as temp:
        temp.write(first)
        while chunk := stream.read(1 << 20):
            digest.update(chunk)
            temp.write(chunk)
        temp.flush()
        readelf = subprocess.run(
            ["readelf", "-W", "-h", "-l", "-d", "-r", temp.name], text=True, capture_output=True
        )
    raw = readelf.stdout
    elf_type = ELF_TYPE.search(raw)
    program_headers = set(PROGRAM_HEADER.findall(raw.partition("Program Headers:")[2].split("Section to Segment")[0]))
    return {
        "path": "/" + member.name.removeprefix("./").lstrip("/"),
        "sha256": digest.hexdigest(),
        "bytes": member.size,
        "type": elf_type[1] if elf_type else None,
        "dynamic": "Dynamic section at offset" in raw,
        "gnu_relro": "GNU_RELRO" in program_headers,
        "now": "(BIND_NOW)" in raw or any(
            ("BIND_NOW" if tag == "FLAGS" else "NOW") in flags.split() for tag, flags in FLAGS.findall(raw)
        ),
        "jump_slot": raw.count("R_X86_64_JUMP_SLOT"),
        "readelf_error": readelf.stderr.replace(temp.name, member.name).strip() or None,
        "readelf_rc": readelf.returncode,
        "readelf_flags": [
            line.strip() for line in raw.splitlines()
            if "GNU_RELRO" in line or re.search(r"\((?:BIND_NOW|FLAGS(?:_1)?|NEEDED|SONAME)\)", line)
        ],
    }


def inventory(deb):
    identity = {}
    for field in ("Package", "Version", "Architecture"):
        identity[field.lower()] = subprocess.check_output(["dpkg-deb", "-f", deb, field], text=True).strip()
    with deb.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    entries = {}
    hardlinks = {}
    with subprocess.Popen(["dpkg-deb", "--fsys-tarfile", deb], stdout=subprocess.PIPE) as process:
        with tarfile.open(fileobj=process.stdout, mode="r|") as archive:
            for member in archive:
                if member.isfile() and (entry := scan(member, archive.extractfile(member))):
                    entries[posixpath.normpath(member.name)] = entry
                elif member.islnk():
                    hardlinks[posixpath.normpath(member.name)] = posixpath.normpath(member.linkname)
        while process.stdout.read(1 << 20):
            pass
        if process.wait():
            raise subprocess.CalledProcessError(process.returncode, process.args)
    for path, link in hardlinks.items():
        seen = {path}
        while link in hardlinks and link not in seen:
            seen.add(link)
            link = hardlinks[link]
        if link in entries:
            entries[path] = {**entries[link], "path": "/" + path.lstrip("/"), "hardlink": "/" + link.lstrip("/")}
    return {
        **identity,
        "deb": deb.name,
        "sha256": digest,
        "kind": "installer" if deb.suffix == ".udeb" else
                "debug" if identity["package"].endswith(("-dbgsym", "-dbg")) else "binary",
        "elf": sorted(entries.values(), key=lambda entry: entry["path"]),
    }


def main():
    output = Path(sys.argv[1])
    archives = sorted(Path(arg) for arg in sys.argv[2:] if Path(arg).is_file())
    if not archives:
        raise SystemExit("No .deb or .udeb artifacts to scan")
    output.write_text(json.dumps([inventory(deb) for deb in archives], indent=2) + "\n")


if __name__ == "__main__":
    main()
