import hashlib
import os
import re
import shlex
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path, PurePosixPath
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
REPOSITORY = "https://quay.io/v2/pypa/manylinux_2_28_x86_64"
LAYER_DIGEST = "bb0ff8101aca3356b37f3f6e69f64fcccae1d02e41b552cf7e745d7c778445b9"
BIN = PurePosixPath("opt/rh/gcc-toolset-14/root/usr/bin")
LIB = PurePosixPath("opt/rh/gcc-toolset-14/root/usr/lib/gcc/x86_64-redhat-linux/14")
DRIVERS = ("gcc", "g++")
CRT = ("libgcc.a", "crtbegin.o", "crtbeginS.o", "crtend.o", "crtendS.o")
MATRIX = {
    "executable": [],
    "default_shared": ["-shared"],
    "explicit_lazy": ["-shared", "-Wl,-z,lazy"],
}
LINK_SPEC = re.compile(rb"(?m)^(\*link:\n[^\n]+)$")


def stage_toolset(directory):
    layer = directory / "layer.tar.gz"
    url = f"{REPOSITORY}/blobs/sha256:{LAYER_DIGEST}"
    with urlopen(Request(url, headers={"User-Agent": "hardening-census/0.1"}), timeout=60) as response:
        with layer.open("wb") as output:
            shutil.copyfileobj(response, output)
    with layer.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != LAYER_DIGEST:
        raise ValueError(f"toolset layer checksum mismatch: {digest}")
    print("Verified registry layer", digest)
    wanted = {BIN / name for name in DRIVERS} | {LIB / name for name in CRT}
    with tarfile.open(layer) as archive:
        members = {PurePosixPath(member.name): member for member in archive}
        if LIB / "specs" in members:
            raise ValueError("the packaged toolset already supplies a specs file")
        for path in sorted(wanted):
            target = path
            member = members[target]
            seen = set()
            while member.issym() or member.islnk():
                if target in seen:
                    raise ValueError(f"cyclic archive link at {target}")
                seen.add(target)
                link = PurePosixPath(member.linkname)
                target = target.parent / link if member.issym() else link
                target = PurePosixPath(os.path.normpath(target))
                if target.parent != path.parent:
                    raise ValueError(f"unexpected archive destination for {path}: {target}")
                member = members[target]
            if not member.isfile():
                raise ValueError(f"expected a regular file at {target}")
            destination = directory / path
            destination.parent.mkdir(parents=True, exist_ok=True)
            with archive.extractfile(member) as source, destination.open("wb") as output:
                shutil.copyfileobj(source, output)
            destination.chmod(member.mode & 0o755)
            print("Layer member", path, target, member.size)
    layer.unlink()


def linker_args(driver, flags, directory):
    result = subprocess.run(
        [str(driver), "-###", "-fno-use-linker-plugin", *flags, "probe-input.o", "-o", "probe-output"],
        check=False,
        capture_output=True,
        text=True,
        cwd=directory,
    )
    if result.returncode:
        raise RuntimeError(result.stderr)
    commands = [shlex.split(line) for line in result.stderr.splitlines() if line.startswith(" ")]
    args = next((command for command in commands if command and Path(command[0]).name in {"collect2", "ld"}), None)
    if args is None:
        raise RuntimeError(result.stderr)
    return result.stderr, args


def main():
    with tempfile.TemporaryDirectory(prefix="toolset.", dir=ROOT / "tmp") as temporary:
        directory = Path(temporary)
        stage_toolset(directory)
        specs = directory / LIB / "specs"
        baseline = {}
        dumps = {}
        for driver in DRIVERS:
            binary = directory / BIN / driver
            version = subprocess.check_output([str(binary), "--version"], text=True).splitlines()[0]
            libgcc = subprocess.check_output([str(binary), "-print-libgcc-file-name"], text=True).strip()
            print("Driver", version, "libgcc", libgcc)
            assert Path(libgcc).parent.resolve() == specs.parent.resolve(), libgcc
            dumps[driver] = subprocess.check_output([str(binary), "-dumpspecs"])
            for key, flags in MATRIX.items():
                _, args = linker_args(binary, flags, directory)
                baseline[driver, key] = args
                print(driver, key, "stock", shlex.join(args))
        if dumps["gcc"] != dumps["g++"]:
            raise ValueError("gcc and g++ report different built-in specs")
        modified, substitutions = LINK_SPEC.subn(rb"\1 %{shared:-z now}", dumps["gcc"])
        assert substitutions == 1
        specs.write_bytes(modified)
        for driver in DRIVERS:
            for key, flags in MATRIX.items():
                diagnostics, target = linker_args(directory / BIN / driver, flags, directory)
                print(driver, key, "now", shlex.join(target))
                prefix = "Reading specs from "
                loaded = [Path(line.removeprefix(prefix)).resolve() for line in diagnostics.splitlines() if line.startswith(prefix)]
                assert specs.resolve() in loaded, diagnostics
                stock = baseline[driver, key]
                if key == "executable":
                    assert target == stock
                else:
                    index = next(i for i in range(len(target) - 1) if target[i:i + 2] == ["-z", "now"])
                    assert target[:index] + target[index + 2:] == stock
                    if key == "explicit_lazy":
                        assert index < target.index("lazy")
        (ROOT / "gcc-stock.specs").write_bytes(dumps["gcc"])
        (ROOT / "gcc-now.specs").write_bytes(modified)
        print("PASS 6/6 command comparisons with automatic GCC specs. No linked files produced.")


if __name__ == "__main__":
    main()
