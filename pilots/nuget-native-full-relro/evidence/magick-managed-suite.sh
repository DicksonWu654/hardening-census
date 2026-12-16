set -euo pipefail
. /job/evidence/build-space.sh
space_available
export DOTNET_PROCESSOR_COUNT=3
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_ROLL_FORWARD=Major
export MSBUILDDISABLENODEREUSE=1
output=/job/targets/magick-native
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq --no-install-recommends \
    ffmpeg fontconfig libgomp1 unzip > "$output/managed-tools.log" 2>&1
tar -xzf /job/scratch/sources/dotnet-runtime-10.0.16-linux-x64.tar.gz -C /usr/share/dotnet \
    ./shared/Microsoft.NETCore.App/10.0.16
mkdir -p /tmp/gs-upstream
tar -xzf /job/scratch/sources/ghostscript-10.0.0-linux-x86_64.tgz -C /tmp/gs-upstream
install /tmp/gs-upstream/ghostscript-10.0.0-linux-x86_64/gs-1000-linux-x86_64 /usr/bin/gs
(
    cd /job/scratch/magick-fonts
    sh install.sh
)
fc-cache
mkdir -p /trial
cp -r /job/scratch/magick-net-release /trial/magick-net
cd /trial/magick-net
resources=src/Magick.Native/resources/ReleaseQ16/x64
mkdir -p "$resources"
unzip -qo /job/scratch/sources/magick-resources-Q16-x64.zip -d "$resources"
wait_for_build_space
bash build/shared/build.Magick.NET.sh x64 Q16 > "$output/managed-build.log" 2>&1
directory=tests/Magick.NET.Tests/bin/TestQ16/x64/net10.0
suite_result=0
for lane in stock patched; do
    cp "/job/scratch/magick-native-$lane.so" "$directory/Magick.Native-Q16-x64.dll.so"
    sha256sum "$directory/Magick.Native-Q16-x64.dll.so"
    if ! bash build/shared/test.Magick.NET.sh x64 Q16 > "$output/$lane.managed-tests.log" 2>&1; then
        suite_result=1
    fi
done
exit "$suite_result"
