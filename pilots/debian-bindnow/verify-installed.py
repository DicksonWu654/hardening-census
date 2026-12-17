import hashlib
import json
import subprocess
import sys
from pathlib import Path


inventory = json.loads(Path(sys.argv[1]).read_text())
expected = set(sys.argv[3:])
verified = set()
bad = []
for package in inventory:
    if package["kind"] != "binary":
        continue
    name = package["package"]
    query = subprocess.run(["dpkg-query", "-W", "-f=${Status}\t${Version}", name], text=True, capture_output=True)
    if query.returncode != 0 or not query.stdout.startswith("install ok installed\t"):
        continue
    version = query.stdout.split("\t", 1)[1]
    if version != package["version"]:
        bad.append(f"{name}: archive version {version}, expected rebuilt {package['version']}")
        continue
    verified.add(name)
    print(sys.argv[2], name, version, len(package["elf"]), sep="\t")
    for elf in package["elf"]:
        try:
            with Path(elf["path"]).open("rb") as binary:
                digest = hashlib.file_digest(binary, "sha256").hexdigest()
            if digest != elf["sha256"]:
                bad.append(f"{elf['path']}: installed hash {digest}, expected {elf['sha256']}")
        except OSError as error:
            bad.append(str(error))
bad.extend(f"{name}: rebuilt binary package not installed" for name in sorted(expected - verified))
if bad:
    raise SystemExit("\n".join(bad))
