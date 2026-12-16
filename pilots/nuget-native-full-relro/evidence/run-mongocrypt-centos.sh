set -euo pipefail
. evidence/build-space.sh
while true; do
    running=$(docker ps --filter 'name=^/wave3-nuget-' --format '{{.Names}}' |
        awk '/^wave3-nuget-(magick|magick-suites|libgit2sharp|libgit2sharp-suites|diffengine-viewer)$/ {count++} END {print count+0}')
    if [ "$running" -lt 2 ]; then
        break
    fi
    sleep 12
done
wait_for_build_space
space_available
docker run --rm --pull=never --name wave3-nuget-mongocrypt-centos --cpus=3 -v "$PWD:/job"     quay.io/pypa/manylinux2014_x86_64@sha256:87d00d62fe5a878c2ac82a1b6dd025b930ff665db6204298eff11f5d13cd0c35     bash /job/evidence/mongocrypt-build.sh 1.21.1 centos7
