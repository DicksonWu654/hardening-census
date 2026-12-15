import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
import tarfile
from tempfile import NamedTemporaryFile

from . import __version__
from .archive import READ_ERRORS, scan_archive
from .diff import compare


def scanner_identity():
    directory = Path(__file__).parent
    digest = hashlib.sha256()
    for name in ("__init__.py", "__main__.py", "archive.py", "binary.py", "diff.py", "observations.py"):
        digest.update(name.encode() + b"\0" + (directory / name).read_bytes() + b"\0")
    return {
        "version": __version__, "revision": digest.hexdigest(),
        "census_source": "d10c9560840c125b944c057c9727580968e65d73",
        "dependencies": {name: version(name) for name in ("lief", "pefile", "pyelftools")},
    }


def check_destination(destination, sources):
    for source in sources:
        if destination.resolve() == source.resolve() or destination.exists() and destination.samefile(source):
            raise ValueError("JSON output must be distinct from the input files")


def write_json(data, path=None):
    if path is None:
        sys.stdout.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
        return
    temporary = None
    try:
        with NamedTemporaryFile(dir=path.parent, prefix=".census-scan-", delete=False, mode="w", encoding="utf-8") as out:
            temporary = Path(out.name)
            json.dump(data, out, indent=2, sort_keys=True)
            out.write("\n")
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(prog="census-scan")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    scan = commands.add_parser("scan", help="scan a local wheel or npm tarball")
    scan.add_argument("archive", type=Path)
    scan.add_argument("--json", required=True, type=Path, help="output report path")
    scan.add_argument("--origin-kind", choices=("local", "pypi", "npm-registry", "external-npm"), default="local")
    scan.add_argument("--origin", help="source URL or other provenance reference, recorded as text")
    diff = commands.add_parser("diff", help="compare two scan reports")
    diff.add_argument("old", type=Path)
    diff.add_argument("new", type=Path)
    diff.add_argument("--json", type=Path, help="output path (default stdout)")
    args = parser.parse_args()
    try:
        if args.command == "scan":
            if args.origin_kind != "local" and not args.origin:
                raise ValueError("--origin is required for non-local origins")
            check_destination(args.json, [args.archive])
            result = scan_archive(args.archive, args.origin_kind, args.origin, scanner_identity())
        else:
            if args.json:
                check_destination(args.json, [args.old, args.new])
            result = compare(args.old, args.new)
        write_json(result, args.json)
    except (*READ_ERRORS, tarfile.TarError, RecursionError) as error:
        print(f"census-scan: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
