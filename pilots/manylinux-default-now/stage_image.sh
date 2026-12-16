set -euo pipefail

root=$(pwd -P)
export TMPDIR="$root/tmp"
stock='quay.io/pypa/manylinux_2_28_x86_64@sha256:a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e'
now='manylinux-relro-trial:20261216-a68affc83eb8'
stage='manylinux-trial-specs-stage-20261216'
spec_path='/opt/rh/gcc-toolset-14/root/usr/lib/gcc/x86_64-redhat-linux/14/specs'

gate() {
    python3.12 -IB host_gate.py --watch-seconds 1800 >> logs/build-gate.jsonl
}

probe() {
    local variant=$1 image=$2
    gate
    docker run --rm --name "manylinux-trial-$variant-probe" --platform linux/amd64 --cpus=1 --network=none \
        --label org.hardening-census.trial=manylinux-relro --env TMPDIR=/scratch \
        --mount "type=bind,source=$root,target=/evidence,readonly" \
        --mount "type=bind,source=$TMPDIR,target=/scratch" \
        "$image" bash /evidence/probe.sh "$variant" /evidence > "logs/probe-$variant.log" 2>&1
}

probe stock "$stock"
gate
docker run --name "$stage" --platform linux/amd64 --pull=never --cpus=1 --network=none "$stock"
trap 'docker rm "$stage" >/dev/null 2>&1 || true' EXIT
docker cp gcc-now.specs "$stage:$spec_path"
{
    docker diff "$stage"
    docker commit "$stage" "$now"
} > logs/test-image.log
docker rm "$stage"
trap - EXIT
probe now "$now"
docker image inspect "$stock" "$now" > logs/image-inspect.json
