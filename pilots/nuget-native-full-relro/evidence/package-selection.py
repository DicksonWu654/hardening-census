import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

data = Path(sys.argv[1])
members = defaultdict(list)
for line in (data / "results/eco/nuget/elf.jsonl").open():
    member = json.loads(line)
    members[member["package"].lower()].append(member)

writer = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
writer.writerow(["package", "version", "downloads", "repository", "repository_commit", "platform", "relro", "path", "elf_sha256"])
for line in (data / "manifests/eco/nuget.jsonl").open():
    package = json.loads(line)
    for member in members[package["name"].lower()]:
        if member["format"] != "elf":
            continue
        writer.writerow([
            package["name"], package["version"], package["popularity"],
            package["repository_url"], package["repository_commit"], member["platform"],
            member.get("relro"), member["path"], member["sha256"],
        ])
