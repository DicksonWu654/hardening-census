import argparse
import json
import os
import re
import subprocess
import time
from datetime import datetime, timezone

THRESHOLDS = {"/work": 60 * 1024 ** 3, "/": 30 * 1024 ** 3}


def read_status():
    available = {}
    for path in THRESHOLDS:
        usage = os.statvfs(path)
        available[path] = usage.f_bavail * usage.f_frsize
    output = subprocess.run(["sensors"], check=True, capture_output=True, text=True).stdout
    temperatures = [float(value) for value in re.findall(r"^Package id \d+:\s*\+?([-\d.]+)°C", output, re.M)]
    package_temperature = max(temperatures) if temperatures else None
    blockers = [path for path, threshold in THRESHOLDS.items() if available[path] < threshold]
    if package_temperature is None or package_temperature > 85:
        blockers.append("cpu_package_temperature")
    return {
        "time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "available_bytes": available,
        "minimum_available_bytes": THRESHOLDS,
        "cpu_package_temperature_c": package_temperature,
        "max_cpu_package_temperature_c": 85,
        "blockers": blockers,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch-seconds", type=int, default=0)
    args = parser.parse_args()
    until = time.monotonic() + args.watch_seconds
    while True:
        status = read_status()
        print(json.dumps(status, sort_keys=True), flush=True)
        if not status["blockers"]:
            return 0
        remaining = until - time.monotonic()
        if remaining <= 0:
            return 1
        time.sleep(min(30, remaining))


if __name__ == "__main__":
    raise SystemExit(main())
