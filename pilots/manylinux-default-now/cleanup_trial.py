import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / "logs"
STOCK = "quay.io/pypa/manylinux_2_28_x86_64@sha256:a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e"
NOW = "manylinux-relro-trial:20261216-a68affc83eb8"


def docker(*args):
    result = subprocess.run(["docker", *args], capture_output=True, text=True, timeout=90)
    print("$ docker", " ".join(args))
    print(result.stdout.strip())
    if result.stderr.strip():
        print(result.stderr.strip())
    return result


def main():
    active = docker("ps", "-a", "--filter", "label=org.hardening-census.trial", "--format", "{{.Names}}")
    if active.returncode or active.stdout.strip():
        raise RuntimeError("trial containers remain active or Docker did not respond")
    for name in ("manylinux-trial-specs-stage-20261216", "manylinux-trial-stock-probe", "manylinux-trial-now-probe"):
        staged = docker("ps", "-a", "--filter", f"name=^/{name}$", "--format", "{{.Names}}")
        if staged.returncode or staged.stdout.strip():
            raise RuntimeError(f"staging container remains: {name}")
    inputs = [NOW, STOCK]
    db = LOGS / "trial-added-db-images.txt"
    if db.exists():
        inputs.extend(dict.fromkeys(db.read_text().splitlines()))
    for image in inputs:
        if docker("image", "inspect", "--format", "{{.Id}}", image).returncode:
            continue
        if docker("image", "rm", image).returncode:
            raise RuntimeError(f"could not remove {image}")
        if docker("image", "inspect", "--format", "{{.Id}}", image).returncode == 0:
            raise RuntimeError(f"image reference still exists: {image}")
    scratch = ROOT / "tmp"
    for path in scratch.iterdir():
        if path.is_dir() and not path.is_symlink():
            shutil.rmtree(path)
        else:
            path.unlink()
    print(json.dumps({"trial_containers_remaining": 0, "trial_image_references_remaining": 0,
                      "scratch_entries_remaining": len(list(scratch.iterdir()))}, sort_keys=True))


if __name__ == "__main__":
    main()
