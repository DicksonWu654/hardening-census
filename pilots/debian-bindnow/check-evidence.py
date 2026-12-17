import hashlib
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent
data = json.loads((root / "results.json").read_text())
totals = data["totals"]
assert totals["target_sources"] == len(data["sources"])
assert totals["target_sources"] == len({row["source"] for row in data["sources"]})
assert totals["build_pairs"] == sum(
    all(row["status"].get("arms", {}).get(arm, {}).get("build", {}).get("rc") == 0 for arm in ("stock", "now"))
    for row in data["sources"]
)
for row in data["sources"]:
    for arm, evidence in row["arms"].items():
        assert evidence["elf_total"] == sum(len(binary["elf"]) for binary in evidence["elf_inventory"])
        state = row["status"].get("arms", {}).get(arm, {})
        for stage in ("build", "runtime"):
            if state.get(stage):
                assert (root / state[stage]["log"]).is_file()
    for timing in row["timing"]:
        if "error" not in timing:
            assert len(timing["pairs"]) == 31
            assert all(pair.keys() == {"stock", "now"} for pair in timing["pairs"])
release_sum = hashlib.sha256((root / "reference/InRelease").read_bytes()).hexdigest()
provision = (root / "logs/provision.log").read_text()
assert release_sum in provision
rfc = (root / "FINAL-RFC.md").read_text()
assert len(rfc.split()) < 350 and not re.search("[\u2013\u2014]", rfc)
assert "https://github.com/DicksonWu654/hardening-census/tree/main/pilots/debian-bindnow" in rfc
assert rfc == (root / "FINAL-ISSUE.md").read_text()
print(f"{len(data['sources'])} package records and linked logs checked. RFC {len(rfc.split())} words.")
