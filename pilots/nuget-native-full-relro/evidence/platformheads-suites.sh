set -euo pipefail
. /job/evidence/build-space.sh
space_available
export DOTNET_PROCESSOR_COUNT=3
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export CMAKE_BUILD_PARALLEL_LEVEL=3
export MAKEFLAGS=-j3
export MSBUILDDISABLENODEREUSE=1
output=/job/targets/platformheads
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
    dbus libgl1 libgl1-mesa-dri libx11-6 xauth xvfb > "$output/managed-tools.log" 2>&1
mkdir -p /trial
cd /trial
cp -r /job/scratch/patched/platformheads platformheads
cp -r /job/scratch/diffengine-release diffengine
cd platformheads
wait_for_build_space
dotnet build src/PlatformHeads.slnx -c Release-NotWindows -m:3 -p:Version=0.18.1 > "$output/platformheads-managed-build.log" 2>&1
dotnet test --solution src/PlatformHeads.slnx -c Release-NotWindows --no-build --no-restore > "$output/platformheads-tests.log" 2>&1
cd /trial/diffengine
renderer=src/DiffEngineViewer.Linux/runtimes/linux-x64/native/libdiffengine_viewer.so
for lane in stock patched; do
    cp "/job/scratch/platformheads-$lane.so" "$renderer"
    sha256sum "$renderer"
    wait_for_build_space
    dotnet build src/DiffEngine.slnx -c Release-NotWindows -m:3 -p:Version=21.2.2 > "$output/diffengine-$lane-managed-build.log" 2>&1
    dotnet test --solution src/DiffEngine.slnx -c Release-NotWindows --no-build --no-restore > "$output/diffengine-$lane-tests.log" 2>&1
    DIFFENGINE_VIEWER_PIXEL_TESTS=true LIBGL_ALWAYS_SOFTWARE=1 \
        xvfb-run -a --server-args="-screen 0 1920x1080x24" \
        dotnet test src/DiffEngineViewer.Tests/DiffEngineViewer.Tests.csproj \
            -c Release --no-build --no-restore > "$output/diffengine-$lane-pixels.log" 2>&1
done
