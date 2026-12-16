import hashlib
import io
import json
import re
import subprocess
import sys
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(sys.argv[1])

def scan(item):
    package, version = item.split("@")
    key = package.lower()
    url = f"https://api.nuget.org/v3-flatcontainer/{key}/{version}/{key}.{version}.nupkg"
    result = {"package": package, "version": version, "url": url}
    try:
        with urllib.request.urlopen(url, timeout=90) as response:
            archive = response.read(180_000_001)
        if len(archive) > 180_000_000:
            raise ValueError("package exceeds scan size limit")
        result["archive_sha256"] = hashlib.sha256(archive).hexdigest()
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            result["runtime_members"] = [name for name in zipped.namelist() if "/native/" in name or name.endswith(".nuspec")]
            assets = result["elfs"] = []
            for name in zipped.namelist():
                if not re.search(r"linux|\.so(?:\.|$)|^content/", name, re.I) or name.endswith("/"):
                    continue
                with zipped.open(name) as member:
                    magic = member.read(4)
                    if magic != b"\x7fELF":
                        continue
                    data = magic + member.read()
                directory = root / key / version
                directory.mkdir(parents=True, exist_ok=True)
                digest = hashlib.sha256(data).hexdigest()
                path = directory / (digest[:12] + "-" + Path(name).name)
                path.write_bytes(data)
                output = subprocess.run(["readelf", "-W", "-h", "-l", "-d", "-V", "-p", ".comment", str(path)],
                                        text=True, capture_output=True, check=False).stdout
                (path.with_suffix(path.suffix + ".readelf")).write_text(output)
                requirements = output.split("Version needs section", 1)[-1] if "Version needs section" in output else ""
                versions = sorted(set(re.findall(r"GLIBC_(\d+(?:\.\d+)+)", requirements)), key=lambda value: tuple(map(int, value.split("."))))
                assets.append({
                    "path": name, "file": str(path), "sha256": digest,
                    "machine": next((line.split(":", 1)[1].strip() for line in output.splitlines() if "Machine:" in line), None),
                    "relro": "GNU_RELRO" in output,
                    "now": any("BIND_NOW" in line or re.search(r"\bNOW\b", line) for line in output.splitlines() if "(FLAGS" in line or "(BIND_NOW)" in line),
                    "glibc_floor": versions[-1] if versions else None,
                    "needed": re.findall(r"Shared library: \[(.*?)\]", output),
                    "compiler": [line.strip() for line in output.splitlines() if "GCC:" in line or "clang version" in line],
                })
    except (OSError, ValueError) as exc:
        result["error"] = str(exc)
    return result

with ThreadPoolExecutor(max_workers=4) as pool:
    for result in pool.map(scan, sys.argv[2:]):
        print(json.dumps(result), flush=True)
