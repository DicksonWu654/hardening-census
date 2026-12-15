import argparse
import hashlib
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.extend((str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parent)))
from collect import prepare
from summarize import headline, macho
from transport import Budget, PIPELINE, SCRATCH, paths, read_rows

ELF_NAMES = {
    "rubygems": ("nokogiri", "ffi", "pg", "google-protobuf", "grpc", "sqlite3",
                 "commonmarker", "prism", "sorbet-static", "re2"),
    "homebrew": ("openssl@3", "xz", "sqlite", "gh", "node", "zstd", "readline", "lz4", "pcre2", "glib"),
}
MAC_NAMES = ("openssl@3", "xz", "sqlite", "gh", "node")
SYMBOLS = {"__stack_chk_fail", "__stack_chk_guard", "__stack_chk_fail_local"}
FORTIFY_OTHER = {"__open_2", "__open64_2", "__openat_2", "__openat64_2", "__mq_open_2"}


def command(*args):
    result = subprocess.run(args, check=True, capture_output=True, text=True, errors="replace", timeout=120,
                            cwd=PIPELINE, env={**os.environ, "LC_ALL": "C"})
    return result.stdout


def select_file(rows, name, predicate):
    return min((row for row in rows if row["package"] == name and predicate(row)),
               key=lambda row: ("/bin/" not in "/" + row["path"], row["path"].count("/"), row["path"]))


def elf_check(file, row):
    raw = command("readelf", "-W", "-h", "-l", "-d", "-n", "--dyn-syms", "--syms", "-p", ".comment", "--", str(file))
    lines = raw.splitlines()
    symbols = {match[2].split("@")[0] for line in lines
               if (match := re.match(r"\s*\d+:\s+\S+\s+\d+\s+\S+\s+\S+\s+\S+\s+(\S+)\s+(\S+)", line))}
    dynamic = raw.partition("Symbol table '.dynsym'")[2].partition("Symbol table ")[0]
    imports = {match[1].split("@")[0] for line in dynamic.splitlines()
               if (match := re.match(r"\s*\d+:\s+\S+\s+\d+\s+(?:FUNC|NOTYPE|LOOS)\s+\S+\s+\S+\s+UND\s+(\S+)", line))}
    checked = {name for name in imports if name.endswith("_chk") or name in FORTIFY_OTHER}
    now = any(re.search(r"\(BIND_NOW\)|\(FLAGS.*\).*(?:\bBIND_NOW\b|\bNOW\b)", line) for line in lines)
    stack = next((line.split()[-2] for line in lines if line.lstrip().startswith("GNU_STACK")), None)
    relro = "none"
    if any(line.lstrip().startswith("GNU_RELRO") for line in lines):
        relro = "full" if now else "partial"
    notes = " ".join(line for line in lines if "x86 feature:" in line)
    observed = dict(canary=bool(symbols & SYMBOLS), bind_now=now, relro=relro,
                    nx=stack is not None and "E" not in stack,
                    cet_ibt="IBT" in notes, cet_shstk="SHSTK" in notes)
    mismatches = [field for field, value in observed.items() if row[field] != value]
    expected_chk = set(row["fortify_chk_imports"] + row["fortify_other_imports"])
    if checked != expected_chk:
        mismatches.append("checked imports")
    cmp = next((line.split("]", 1)[1].strip() for line in lines if re.match(r"^\s*\[\s*[0-9a-f]+\]", line)), "")
    return (
        "present" if observed["canary"] else "absent",
        ", ".join(sorted(checked)[:3]) + (f" (+{len(checked)-3})" if len(checked) > 3 else "") if checked else "none",
        relro,
        "yes" if now else "no",
        stack or "missing",
        "+".join(flag for flag in ("IBT", "SHSTK") if flag in notes) or "none",
        cmp.replace("|", "&#124;") or "none",
        ", ".join(mismatches) or "agree",
    )


def mac_check(file, row):
    raw = command("llvm-objdump", "--macho", "--arch=arm64", "--private-header", "--syms", str(file))
    lines = raw.splitlines()
    header = next(line for line in lines if re.match(r"\s*MH_MAGIC", line))
    imports = {line.split()[-1] for line in lines if "*UND*" in line and line.split()}
    checked = {name for name in imports if name.endswith("_chk")}
    observed = dict(canary="___stack_chk_fail" in imports, fortify=bool(checked),
                    pie="PIE" in header.split(), arm64e=bool(re.search(r"\bARM64E\b", header, re.I)))
    selected = next(macho([row], "homebrew"))
    compare = ["canary", "fortify", "arm64e"]
    if selected["pie"] is not None:
        compare.append("pie")
    differences = [key for key in compare if selected[key] != observed[key]]
    return (*("yes" if observed[key] else "no" for key in ("canary", "fortify", "pie", "arm64e")),
            ", ".join(differences) or "agree")


def check_one(row, manifest, budget, check):
    artifact = manifest[row["artifact"]]
    with tempfile.TemporaryDirectory(prefix=f"{row['ecosystem']}-spot-", dir=SCRATCH) as directory:
        _, _, root, _ = prepare(artifact, Path(directory), budget)
        file = root / row["path"]
        with file.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != row["sha256"]:
                raise ValueError(f"fresh binary digest differs for {row['artifact']} {row['path']}")
        return check(file, row)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ecosystem", choices=ELF_NAMES)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    results, manifest_file = paths(args.ecosystem)
    manifest = {row["artifact"]: dict(row, ecosystem=args.ecosystem) for row in read_rows(manifest_file)}
    rows = list(read_rows(results / "elf.jsonl"))
    budget = Budget()
    header = ["Package", "Fresh member", "Canary", "Checked imports (up to 3)", "RELRO", "BIND_NOW",
              "GNU_STACK", "CET", "First .comment", "Scanner"]
    output = ["Ten distinct packages were redownloaded. Package and member SHA-256 matched the original scan "
              "for each check. GNU readelf inspected program headers, dynamic tags, symbol tables, GNU property "
              "notes and .comment.", "", "| " + " | ".join(header) + " |", "| " + " | ".join("---" for _ in header) + " |"]
    for name in ELF_NAMES[args.ecosystem]:
        row = select_file(rows, name, lambda row: headline(row, args.ecosystem))
        values = check_one(row, manifest, budget, elf_check)
        output.append("| " + " | ".join((name, row["path"], *values)) + " |")
        print(name, *values, flush=True)
    if args.ecosystem == "homebrew":
        output += ["", "Five additional fresh arm64 executable slices were checked with LLVM objdump.",
                   "", "| Formula | Fresh member | Canary | FORTIFY | PIE | arm64e | Scanner |",
                   "| --- | --- | --- | --- | --- | --- | --- |"]
        for name in MAC_NAMES:
            row = select_file(rows, name, lambda row: any(s["file_type"] == 2 for s in macho([row], "homebrew")))
            values = check_one(row, manifest, budget, mac_check)
            output.append("| " + " | ".join((name, row["path"], *values)) + " |")
            print(name, *values, flush=True)
    args.output.write_text("\n".join(output) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
