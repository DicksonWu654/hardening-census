set -euo pipefail
root=$PWD
mkdir -p scratch/stock scratch/patched scratch/sources scratch/packages

checkout() {
    local repo=$1 destination=$2 pin=$3
    git init -q "$destination"
    git -C "$destination" fetch -q --depth=1 "$repo" "$pin"
    git -C "$destination" switch -q --detach FETCH_HEAD
}

lane_pair() {
    local name=$1 repo=$2 pin=$3 target=$4
    checkout "$repo" "scratch/stock/$name" "$pin"
    cp -r "scratch/stock/$name" "scratch/patched/$name"
    git -C "scratch/patched/$name" apply "$root/targets/$target/patch.diff"
}

source_archive() {
    curl -fsSL --retry 2 "$1" -o "scratch/sources/$2"
}

lane_pair mongocrypt-nuget https://github.com/mongodb/libmongocrypt.git 6fe12068618d098f842b8acce3bdef0dca3b6f52 libmongocrypt
lane_pair mongocrypt-legacy https://github.com/mongodb/libmongocrypt.git 9a88ac5698e8e3ffcd6580b98c247f0126f26c40 libmongocrypt
lane_pair platformheads https://github.com/SimonCropp/PlatformHeads.git 5628733f40165b1b09b50435fb26a39ebfb1dbd7 platformheads
lane_pair magick-native https://github.com/dlemstra/Magick.Native.git 98779fb8702a8e7d34bb9da1b9b5e97166 magick-native
lane_pair libgit2sharp https://github.com/libgit2/libgit2sharp.nativebinaries.git 2b95030f15e55dfe70e9fdbb2b3d304a5c95ad23 libgit2sharp-nativebinaries
mkdir -p scratch/dfp-check
tar -xJf scratch/stock/mongocrypt-nuget/third-party/IntelRDFPMathLib20U2.tar.xz --strip-components=1 -C scratch/dfp-check
for patch in "$root"/scratch/stock/mongocrypt-nuget/etc/mongo-inteldfp-{s390x,MONGOCRYPT-571,libmongocrypt-pr-625,alpine-arm-fix}.patch; do
    git -C scratch/dfp-check apply --ignore-whitespace -p4 "$patch"
done
checkout https://github.com/libgit2/libgit2.git scratch/stock/libgit2sharp/libgit2 5853918c4c6a7b12f8becf4bd11ff4362ebb9020
cp -r scratch/stock/libgit2sharp/libgit2/. scratch/patched/libgit2sharp/libgit2/
checkout https://github.com/VerifyTests/DiffEngine.git scratch/diffengine-release 3b7896db6d7198b4f9b99ff45380c416c643233f
checkout https://github.com/dlemstra/Magick.NET.git scratch/magick-net-release 6ae4bd45160b9de0b6e16f7f7a30602ab452b817
checkout https://github.com/ImageMagick/ImageMagick.git scratch/imagemagick-release 7f2697b5372ddd9ee47a8ee9ddedfa996090b07f
git -C scratch/imagemagick-release config core.abbrev 9
checkout https://github.com/ImageMagick/msttcorefonts.git scratch/magick-fonts 36108b2946d1e417104ae93f4a3edca8580cc6c0
checkout https://github.com/libgit2/libgit2sharp.git scratch/libgit2sharp-managed eaa698d078941fd5e3cc82b59b885cd35d8cc0f8

source_archive https://codeload.github.com/mongodb/mongo-c-driver/tar.gz/refs/tags/1.27.1 mongo-c-driver-1.27.1.tar.gz
source_archive https://codeload.github.com/mongodb/mongo-c-driver/tar.gz/refs/tags/2.5.6 mongo-c-driver-2.5.6.tar.gz
source_archive https://github.com/Kitware/CMake/releases/download/v3.30.3/cmake-3.30.3-linux-x86_64.tar.gz cmake-3.30.3-linux-x86_64.tar.gz
source_archive https://codeload.github.com/raysan5/raylib/tar.gz/refs/tags/6.0 raylib-6.0.tar.gz
source_archive https://codeload.github.com/ocornut/imgui/tar.gz/refs/tags/v1.92.9b imgui-1.92.9b.tar.gz
source_archive https://codeload.github.com/ImageMagick/ImageMagick/tar.gz/7f2697b5372ddd9ee47a8ee9ddedfa996090b07f ImageMagick-7f2697b.tar.gz
source_archive https://github.com/ImageMagick/Dependencies/releases/download/2026.12.05.2320/linux-x64-static.zip magick-linux-x64-static.zip
source_archive https://github.com/dlemstra/Magick.Native/releases/download/2026.1207.1204/resources-Q16-x64.zip magick-resources-Q16-x64.zip
source_archive https://github.com/dlemstra/Magick.NET.BuildDependencies/releases/download/build-binaries-2025-08-30/ghostscript-10.0.0-linux-x86_64.tgz ghostscript-10.0.0-linux-x86_64.tgz
source_archive https://builds.dotnet.microsoft.com/dotnet/Runtime/10.0.16/dotnet-runtime-10.0.16-linux-x64.tar.gz dotnet-runtime-10.0.16-linux-x64.tar.gz
sha256sum -c evidence/build-inputs-sha256.txt
while IFS="$(printf '\t')" read -r runtime_version runtime_url runtime_hash; do
    runtime_archive="dotnet-runtime-$runtime_version-linux-x64.tar.gz"
    source_archive "$runtime_url" "$runtime_archive"
    printf '%s  %s\n' "$runtime_hash" "scratch/sources/$runtime_archive" | sha512sum -c
    printf '%s\n' "$runtime_version" > scratch/sources/dotnet8-runtime.version
done < evidence/dotnet8-runtime.tsv

python3 -I evidence/package-elves.py scratch/packages \
    MongoDB.Libmongocrypt@1.12.0 MongoDB.Driver.Encryption@3.14.1 DiffEngine@21.2.2 \
    Magick.NET-Q16-AnyCPU@15.1.2 LibGit2Sharp.NativeBinaries@2.0.324 NewRelic.Agent@10.59.0
