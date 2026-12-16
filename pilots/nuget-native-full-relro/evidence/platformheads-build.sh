set -euo pipefail
. /job/evidence/build-space.sh
space_available
export PATH=/root/.local/bin:$PATH
export CMAKE_BUILD_PARALLEL_LEVEL=3
gcc --version | sed -n '1p'
ld --version | sed -n '1p'
ldd --version | sed -n '1p'
if ! command -v cmake >/dev/null; then
    mkdir -p /opt/cmake
    tar xf /job/scratch/sources/cmake-3.30.3-linux-x86_64.tar.gz --strip-components=1 -C /opt/cmake
    export PATH=/opt/cmake/bin:$PATH
fi
cmake --version | sed -n '1p'
dnf install -y --disablerepo=epel git ninja-build pkgconfig libX11-devel libXext-devel libXrandr-devel libXi-devel libXcursor-devel libXinerama-devel mesa-libGL-devel wayland-devel libxkbcommon-devel
mkdir -p /trial
cd /trial
tar xf /job/scratch/sources/raylib-6.0.tar.gz
tar xf /job/scratch/sources/imgui-1.92.9b.tar.gz
output=/job/targets/platformheads
for lane in stock patched; do
    cmake -S /job/scratch/diffengine-release/native -B "$lane" -G Ninja \
        -DCMAKE_BUILD_TYPE=Release -DOpenGL_GL_PREFERENCE=LEGACY \
        -DFETCHCONTENT_SOURCE_DIR_PLATFORMHEADS="/job/scratch/$lane/platformheads" \
        -DFETCHCONTENT_SOURCE_DIR_RAYLIB=/trial/raylib-6.0 -DFETCHCONTENT_SOURCE_DIR_IMGUI=/trial/imgui-1.92.9b \
        > "$output/$lane.configure.log" 2>&1
    wait_for_build_space
    cmake --build "$lane" --config Release --parallel 3 > "$output/$lane.build.log" 2>&1
    strip "$lane/libdiffengine_viewer.so"
    /opt/python/cp311-cp311/bin/python - "$PWD/$lane/libdiffengine_viewer.so" <<'PY'
import ctypes
import os
import sys
ctypes.CDLL(sys.argv[1], mode=os.RTLD_NOW | os.RTLD_LOCAL)
print("RTLD_NOW: loaded", sys.argv[1])
PY
    cp "$lane/libdiffengine_viewer.so" "/job/scratch/platformheads-$lane.so"
done
bash /job/evidence/elf-compare.sh /trial/stock/libdiffengine_viewer.so /trial/patched/libdiffengine_viewer.so "$output" /job/scratch/packages/diffengine/21.2.2/8c9cc59472ba-libdiffengine_viewer.so
