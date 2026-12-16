set -euo pipefail
. /job/evidence/build-space.sh
space_available
export DOTNET_PROCESSOR_COUNT=3
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export MSBUILDDISABLENODEREUSE=1
export NUGET_PACKAGES=/trial/nuget-packages
output=/job/targets/platformheads
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
    libgl1 libgl1-mesa-dri libx11-6 xauth xvfb > "$output/viewer-pair-tools.log" 2>&1
useradd --create-home --user-group viewer-test
install -d -o viewer-test -g viewer-test /trial /trial/nuget-packages
cp -r /job/scratch/diffengine-release /trial/diffengine
cd /trial/diffengine
renderer=src/DiffEngineViewer.Linux/runtimes/linux-x64/native/libdiffengine_viewer.so
cp /job/scratch/platformheads-stock.so "$renderer"
chown -R viewer-test:viewer-test /trial/diffengine
project=src/DiffEngineViewer.Tests/DiffEngineViewer.Tests.csproj
wait_for_build_space
runuser -u viewer-test -- dotnet build "$project" -c Release -m:3 -p:Version=21.2.2 > "$output/viewer-pair-build.log" 2>&1
library=src/DiffEngineViewer.Tests/bin/Release/net11.0/runtimes/linux-x64/native/libdiffengine_viewer.so
test -f "$library"
result=0
for lane in stock patched; do
    cp "/job/scratch/platformheads-$lane.so" "$library"
    sha256sum "$library"
    if ! runuser -u viewer-test -- dotnet test --project "$project" \
        -c Release --no-build --no-restore > "$output/viewer-$lane-tests.log" 2>&1; then
        result=1
    fi
    if ! runuser -u viewer-test -- env DIFFENGINE_VIEWER_PIXEL_TESTS=true LIBGL_ALWAYS_SOFTWARE=1 \
        xvfb-run -a --server-args="-screen 0 1920x1080x24" \
        dotnet test --project "$project" -c Release --no-build --no-restore \
        > "$output/viewer-$lane-pixels.log" 2>&1; then
        result=1
    fi
done
exit "$result"
