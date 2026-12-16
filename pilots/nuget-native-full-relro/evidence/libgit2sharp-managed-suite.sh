set -euo pipefail
. /job/evidence/build-space.sh
space_available
export DOTNET_PROCESSOR_COUNT=3
export DOTNET_CLI_TELEMETRY_OPTOUT=1
export DOTNET_ROLL_FORWARD=Major
export MSBUILDDISABLENODEREUSE=1
export NUGET_PACKAGES=/trial/nuget-packages
output=/job/targets/libgit2sharp-nativebinaries
runtime_version=$(cat /job/scratch/sources/dotnet8-runtime.version)
tar -xzf "/job/scratch/sources/dotnet-runtime-$runtime_version-linux-x64.tar.gz" -C /usr/share/dotnet "./shared/Microsoft.NETCore.App/$runtime_version"
dotnet --list-runtimes
useradd --create-home --user-group libgit-test
install -d -o libgit-test -g libgit-test /trial /trial/nuget-packages
cp -r /job/scratch/libgit2sharp-managed /trial/libgit2sharp
cd /trial/libgit2sharp
chown -R libgit-test:libgit-test /trial/libgit2sharp
project=LibGit2Sharp.Tests/LibGit2Sharp.Tests.csproj
wait_for_build_space
runuser -u libgit-test -- dotnet build "$project" -c Release -f net8.0 -p:TargetFrameworks=net8.0 -m:3 > "$output/managed-build.log" 2>&1
library=$(find artifacts/bin/LibGit2Sharp.Tests/release_net8.0 -path '*/linux-x64/native/libgit2-5853918.so' -print -quit)
test -n "$library"
result=0
for lane in stock patched; do
    cp "/job/scratch/libgit2sharp-$lane.so" "$library"
    sha256sum "$library"
    if ! runuser -u libgit-test -- dotnet test "$project" -c Release -f net8.0 -p:TargetFrameworks=net8.0 --no-build --no-restore 2>&1 |
        sed -E 's#(https?://[^:/[:space:]]+:)[^@/[:space:]]+@#\1[redacted]@#g' > "$output/$lane.managed-tests.log"; then
        result=1
    fi
done
exit "$result"
