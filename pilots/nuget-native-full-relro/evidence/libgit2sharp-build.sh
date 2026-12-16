set -euo pipefail
. /job/evidence/build-space.sh
space_available
export CMAKE_BUILD_PARALLEL_LEVEL=3
export RID=linux-x64
if ! command -v gcc >/dev/null; then
    sed -i '/bullseye-security/d' /etc/apt/sources.list
    apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends build-essential ca-certificates cmake git libssl-dev pkg-config python3
fi
if ! command -v cmake >/dev/null; then
    mkdir -p /opt/cmake
    tar xf /job/scratch/sources/cmake-3.30.3-linux-x86_64.tar.gz --strip-components=1 -C /opt/cmake
    export PATH=/opt/cmake/bin:$PATH
fi
gcc --version | sed -n '1p'
ld --version | sed -n '1p'
ldd --version | sed -n '1p'
cmake --version | sed -n '1p'
mkdir -p /trial
cd /trial
output=/job/targets/libgit2sharp-nativebinaries
test_result=0
if [ "${1:-}" = builtin ]; then
    export CMAKE_TOOLCHAIN_FILE=/trial/libgit2-toolchain.cmake
    printf '%s\n' 'set(REGEX_BACKEND builtin CACHE STRING "")' > "$CMAKE_TOOLCHAIN_FILE"
fi
for lane in stock patched; do
    cp -r "/job/scratch/$lane/libgit2sharp" "$lane"
    (
        cd "$lane"
        wait_for_build_space
        TERM=xterm bash build.libgit2.sh
        cmake -S libgit2 -B libgit2/build -DBUILD_TESTS=ON
        wait_for_build_space
        cmake --build libgit2/build --parallel 3
    ) > "$output/$lane.build.log" 2>&1
    if ! (
        cd "$lane/libgit2/build"
        ctest -j3 -R '^(offline|util)$' --output-on-failure
    ) > "$output/$lane.offline-tests.log" 2>&1; then
        test_result=1
    fi
    library="$PWD/$lane/nuget.package/runtimes/linux-x64/native/libgit2-5853918.so"
    python3 - "$library" <<'PY'
import ctypes
import os
import sys

library = ctypes.CDLL(sys.argv[1], mode=os.RTLD_NOW | os.RTLD_LOCAL)
major, minor, revision = (ctypes.c_int() for unused in range(3))
assert library.git_libgit2_init() > 0
assert library.git_libgit2_version(ctypes.byref(major), ctypes.byref(minor), ctypes.byref(revision)) == 0
version = major.value, minor.value, revision.value
assert version == (1, 8, 6)
assert library.git_libgit2_shutdown() == 0
print("RTLD_NOW loaded libgit2", ".".join(map(str, version)))
PY
    cp "$library" "/job/scratch/libgit2sharp-$lane.so"
done
bash /job/evidence/elf-compare.sh /job/scratch/libgit2sharp-stock.so /job/scratch/libgit2sharp-patched.so "$output" /job/scratch/packages/libgit2sharp.nativebinaries/2.0.324/b7d3970367f2-libgit2-5853918.so
exit "$test_result"
