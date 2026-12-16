import importlib.util
import json
import re
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_file_location("published", ROOT / "published.py")
PUBLISHED = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PUBLISHED)

INPUTS = {
    "numpy": ("scipy-openblas64", "0.3.34.237.2"),
    "scipy": ("scipy-openblas32", "0.3.31.22.0"),
}
GRAFT_NAME = re.compile(r"^(.+)-([0-9a-f]{8})(\..+)$")


def main():
    with (ROOT / "published-inventory.jsonl").open() as stream:
        wheels = {row["name"]: row for row in map(json.loads, stream)}
    result = []
    for consumer, (provider, version) in INPUTS.items():
        metadata = PUBLISHED.DISCOVER.read_json(f"https://pypi.org/pypi/{provider}/{version}/json")
        chosen = [wheel for wheel in metadata["urls"] if PUBLISHED.DISCOVER.manylinux_wheel(wheel)]
        if len(chosen) != 1:
            raise ValueError(f"expected a single compatible x86-64 wheel for {provider}")
        upstream = PUBLISHED.download_inventory(provider, chosen[0])
        downstream = wheels[consumer]
        matches = []
        for orig in upstream["elf"]:
            if orig["parse_error"]:
                raise ValueError(orig["parse_error"])
            for graft in downstream["elf"]:
                name = GRAFT_NAME.fullmatch(PurePosixPath(graft["path"]).name)
                if not name:
                    continue
                base, shorthash, extension = name.groups()
                if f"{base}{extension}" != PurePosixPath(orig["path"]).name:
                    continue
                if shorthash != orig["sha256"][:8]:
                    continue
                ids = sorted(set(orig["gnu_build_ids"]) & set(graft["gnu_build_ids"]))
                matches.append({
                    "gnu_build_ids": ids,
                    "auditwheel_source_sha256_prefix": shorthash,
                    "provider_path": orig["path"],
                    "provider_file_sha256": orig["sha256"],
                    "provider_relro": orig["relro"],
                    "consumer_path": graft["path"],
                    "consumer_file_sha256": graft["sha256"],
                    "consumer_relro": graft["relro"],
                })
        result.append({
            "consumer": consumer,
            "consumer_wheel": downstream["filename"],
            "provider": provider,
            "provider_version": version,
            "provider_wheel": upstream,
            "graft_matches": matches,
        })
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
