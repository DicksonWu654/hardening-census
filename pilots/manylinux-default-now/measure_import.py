import argparse
import json
import os
import random
import statistics
import subprocess
from pathlib import Path

CHILD = """
import importlib
import json
import sys
from time import perf_counter_ns

started = perf_counter_ns()
module = importlib.import_module(sys.argv[1])
elapsed = perf_counter_ns() - started
with open('/proc/self/maps') as maps:
    loaded_native_members = sorted({
        member for line in maps
        if (member := line.rstrip().partition('/site-packages/')[2]) and '.so' in member
    })
print(json.dumps({
    "elapsed_ns": elapsed,
    "module_file": getattr(module, "__file__", None),
    "dlopen_flags": sys.getdlopenflags(),
    "loaded_native_members": loaded_native_members,
}))
"""


def sample(python, module, cwd):
    environment = os.environ.copy()
    for key in ("LD_BIND_NOW", "LD_PRELOAD", "PYTHONPATH", "PYTHONHOME"):
        environment.pop(key, None)
    for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        environment[key] = "1"
    child = subprocess.run(
        [str(python), "-IB", "-c", CHILD, module],
        cwd=cwd,
        env=environment,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if child.returncode:
        raise RuntimeError(f"{python} exited {child.returncode}\n{child.stderr}")
    return json.loads(child.stdout.strip().splitlines()[-1])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stock", type=Path)
    parser.add_argument("now", type=Path)
    parser.add_argument("module")
    parser.add_argument("--pairs", type=int, default=31)
    parser.add_argument("--cwd", type=Path, required=True)
    args = parser.parse_args()
    if args.pairs < 1:
        parser.error("--pairs must be positive")
    cpus = os.sched_getaffinity(0)
    cpu = min(cpus)
    os.sched_setaffinity(0, {cpu})
    interpreters = {"stock": args.stock.absolute(), "now": args.now.absolute()}
    for python in interpreters.values():
        sample(python, args.module, args.cwd)
    randomizer = random.Random(59)
    pairs = []
    for _ in range(args.pairs):
        order = ["stock", "now"]
        randomizer.shuffle(order)
        pairs.append({
            "order": order,
            **{variant: sample(interpreters[variant], args.module, args.cwd) for variant in order},
        })
    stock = statistics.median(pair["stock"]["elapsed_ns"] for pair in pairs)
    now = statistics.median(pair["now"]["elapsed_ns"] for pair in pairs)
    print(json.dumps({
        "module": args.module,
        "cpu": cpu,
        "stock_median_ns": stock,
        "now_median_ns": now,
        "paired_median_delta_ns": statistics.median(
            pair["now"]["elapsed_ns"] - pair["stock"]["elapsed_ns"] for pair in pairs
        ),
        "paired_median_delta_percent": statistics.median(
            100 * (pair["now"]["elapsed_ns"] / pair["stock"]["elapsed_ns"] - 1)
            for pair in pairs
        ),
        "pairs": pairs,
    }, indent=2))


if __name__ == "__main__":
    main()
