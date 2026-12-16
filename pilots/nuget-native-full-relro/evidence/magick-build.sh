set -euo pipefail
. /job/evidence/build-space.sh
space_available
export CMAKE_BUILD_PARALLEL_LEVEL=3
export MAKEFLAGS=-j3
export OMP_THREAD_LIMIT=3
test "$(nproc)" -le 3
output=/job/targets/magick-native
mkdir -p /trial
cd /trial
cp -r /job/scratch/stock/magick-native stock
bash stock/build/linux-x64/install.build-tools.sh > "$output/tools.log" 2>&1
gcc --version | sed -n '1p'
ld --version | sed -n '1p'
ldd --version | sed -n '1p'
cmake --version | sed -n '1p'
mkdir -p /tmp/dependencies
unzip -qo /job/scratch/sources/magick-linux-x64-static.zip -d /tmp/dependencies
cp -r /job/scratch/imagemagick-release stock/src/ImageMagick/ImageMagick
(
    cd stock/src/ImageMagick/ImageMagick
    wait_for_build_space
    bash ../../../build/shared/build.imagemagick.sh linux x64 Q16 noOpenMP
) > "$output/imagemagick.log" 2>&1
cp -r /job/scratch/patched/magick-native patched
for lane in stock patched; do
    (
        cd "$lane/src/Magick.Native"
        wait_for_build_space
        bash ../../build/shared/build.native.sh linux x64 Q16 noOpenMP
    ) > "$output/$lane.build.log" 2>&1
    library="$PWD/$lane/src/Magick.Native/Q16/libMagick.Native-Q16-x64.dll.so"
    if ! test -f "$library"; then
        library=$(find "$PWD/$lane/src/Magick.Native/Q16" -name '*Magick.Native-Q16-x64.dll.so' -print -quit)
    fi
    python3 -B /job/evidence/newrelic-load.py "$library" none NOW
    ldd -r "$library" > "$output/$lane.load.txt"
    if grep -E 'undefined symbol|not found' "$output/$lane.load.txt"; then
        exit 1
    fi
    cp "$library" "/job/scratch/magick-native-$lane.so"
done
published=/job/scratch/packages/magick.net-q16-anycpu/15.1.2/03d854c72964-Magick.Native-Q16-x64.dll.so
bash /job/evidence/elf-compare.sh /job/scratch/magick-native-stock.so /job/scratch/magick-native-patched.so "$output" "$published"
