import argparse
import fcntl
import http.client
import json
import os
import struct
import subprocess
import sys
import tarfile
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.dont_write_bytecode = True
PIPELINE = Path(__file__).resolve().parents[1]
sys.path.extend((str(PIPELINE), str(Path(__file__).resolve().parent)))
from fetchlib import CHUNK_SIZE, member_path, native_magic
from transport import Budget, SCRATCH, download_artifact, paths, read_rows, write_rows

OUTPUTS = ("elf.jsonl", "bundled_libs.jsonl", "done.jsonl")


def macho_headers(stream, prefix, size):
    orders = {b"\xca\xfe\xba\xbe": ">", b"\xbe\xba\xfe\xca": "<",
              b"\xca\xfe\xba\xbf": ">", b"\xbf\xba\xfe\xca": "<"}
    offsets = [0]
    if prefix in orders:
        order = orders[prefix]
        count, = struct.unpack(order + "I", stream.read(4))
        if not 0 < count <= 64:
            return []
        layout = order + ("IIQQII" if prefix in (b"\xca\xfe\xba\xbf", b"\xbf\xba\xfe\xca") else "IIIII")
        offsets = [struct.unpack(layout, stream.read(struct.calcsize(layout)))[2] for _ in range(count)]
    types = []
    for offset in offsets:
        if offset > size - 16:
            return []
        stream.seek(offset)
        header = stream.read(16)
        if header[:4] not in (b"\xfe\xed\xfa\xce", b"\xce\xfa\xed\xfe",
                              b"\xfe\xed\xfa\xcf", b"\xcf\xfa\xed\xfe"):
            return []
        order = "<" if header[:4] in (b"\xce\xfa\xed\xfe", b"\xcf\xfa\xed\xfe") else ">"
        cpu, _, filetype = struct.unpack(order + "III", header[4:])
        types.append((cpu, filetype))
    return types


def extract_members(archive, root, budget):
    metadata = {}
    selected = 0
    traversed = 0
    for entry in archive:
        traversed += entry.size
        if traversed > 24 * 1024**3:
            raise ValueError("archive exceeds 24 GiB uncompressed member data")
        if not entry.isfile():
            continue
        with archive.extractfile(entry) as member:
            prefix = member.read(4)
            kind = native_magic(prefix)
            if kind is None:
                continue
            path = member_path(entry.name)
            destination = root / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            if destination.exists():
                raise ValueError(f"duplicate binary member {entry.name!r}")
            with budget.writer(destination) as write:
                write(prefix)
                remaining = entry.size - len(prefix)
                while remaining:
                    chunk = member.read(min(CHUNK_SIZE, remaining))
                    if not chunk:
                        raise EOFError("truncated binary member")
                    write(chunk)
                    remaining -= len(chunk)
            if kind == "Mach-O":
                try:
                    with destination.open("rb") as binary:
                        headers = macho_headers(binary, binary.read(4), entry.size)
                except (struct.error, OSError):
                    headers = []
                if not headers:
                    destination.unlink()
                    continue
                metadata[path.as_posix()] = headers
            selected += 1
    return selected, metadata


def extract(row, archive, root, budget):
    root.mkdir()
    if row["ecosystem"] == "homebrew":
        with tarfile.open(archive, "r|gz") as bottle:
            return extract_members(bottle, root, budget)
    with tarfile.open(archive, "r:") as gem:
        data = gem.getmember("data.tar.gz")
        if not data.isfile():
            raise ValueError("gem data.tar.gz is not a regular file")
        with gem.extractfile(data) as stream, tarfile.open(fileobj=stream, mode="r|gz") as payload:
            return extract_members(payload, root, budget)


def prepare(row, directory, budget):
    archive = directory / "archive"
    size = download_artifact(row, archive, budget)
    root = directory / "binaries"
    count, metadata = extract(row, archive, root, budget)
    archive.unlink()
    return size, count, root, metadata


def scan(row, directory, budget):
    size, candidates, root, metadata = prepare(row, directory, budget)
    binaries = directory / OUTPUTS[0]
    libraries = directory / OUTPUTS[1]
    completed = subprocess.run([
        sys.executable, "-I", str(PIPELINE / "scan.py"),
        "--ecosystem", "npm" if row["ecosystem"] == "homebrew" else "pypi",
        "--package", row["name"], "--version", row["version"], "--artifact", row["artifact"],
        "--root", str(root), "--out-elf", str(binaries), "--out-libs", str(libraries),
    ], cwd=PIPELINE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=1200)
    if completed.returncode != 0:
        raise ValueError(f"scanner exited {completed.returncode}: "
                         + completed.stderr.decode("utf-8", "replace")[-500:])
    output = [list(read_rows(path)) for path in (binaries, libraries)]
    for items in output:
        for item in items:
            item.update(ecosystem=row["ecosystem"], artifact_platform=row["platform"],
                        artifact_sha256=row["sha256"])
    for item in output[0]:
        if item["format"] == "mach_o":
            headers = metadata.get(item["path"], [])
            if len(headers) == len(item["slices"]):
                for (cpu, file_type), result in zip(headers, item["slices"]):
                    if {0x0100000c: "ARM64", 0x01000007: "X86_64"}.get(cpu) == result["machine"]:
                        result["file_type"] = file_type
    done = dict(artifact=row["artifact"], name=row["name"], platform=row["platform"], sha256=row["sha256"],
                size=size, binary_candidates=candidates, binaries=len(output[0]), libraries=len(output[1]),
                parse_errors=sum(item["parse_error"] is not None for item in output[0]))
    return (*output, [done])


def artifact_id(row):
    return row["artifact"], row["sha256"]


def rollback(results, offsets):
    for name, offset in offsets.items():
        with (results / name).open("r+b") as stream:
            stream.truncate(offset)
            os.fsync(stream.fileno())


def publish(results, files, rows, budget):
    if not rows:
        return
    contents = {
        name: "".join(json.dumps(row, ensure_ascii=True) + "\n" for group in rows for row in group[index])
        .encode("ascii")
        for index, name in enumerate(files)
    }
    with budget.lock:
        budget.check(sum(map(len, contents.values())))
        pending = results / "pending.jsonl"
        offsets = {name: (results / name).stat().st_size for name in files}
        write_rows(pending, [offsets])
        for name, data in contents.items():
            with (results / name).open("ab", buffering=0) as stream:
                fcntl.flock(stream, fcntl.LOCK_EX)
                stream.write(data)
                os.fsync(stream.fileno())
        budget.used += sum(map(len, contents.values()))
        pending.unlink()


def collect(args, results, manifest):
    pending_path = results / "pending.jsonl"
    if pending_path.exists():
        rollback(results, next(read_rows(pending_path)))
        pending_path.unlink()
    for name in OUTPUTS:
        (results / name).touch()
    existing = {artifact_id(row): row for row in read_rows(results / "done.jsonl")}
    rows = [dict(row, ecosystem=args.ecosystem) for row in read_rows(manifest)]
    queue = [row for row in rows if artifact_id(row) not in existing]
    if args.limit:
        queue = queue[:args.limit]
    if not rows:
        raise ValueError(f"empty manifest {manifest}")
    budget = Budget()
    budget.check()

    def worker(row):
        try:
            with tempfile.TemporaryDirectory(prefix=f"{args.ecosystem}-", dir=SCRATCH) as directory:
                return row, scan(row, Path(directory), budget), None
        except (OSError, EOFError, RuntimeError, ValueError, http.client.HTTPException, tarfile.TarError,
                KeyError, subprocess.SubprocessError) as error:
            return row, None, f"{type(error).__name__}: {error}"[:500]

    errors = {artifact_id(row): row for row in read_rows(results / "errors.jsonl")}
    batch = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = {pool.submit(worker, row) for row in queue}
        for index, job in enumerate(as_completed(jobs), 1):
            jobs.remove(job)
            row, output, error = job.result()
            if error:
                errors[artifact_id(row)] = dict(artifact=row["artifact"], sha256=row["sha256"], error=error)
                print(f"{row['artifact']}: {error}", flush=True)
            else:
                errors.pop(artifact_id(row), None)
                batch.append(output)
                existing[artifact_id(row)] = output[-1][0]
            if len(batch) >= 8:
                publish(results, OUTPUTS, batch, budget)
                batch.clear()
            if index % 25 == 0:
                print(f"{args.ecosystem} scanned {index}/{len(queue)}", flush=True)
    publish(results, OUTPUTS, batch, budget)
    write_rows(results / "errors.jsonl", errors.values())
    for row in rows:
        result = existing.get(artifact_id(row))
        if result:
            row["size"] = result["size"]
    write_rows(manifest, rows)
    print(f"{args.ecosystem}: {len(existing)}/{len(rows)} artifacts complete, "
          f"{len(errors)} unresolved errors, peak observed data {budget.peak:,} bytes", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("ecosystem", choices=("rubygems", "homebrew"))
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, choices=range(1, 9), default=4)
    args = parser.parse_args()
    results, manifest = paths(args.ecosystem)
    with (results / "collect.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        collect(args, results, manifest)


if __name__ == "__main__":
    main()
