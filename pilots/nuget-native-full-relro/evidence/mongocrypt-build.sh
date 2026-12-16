set -euo pipefail
. /job/evidence/build-space.sh
space_available
export PATH=/root/.local/bin:$PATH
export CMAKE_BUILD_PARALLEL_LEVEL=3
if ! command -v python3 >/dev/null && [ -x /opt/python/cp311-cp311/bin/python3 ]; then
    export PATH=/opt/python/cp311-cp311/bin:$PATH
fi
version=$1
dfp_options=()
toolchain_options=()
if [ "$#" -gt 1 ] && [ "$2" = centos7 ]; then
    toolchain_options=(-DENABLE_SSL=OFF -DENABLE_SASL=OFF)
fi
case "$version" in
    1.11.0)
        source_name=mongocrypt-legacy
        libbson=1.27.1
        published=/job/scratch/packages/mongodb.libmongocrypt/1.12.0/709850c9a706-libmongocrypt.so
        ;;
    1.21.1)
        source_name=mongocrypt-nuget
        libbson=2.5.6
        published=/job/scratch/packages/mongodb.driver.encryption/3.14.1/06a5dcb1bd2b-libmongocrypt.so
        dfp_options=(-DFETCHCONTENT_SOURCE_DIR_INTEL_DFP=/job/scratch/dfp-check)
        ;;
    *)
        exit 2
        ;;
esac
if ! command -v gcc >/dev/null; then
    apt-get update -qq
    DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends build-essential ca-certificates libssl-dev pkg-config python3 zlib1g-dev
fi
mkdir -p /opt/cmake
if [ ! -x /opt/cmake/bin/cmake ]; then
    tar xf /job/scratch/sources/cmake-3.30.3-linux-x86_64.tar.gz --strip-components=1 -C /opt/cmake
fi
export PATH=/opt/cmake/bin:$PATH
gcc --version | sed -n '1p'
ld --version | sed -n '1p'
ldd --version | sed -n '1p'
cmake --version | sed -n '1p'
mkdir -p /trial/mongocrypt
cd /trial/mongocrypt
tar xf "/job/scratch/sources/mongo-c-driver-$libbson.tar.gz"
printf '%s\n' "$libbson" > "mongo-c-driver-$libbson/VERSION_CURRENT"
if [ "$version" = 1.11.0 ]; then
    patch -d "mongo-c-driver-$libbson" -p1 < /job/scratch/stock/mongocrypt-legacy/etc/libbson-remove-GCC-diagnostic-pragma.patch
fi
output="/job/targets/libmongocrypt/$version${2:+-$2}"
mkdir -p "$output"
for lane in stock patched; do
    cp -r "/job/scratch/$lane/$source_name" "$lane"
    cd "$lane"
    cmake -S . -B build -DCMAKE_BUILD_TYPE=RelWithDebInfo "-DBUILD_VERSION=$version" \
        -DDISABLE_NATIVE_CRYPTO=ON -DENABLE_ONLINE_TESTS=OFF \
        "-DMONGOCRYPT_MONGOC_DIR=/trial/mongocrypt/mongo-c-driver-$libbson" \
        "${dfp_options[@]}" "${toolchain_options[@]}" > "$output/$lane.configure.log" 2>&1
    wait_for_build_space
    cmake --build build --parallel 3 > "$output/$lane.build.log" 2>&1
    ctest --test-dir build -j3 --output-on-failure > "$output/$lane.tests.log" 2>&1
    LD_BIND_NOW=1 ctest --test-dir build -j3 --output-on-failure > "$output/$lane.eager-tests.log" 2>&1
    python3 - "$PWD/build/libmongocrypt.so" "$version" <<'PY'
import ctypes
import os
import sys
library = ctypes.CDLL(sys.argv[1], mode=os.RTLD_NOW | os.RTLD_LOCAL)
library.mongocrypt_version.restype = ctypes.c_char_p
print(library.mongocrypt_version(None).decode())
assert library.mongocrypt_version(None).decode() == sys.argv[2]
PY
    cd /trial/mongocrypt
done
bash /job/evidence/elf-compare.sh /trial/mongocrypt/stock/build/libmongocrypt.so /trial/mongocrypt/patched/build/libmongocrypt.so "$output" "$published"
