import _ctypes
import os
import pathlib
import sys

library, runtime, mode = sys.argv[1:]
if runtime != "none":
    _ctypes.dlopen("libstdc++.so.6", os.RTLD_NOW | os.RTLD_GLOBAL)
    if runtime == "coreclr":
        coreclr = sorted(pathlib.Path("/usr/share/dotnet/shared/Microsoft.NETCore.App").glob("*/libcoreclr.so"))[-1]
        _ctypes.dlopen(str(coreclr), os.RTLD_NOW | os.RTLD_GLOBAL)
try:
    _ctypes.dlopen(library, getattr(os, f"RTLD_{mode}") | os.RTLD_LOCAL)
except OSError as error:
    print(runtime, mode, "failed:", error)
    sys.exit(1)
print(runtime, mode, "loaded")
