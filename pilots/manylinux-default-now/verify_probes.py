import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TABLE = re.compile(r"^PT_GNU_RELRO BIND_NOW (\d) (\d) (\S+)\n([0-9a-f]{64}) ", re.M)


def read_probe(log):
    return {
        name: {"gnu_relro": relro == "1", "bind_now": now == "1", "sha256": digest}
        for relro, now, name, digest in TABLE.findall(log.read_text())
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stock", type=Path, default=ROOT / "logs/probe-stock.log")
    parser.add_argument("--test", type=Path, default=ROOT / "logs/probe-now.log")
    args = parser.parse_args()
    stock, trial = json.loads((ROOT / "logs/image-inspect.json").read_text())
    old_layers = stock["RootFS"]["Layers"]
    new_layers = trial["RootFS"]["Layers"]
    if new_layers[:-1] != old_layers:
        raise ValueError("the test image does not consist of the stock layers plus one layer")
    fields = stock["Config"] | trial["Config"]
    changed = sorted(k for k in fields if stock["Config"].get(k) != trial["Config"].get(k))
    if set(changed) - {"ArgsEscaped"}:
        raise ValueError(f"unexpected changes to the image runtime configuration: {changed}")
    old = read_probe(args.stock)
    new = read_probe(args.test)
    if len(old) != 6 or old.keys() != new.keys():
        raise ValueError("expected six corresponding compiled probe pairs")
    for file, result in old.items():
        assert result["gnu_relro"] and not result["bind_now"]
        assert new[file]["gnu_relro"]
        if file.endswith("-default.so"):
            assert new[file]["bind_now"]
        else:
            assert new[file] == result
    print(json.dumps({
        "stock": old,
        "test": new,
        "stock_image_id": stock["Id"],
        "test_image_id": trial["Id"],
        "specs_layer_uncompressed_digest": new_layers[-1],
        "docker_config_metadata_changes": changed,
    }, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
