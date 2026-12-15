import argparse
import concurrent.futures
import contextlib
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import zipfile
from collections import Counter
from email.parser import BytesHeaderParser
from pathlib import Path


PIPELINE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.append(str(PIPELINE))
from fetchlib import CHUNK_SIZE, MAX_DATA, MIN_FREE, download, member_path, native_magic


DATA = PIPELINE.parent / "data"
DISK_MARGIN = 64 * 1024**2
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
SHA256 = re.compile(r"[0-9a-f]{64}")
OUTPUTS = ("elf.jsonl", "bundled_libs.jsonl", "wheel_meta.jsonl")


class DiskLimit(RuntimeError):
    pass


def tree_bytes(root, exclude=None):
    total = 0
    for directory, dirs, files in os.walk(root):
        dirs[:] = [name for name in dirs if Path(directory, name) != exclude]
        for name in files:
            try:
                total += Path(directory, name).lstat().st_size
            except FileNotFoundError:
                continue
    return total


class DiskBudget:
    def __init__(self, scratch):
        self.scratch = scratch
        self.lock = threading.Lock()
        self.sizes = {}
        self.current = 0
        self.peak = 0
        self.peak_data = 0
        self.checked_at = 0
        self.external = 0
        self.halt = None

    def check(self, additional=0):
        if self.halt:
            raise DiskLimit(self.halt)
        now = time.monotonic()
        if now - self.checked_at >= 1:
            self.external = tree_bytes(DATA, self.scratch)
            self.checked_at = now
        data_size = self.external + self.current
        if shutil.disk_usage(self.scratch).free < MIN_FREE + DISK_MARGIN + additional:
            self.halt = "stopped at the scratch filesystem free-space floor"
        elif data_size + additional >= MAX_DATA - DISK_MARGIN:
            self.halt = "stopped at the census data size limit"
        if self.halt:
            raise DiskLimit(self.halt)
        self.peak_data = max(self.peak_data, data_size + additional)

    def set_size(self, package, size):
        self.current += size - self.sizes.get(package, 0)
        self.sizes[package] = size
        self.peak = max(self.peak, self.current)

    def register(self, package, size):
        with self.lock:
            self.set_size(package, size)

    def forget(self, package):
        with self.lock:
            self.current -= self.sizes.pop(package, 0)

    @contextlib.contextmanager
    def writer(self, package, path):
        with self.lock:
            self.check()
            previous_size = path.stat().st_size if path.exists() else 0
            output = path.open("wb")
            self.set_size(package, self.sizes[package] - previous_size)
        with output:
            def write(chunk):
                with self.lock:
                    self.check(len(chunk))
                    written = output.write(chunk)
                    self.set_size(package, self.sizes[package] + written)
            yield write


def extract_wheel(archive, root, writer):
    wheels = []
    with zipfile.ZipFile(archive) as wheel:
        for entry in wheel.infolist():
            if entry.is_dir():
                continue
            with wheel.open(entry) as member:
                prefix = member.read(4)
                path = member_path(entry.orig_filename)
                metadata = (len(path.parts) == 2 and path.parts[0].endswith(".dist-info")
                            and path.name in {"WHEEL", "RECORD"})
                if not metadata and native_magic(prefix) is None:
                    continue
                destination = root / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                if destination.exists():
                    raise ValueError(f"duplicate selected ZIP member {entry.filename!r}")
                with writer(destination) as write:
                    write(prefix)
                    while chunk := member.read(CHUNK_SIZE):
                        write(chunk)
                if metadata and path.name == "WHEEL":
                    wheels.append(destination)
    if len(wheels) != 1:
        raise ValueError(f"expected one .dist-info/WHEEL member, found {len(wheels)}")
    with wheels[0].open("rb") as stream:
        metadata = BytesHeaderParser().parsebytes(stream.read(1024**2))
    purelib = metadata.get("Root-Is-Purelib")
    return {
        "wheel_metadata_path": str(wheels[0].relative_to(root)),
        "generator": metadata.get("Generator"),
        "root_is_purelib": (
            {"true": True, "false": False}.get(purelib.strip().lower()) if purelib else None
        ),
        "root_is_purelib_header": purelib,
    }


def json_line(row):
    return json.dumps(row, ensure_ascii=True).encode("ascii") + b"\n"


def append_line(path, line):
    with path.open("ab", buffering=0) as output:
        fcntl.flock(output, fcntl.LOCK_EX)
        output.write(line)
        os.fsync(output.fileno())


def publish(stage, results, identity, recovering):
    for filename in OUTPUTS:
        staged = stage / filename
        if not staged.exists():
            continue
        with (results / filename).open("a+b", buffering=0) as output, staged.open("rb") as pending:
            fcntl.flock(output, fcntl.LOCK_EX)
            published = Counter()
            if recovering:
                output.seek(0)
                for line in output:
                    row = json.loads(line)
                    if all(row.get(key) == value for key, value in identity.items()):
                        published[line] += 1
            for line in pending:
                if published[line]:
                    published[line] -= 1
                else:
                    output.write(line)
            os.fsync(output.fileno())
    append_line(results / "done_pypi.txt", identity["package"].encode("ascii") + b"\n")


def validate_row(row):
    if not NAME.fullmatch(row["name"]):
        raise ValueError(f"invalid project name {row['name']!r}")
    filename = row["wheel_filename"]
    if Path(filename).name != filename or "\\" in filename or not filename.endswith(".whl"):
        raise ValueError(f"invalid wheel filename {filename!r}")
    if not SHA256.fullmatch(row["sha256"]) or type(row["size"]) is not int or row["size"] <= 0:
        raise ValueError(f"invalid wheel digest or size for {row['name']}")


def fetch(row, work, results, budget):
    name = row["name"]
    directory = work / name
    identity = {
        "ecosystem": "pypi", "package": name, "version": row["version"],
        "artifact": row["wheel_filename"],
    }
    stage = directory / "scan-results"
    ready = stage / "ready"
    recovering = ready.is_file()
    completed = False
    step = "recover" if recovering else "setup"
    try:
        if not recovering:
            if directory.exists():
                shutil.rmtree(directory)
            directory.mkdir()
            budget.register(name, 0)
            archive = directory / row["wheel_filename"]
            root = directory / "extracted"
            root.mkdir()

            def writer(path):
                return budget.writer(name, path)

            step = "download"
            download(row["url"], "files.pythonhosted.org", row["size"], row["sha256"],
                     lambda: writer(archive))
            step = "extract"
            metadata = extract_wheel(archive, root, writer)
            archive_size = archive.stat().st_size
            archive.unlink()
            with budget.lock:
                budget.set_size(name, budget.sizes[name] - archive_size)
            stage.mkdir()
            with writer(stage / "wheel_meta.jsonl") as write:
                write(json_line(identity | {"name": name, "wheel_filename": row["wheel_filename"]} | metadata))
            step = "scan"
            run = subprocess.run([
                sys.executable, "-I", str(PIPELINE / "scan.py"), "--ecosystem", "pypi",
                "--package", name, "--version", row["version"], "--artifact", row["wheel_filename"],
                "--root", str(root), "--out-elf", str(stage / "elf.jsonl"),
                "--out-libs", str(stage / "bundled_libs.jsonl"),
            ], cwd=PIPELINE, capture_output=True, text=True, errors="replace")
            budget.register(name, tree_bytes(directory))
            if run.returncode:
                raise RuntimeError(f"scanner exit {run.returncode}: {(run.stderr or run.stdout)[-4000:]}")
            shutil.rmtree(root)
            budget.register(name, tree_bytes(directory))
            pending_ready = stage / "ready.partial"
            with writer(pending_ready) as write:
                write(json_line(identity))
            pending_ready.replace(ready)
        elif json.loads(ready.read_bytes()) != identity:
            raise ValueError("staged scan has a different artifact identity")
        step = "publish"
        with budget.lock:
            budget.check()
        publish(stage, results, identity, recovering)
        completed = True
        return True
    except Exception as error:
        detail = identity | {"name": name, "step": step, "reason": f"{type(error).__name__}: {error}"}
        append_line(results / "fetch_errors_pypi.jsonl", json_line(detail))
        print(json.dumps(detail), file=sys.stderr, flush=True)
        return False
    finally:
        if completed or not ready.exists():
            if directory.exists():
                shutil.rmtree(directory)
            budget.forget(name)


def run(args, results):
    work = args.data_dir / "tmp/pypi"
    work.mkdir(parents=True, exist_ok=True)
    budget = DiskBudget(work)
    try:
        rows = []
        with args.manifest.open(encoding="utf-8") as manifest:
            for line in manifest:
                row = json.loads(line)
                validate_row(row)
                rows.append(row)
                if len(rows) == args.limit:
                    break
        if len({row["name"] for row in rows}) != len(rows):
            raise ValueError("manifest contains duplicate project names")
        done_path = results / "done_pypi.txt"
        errors = results / "fetch_errors_pypi.jsonl"
        errors.touch()
        done = set(done_path.read_text().splitlines()) if done_path.exists() else set()
        budget.register("", tree_bytes(work))
        with budget.lock:
            budget.check()
        for row in rows:
            name = row["name"]
            directory = work / name
            if not directory.exists():
                continue
            if name in done or not (directory / "scan-results/ready").exists():
                shutil.rmtree(directory)
            else:
                budget.register(name, tree_bytes(directory))
        budget.forget("")
        pending = [row for row in rows if row["name"] not in done]
        print(json.dumps({"manifest": len(rows), "already_done": len(rows) - len(pending),
                          "pending": len(pending), "workers": args.workers}), flush=True)
        completed = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as executor:
            futures = [executor.submit(fetch, row, work, results, budget) for row in pending]
            for index, future in enumerate(concurrent.futures.as_completed(futures), 1):
                completed += future.result()
                if index % 50 == 0 or index == len(pending):
                    print(json.dumps({"processed": index, "succeeded": completed,
                                      "failed": index - completed, "scratch_peak_bytes": budget.peak}),
                          flush=True)
        total_done = len(rows) - len(pending) + completed
        print(json.dumps({"manifest": len(rows), "done": total_done, "failed": len(rows) - total_done,
                          "scratch_peak_bytes": budget.peak, "observed_census_data_peak_bytes": budget.peak_data}),
              flush=True)
        return 0 if total_done == len(rows) else 1
    finally:
        if not any(work.iterdir()):
            work.rmdir()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=DATA / "manifests/pypi.jsonl")
    parser.add_argument("--data-dir", type=Path, default=DATA)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--workers", type=int, default=8, choices=range(1, 9))
    args = parser.parse_args()
    args.data_dir = args.data_dir.resolve()
    if not args.data_dir.is_relative_to(DATA):
        parser.error("--data-dir must be inside the census data directory")
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    if not (PIPELINE / "scan.py").is_file():
        parser.error("pipeline/scan.py is missing")
    results = args.data_dir / "results"
    results.mkdir(parents=True, exist_ok=True)
    with (results / ".pypi-fetch.lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            parser.error("another PyPI fetch is using this results directory")
        return run(args, results)


if __name__ == "__main__":
    raise SystemExit(main())
