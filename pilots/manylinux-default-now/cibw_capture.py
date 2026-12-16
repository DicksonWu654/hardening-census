import os
from pathlib import Path, PurePosixPath

from cibuildwheel.__main__ import main
from cibuildwheel.oci_container import OCIContainer

OUT = Path(os.environ.pop("TRIAL_CAPTURE")).resolve()
BUILT = PurePosixPath("/tmp/cibuildwheel/built_wheel")
REPAIRED = PurePosixPath("/tmp/cibuildwheel/repaired_wheel")
stock_glob = OCIContainer.glob
stock_call = OCIContainer.call


def captured_glob(self, path, pattern):
    files = stock_glob(self, path, pattern)
    if files and pattern == "*.whl" and path in {BUILT, REPAIRED}:
        self.copy_out(path, OUT / path.name)
    return files


def bounded_download_call(self, args, **kwargs):
    if kwargs.get("env") is not None:
        kwargs["env"] = {**kwargs["env"], "UV_CONCURRENT_DOWNLOADS": "2"}
    return stock_call(self, args, **kwargs)


OCIContainer.glob = captured_glob
OCIContainer.call = bounded_download_call
main()
