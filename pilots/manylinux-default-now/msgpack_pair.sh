set -euo pipefail

root=$(pwd -P)
export TMPDIR="$root/tmp"
export CIBW_CACHE_PATH="$TMPDIR/cibw-cache"
export CIBW_BUILD=cp313-manylinux_x86_64
export CIBW_ARCHS=x86_64
export CIBW_CONTAINER_ENGINE='docker; disable-host-mount: true; create_args: --cpus=4 --label=org.hardening-census.trial=manylinux-relro'
export CIBW_BEFORE_BUILD='python -m pip install -r {project}/requirements.txt && make -C {project} cython'
export CIBW_TEST_REQUIRES=pytest
export CIBW_TEST_COMMAND='pytest {package}/test'
export CIBW_SKIP='cp38-* cp39-* cp310-win_arm64'
export CIBW_ENVIRONMENT='CMAKE_BUILD_PARALLEL_LEVEL=4 CARGO_BUILD_JOBS=4 MAKEFLAGS=-j4 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1'
stock='quay.io/pypa/manylinux_2_28_x86_64@sha256:a68affc83eb85ea2d53c3ae9a72166148da53633b0a0e78b09b4ada08d958f5e'
now='manylinux-relro-trial:20261216-a68affc83eb8'

for variant in stock now; do
    python3.12 -IB "$root/host_gate.py" --watch-seconds 1800 >> "$root/logs/build-gate.jsonl"
    export CIBW_MANYLINUX_X86_64_IMAGE="${!variant}"
    export TRIAL_CAPTURE="$TMPDIR/msgpack-$variant"
    mkdir -p "$TRIAL_CAPTURE"
    (
        cd "$TMPDIR/msgpack"
        nice -n 10 timeout 1800 "$TMPDIR/runner/bin/python" -IB "$root/cibw_capture.py" --platform linux --output-dir "$TRIAL_CAPTURE/wheelhouse"
    ) > "$root/logs/msgpack-$variant.log" 2>&1 || printf 'cibuildwheel exit %d\n' "$?" >> "$root/logs/msgpack-$variant.log"
    chown -R "$(id -u):$(id -g)" "$TRIAL_CAPTURE" 2>/dev/null || true
done
