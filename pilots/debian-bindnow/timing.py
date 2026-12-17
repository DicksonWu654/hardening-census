import json
import os
import re
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

PATTERN = re.compile(
    r"/(?:libX11|libgstreamer-1\.0|libgstvideo-1\.0|libgstbase-1\.0|libglib-2\.0|libgio-2\.0|"
    r"libgobject-2\.0|libgdk_pixbuf-2\.0|libMagickCore-7\.Q16|libnss3|libicuuc|libicui18n|"
    r"libharfbuzz|libxml2|libarchive)\.so(?:\.[0-9.]+)?$"
)
OUTPUT = Path("/output")
ARMS = ("stock", "now")


def candidates(arm):
    binaries = json.loads((OUTPUT / f"{arm}-elf.json").read_text())
    return {
        (binary["package"], elf["path"]): (binary["deb"], elf)
        for binary in binaries if binary["kind"] == "binary"
        for elf in binary["elf"] if elf["dynamic"] and PATTERN.search(elf["path"])
    }


def sample(exe, library, directories):
    env = dict(os.environ, LD_LIBRARY_PATH=directories)
    env.pop("LD_BIND_NOW", None)
    load = subprocess.run([exe, library], env=env, check=True, capture_output=True, text=True)
    start_env = dict(env, LD_PRELOAD=str(library))
    start = time.perf_counter_ns()
    process = subprocess.run(["/bin/true"], env=start_env, check=True, capture_output=True)
    elapsed = time.perf_counter_ns() - start
    if process.stderr:
        raise RuntimeError(process.stderr.decode(errors="replace"))
    return {"dlopen_ns": int(load.stdout.split("\t")[-1]), "process_ns": elapsed}


def main():
    entries = {arm: candidates(arm) for arm in ARMS}
    common = set(entries["stock"]) & set(entries["now"])
    sorted_candidates = sorted(
        common,
        key=lambda key: (entries["stock"][key][1]["now"], -entries["stock"][key][1]["bytes"], key),
    )[:2]
    results = []
    if not sorted_candidates:
        return
    cpu = min(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {cpu})
    with tempfile.TemporaryDirectory() as tmp:
        roots = {arm: Path(tmp) / arm for arm in ARMS}
        directories = {}
        for arm, root in roots.items():
            archives = {entries[arm][key][0] for key in common}
            for deb in sorted(archives):
                subprocess.run(["dpkg-deb", "-x", OUTPUT / arm / deb, root], check=True)
            directories[arm] = ":".join(str(path) for path in sorted((root / "usr/lib").glob("*-linux-gnu")))
        for key in sorted_candidates:
            record = {
                "package": key[0], "path": key[1], "cpu": cpu,
                "elf": {arm: entries[arm][key][1] for arm in ARMS}, "pairs": [],
            }
            try:
                def run(arm):
                    return sample(OUTPUT / "dlopen", roots[arm] / key[1].lstrip("/"), directories[arm])

                for _ in range(5):
                    for arm in ARMS:
                        run(arm)
                for i in range(31):
                    order = ARMS if i % 2 == 0 else ARMS[::-1]
                    record["pairs"].append({arm: run(arm) for arm in order})
                record["median_paired_delta_ns"] = {
                    metric: statistics.median(pair["now"][metric] - pair["stock"][metric] for pair in record["pairs"])
                    for metric in ("dlopen_ns", "process_ns")
                }
            except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
                record["error"] = str(error)
                if getattr(error, "stderr", None):
                    record["stderr"] = str(error.stderr)
            results.append(record)
    (OUTPUT / "timing.json").write_text(json.dumps(results, indent=2) + "\n")


if __name__ == "__main__":
    main()
