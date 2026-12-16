import concurrent.futures
import csv
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from base64 import b64decode
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).resolve().parent
sys.dont_write_bytecode = True


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


DISCOVER = load("discover")
SCAN = load("scan_wheel")


def publisher_metadata(name, version, filename):
    path = "/".join(quote(value, safe="") for value in (name, version, filename))
    try:
        result = DISCOVER.read_json(f"https://pypi.org/integrity/{path}/provenance")
    except HTTPError as error:
        if error.code != 404:
            raise
        return {"name": name, "status": 404}
    publishers = []
    for bundle in result.get("attestation_bundles", []):
        publisher = dict(bundle["publisher"])
        certificate = b64decode(bundle["attestations"][0]["verification_material"]["certificate"])
        result = subprocess.check_output(
            ["openssl", "x509", "-inform", "DER", "-noout", "-text"],
            input=certificate,
        ).decode()
        run = re.search(r"https://github\.com/[\w./-]+/actions/runs/\d+/attempts/\d+", result)
        commit = re.search(r"(?m)^\s*1\.3\.6\.1\.4\.1\.57264\.1\.3:\s*\n\s*([0-9a-f]{40})\s*$", result)
        if run:
            publisher["run"] = run.group(0)
        if commit:
            publisher["workflow_commit"] = commit.group(1)
            repository, workflow = publisher.get("repository"), publisher.get("workflow")
            if repository and workflow:
                publisher["workflow_url"] = f"https://github.com/{repository}/blob/{commit.group(1)}/.github/workflows/{workflow}"
        publishers.append(publisher)
    return {"name": name, "status": 200, "publishers": publishers}


def download_inventory(name, wheel):
    url = wheel["url"]
    if urlsplit(url).hostname != "files.pythonhosted.org":
        raise ValueError("PyPI file URL has an unexpected host")
    if Path(wheel["filename"]).name != wheel["filename"]:
        raise ValueError("invalid filename")
    with tempfile.TemporaryDirectory(dir=ROOT / "tmp") as scratch:
        path = Path(scratch) / wheel["filename"]
        with DISCOVER.request(url) as response, path.open("wb") as stream:
            if urlsplit(response.geturl()).hostname != "files.pythonhosted.org":
                raise ValueError("PyPI file URL redirected off files.pythonhosted.org")
            shutil.copyfileobj(response, stream)
        with path.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        if digest != wheel["digests"]["sha256"] or path.stat().st_size != wheel["size"]:
            raise ValueError("PyPI artifact does not match recorded size and digest")
        return {"name": name, "url": url, "status": "ok", **SCAN.scan(path)}


def inventory(project):
    name = project["name"]
    try:
        version = project["version"]
        metadata = DISCOVER.read_json(f"https://pypi.org/pypi/{quote(name, safe='')}/{quote(version, safe='')}/json")
        wheel = next(file for file in metadata["urls"] if file["filename"] == project["published_wheel"])
        scan = download_inventory(name, wheel)
        provenance = publisher_metadata(name, version, wheel["filename"])
        return scan, provenance
    except Exception as error:
        return {"name": name, "status": "error", "error": f"{type(error).__name__}: {error}"}, None


def main():
    with (ROOT / "cohort.tsv").open() as stream:
        names = {row["name"] for row in csv.DictReader(stream, delimiter="\t")}
    with (ROOT / "screening.jsonl").open() as stream:
        selected = [row for row in map(json.loads, stream) if row["name"] in names]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        with (
            (ROOT / "published-inventory.jsonl").open("w") as stream,
            (ROOT / "logs/publication-provenance.jsonl").open("w") as metadata,
        ):
            for row, provenance in pool.map(inventory, selected):
                stream.write(json.dumps(row, sort_keys=True) + "\n")
                stream.flush()
                if provenance:
                    metadata.write(json.dumps(provenance, sort_keys=True) + "\n")
                    metadata.flush()
                print(row["name"], row["status"], len(row.get("elf", [])), row.get("error", ""), flush=True)


if __name__ == "__main__":
    main()
