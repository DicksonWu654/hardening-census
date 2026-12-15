import argparse
import hashlib
import importlib.util
import io
import json
import lzma
from pathlib import Path
import re
import struct
import subprocess
import tarfile
import tempfile
import zipfile

from elftools.elf.elffile import ELFFile
from elftools.elf.sections import SymbolTableSection


def read_lines(path):
    with path.open() as stream:
        return [json.loads(line) for line in stream]


def checksum(path, utility="sha256sum"):
    return subprocess.check_output([utility, path], text=True).split()[0]


def rpm_member(path, expression):
    data = path.read_bytes()
    offset = 96
    for header in range(2):
        if data[offset:offset + 4] != b"\x8e\xad\xe8\x01":
            raise ValueError(f"Invalid RPM header in {path.name}")
        entries, size = struct.unpack_from(">II", data, offset + 8)
        offset += 16 + entries * 16 + size
        if header == 0:
            offset = (offset + 7) & ~7
    payload = lzma.decompress(data[offset:], memlimit=128 * 1024 * 1024)
    offset = 0
    while payload[offset:offset + 6] in {b"070701", b"070702"}:
        size = int(payload[offset + 54:offset + 62], 16)
        length = int(payload[offset + 94:offset + 102], 16)
        start = offset + 110
        name = payload[start:start + length - 1].decode()
        offset = (start + length + 3) & ~3
        mode = int(payload[start - 96:start - 88], 16)
        if expression.fullmatch(name) and mode & 0o170000 == 0o100000:
            yield name, payload[offset:offset + size]
        offset = (offset + size + 3) & ~3


def members(path, expression):
    if path.suffix == ".rpm":
        yield from rpm_member(path, expression)
    elif path.suffix == ".so":
        if expression.fullmatch(path.name):
            yield path.name, path.read_bytes()
    elif path.suffix in {".whl", ".jar", ".nupkg", ".zip"}:
        with zipfile.ZipFile(path) as outer:
            for entry in outer.infolist():
                if not expression.fullmatch(entry.filename):
                    continue
                if entry.file_size > 140_000_000:
                    raise ValueError(f"Oversize member {entry.filename}")
                content = outer.read(entry)
                if path.suffix != ".zip":
                    yield entry.filename, content
                    continue
                with zipfile.ZipFile(io.BytesIO(content)) as jar:
                    for nested in jar.infolist():
                        if nested.filename.endswith(".so") and nested.file_size < 5_000_000:
                            yield f"{entry.filename}!{nested.filename}", jar.read(nested)
    else:
        with tarfile.open(path, mode="r|*") as archive:
            for entry in archive:
                if entry.isfile() and expression.fullmatch(entry.name):
                    if entry.size > 140_000_000:
                        raise ValueError(f"Oversize member {entry.name}")
                    yield entry.name, archive.extractfile(entry).read()


def inspect(member, content, workspace, scanner):
    with tempfile.NamedTemporaryFile(dir=workspace) as binary:
        binary.write(content)
        binary.flush()
        path = Path(binary.name)
        sha256 = checksum(path)
        row = dict(path=member, sha256=sha256, size=len(content))
        readelf = subprocess.run(["readelf", "-W", "-n", "-d", path], capture_output=True, text=True, check=True)
        notes_dynamic = readelf.stdout
        row["readelf_warnings"] = readelf.stderr.splitlines()
        program = subprocess.check_output(["readelf", "-W", "-l", path], text=True)
        stream = io.BytesIO(content)
        scanner.read_elf(stream, row)
        elf = ELFFile(stream)
        executable = []
        digest = hashlib.sha256(b"elf-shf-execinstr-v1\0")
        signals = set()
        for section in elf.iter_sections():
            if section["sh_type"] == "SHT_PROGBITS" and section["sh_flags"] & 4:
                name = section.name.encode()
                data = section.data()
                digest.update(struct.pack(">I", len(name)) + name + struct.pack(">Q", len(data)))
                digest.update(data)
                executable.append(dict(name=section.name, size=len(data), sha256=hashlib.sha256(data).hexdigest()))
            if isinstance(section, SymbolTableSection):
                signals.update(
                    symbol.name for symbol in section.iter_symbols()
                    if symbol["st_shndx"] != "SHN_UNDEF"
                    and re.match(r"(avifCodec|aom_codec_|dav1d_|SharpYuv|hb_version|BZ2_|raqm_|WebP(Get|Decode|Encode)|jpeg_(std_error|read_header)|png_(access_version_number|read_info)|TIFF(GetVersion|Open)|stbi_(load|info)|Java_org_lwjgl_stb|sqlite3_(sourceid|libversion)|vips_(version|init)|dgemm_|cfftf_|gfortran_)", symbol.name)
                )
        row["exec_sections"] = executable
        row["exec_sections_v1_sha256"] = digest.hexdigest() if executable else None
        build_id = re.search(r"Build ID: ([a-f0-9]+)", notes_dynamic)
        row["build_id"] = build_id[1] if build_id else None
        row["readelf_W_n_d"] = notes_dynamic.strip()
        row["readelf_program_stack_relro"] = [
            line.strip() for line in program.splitlines() if "GNU_RELRO" in line or "GNU_STACK" in line
        ]
        row["defined_component_symbols"] = sorted(signals)
        if "sqlite3_sourceid" in signals:
            row["sqlite_source_strings"] = sorted(set(
                result.decode() for result in re.findall(rb"20\d\d-\d\d-\d\d \d\d:\d\d:\d\d [a-f0-9]{64}", content)
            ))
    if row["relro"] == "full":
        assert "GNU_RELRO" in program and row["bind_now"]
    return row


def load_inputs(root):
    package_rows = read_lines(root / "data/results/packages.jsonl")
    packages = {
        item["filename"]: dict(parent=row["name"], sha256=item["sha256"], url=item["url"])
        for row in package_rows for item in row["artifacts"]
        if row["name"] in {"pillow", "numpy", "scipy", "sharp"}
    }
    for row in read_lines(root / "data/manifests/pypi.jsonl"):
        packages.setdefault(row["wheel_filename"], dict(
            parent=row["name"], sha256=row["sha256"], url=row["url"]
        ))
    for row in read_lines(root / "data/manifests/npm.jsonl"):
        if row["artifact_package"].startswith("@img/sharp"):
            packages.setdefault(row["artifact_filename"], dict(
                parent=row["parent_package"], sha256=row["sha256"], url=row["download_url"]
            ))
    elves = read_lines(root / "data/results/elf.jsonl")
    bundles = read_lines(root / "data/results/bundled_libs.jsonl")
    for ecosystem in ("maven", "nuget"):
        packages.update({
            row["artifact"]: dict(parent=row["name"], sha256=row["sha256"], url=row["url"])
            for row in read_lines(root / f"data/manifests/eco/{ecosystem}.jsonl")
        })
        elves.extend(read_lines(root / f"data/results/eco/{ecosystem}/elf.jsonl"))
        bundles.extend(read_lines(root / f"data/results/eco/{ecosystem}/bundled_libs.jsonl"))
    return packages, elves, bundles


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("downloads", type=Path)
    parser.add_argument("inputs", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    spec = importlib.util.spec_from_file_location("census_scan", args.root / "pipeline/scan.py")
    scanner = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(scanner)
    packages, elves, bundles = load_inputs(args.root)
    with args.output.open("w") as output:
        for item in read_lines(args.inputs):
            path = args.downloads / item["file"]
            if path.name != item["file"]:
                raise ValueError(f"Expected an archive basename, got {item['file']}")
            sha256 = checksum(path)
            if sha256 != item["sha256"]:
                raise ValueError(f"Archive SHA-256 mismatch for {path.name}")
            if item.get("sha512") and checksum(path, "sha512sum") != item["sha512"]:
                raise ValueError(f"npm provenance SHA-512 mismatch for {path.name}")
            if item["role"] in {"primary", "addon"}:
                assert packages[path.name]["sha256"] == sha256
            count = 0
            for member, content in members(path, re.compile(item["members"])):
                row = inspect(member, content, args.downloads, scanner)
                if item["role"] in {"primary", "addon", "consumer", "census-copy"}:
                    exact = [record for record in elves if record["artifact"] == path.name
                             and record["path"] == member]
                    assert len(exact) == 1 and exact[0]["sha256"] == row["sha256"], (path.name, member)
                    for field in ("relro", "canary", "fortify_status", "nx", "cet_ibt", "cet_shstk", "needed"):
                        assert exact[0][field] == row[field], (path.name, member, field)
                row["artifact"] = item.get("artifact", path.name)
                row["artifact_sha256"] = sha256
                row["artifact_role"] = item["role"]
                row["census_bundled_hits"] = [
                    {key: record[key] for key in ("lib", "lib_version", "confidence", "evidence")}
                    for record in bundles if (record["artifact"], record["path"], record["sha256"])
                    == (path.name, member, row["sha256"])
                ]
                row["census_exact_copies"] = [
                    dict(artifact=record["artifact"], path=record["path"], package=record["package"],
                         artifact_sha256=packages.get(record["artifact"], {}).get("sha256"))
                    for record in elves if record["sha256"] == row["sha256"]
                    and (record["artifact"], record["path"]) != (path.name, member)
                ]
                output.write(json.dumps(row, sort_keys=True) + "\n")
                count += 1
            if count != item["count"]:
                raise ValueError(f"{path.name}: expected {item['count']} members, got {count}")


if __name__ == "__main__":
    main()
