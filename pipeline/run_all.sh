#!/usr/bin/env bash
set -euo pipefail

case "${1:-}" in
    "") [[ $# -eq 0 ]] || exit 2; skip_sample=false ;;
    --skip-sample) [[ $# -eq 1 ]] || exit 2; skip_sample=true ;;
    -h|--help) echo "Usage: $0 [--skip-sample]"; exit 0 ;;
    *) echo "Usage: $0 [--skip-sample]" >&2; exit 2 ;;
esac

cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
root=$(pwd -P)

exec 9<.
if ! flock -n 9; then
    echo "Another census runner is active in this checkout." >&2
    exit 1
fi

export TMPDIR="${root%/*}/data/tmp"
export UV_CONCURRENT_DOWNLOADS=8

check_disk() {
    local available used
    available=$(df -B1 --output=avail "$root" | tail -n 1)
    if (( available < 50000000000 )); then
        echo "The census requires at least 50 GB free on the checkout filesystem." >&2
        return 1
    fi
    if [[ -d ../data ]]; then
        used=$(du -sb ../data | cut -f1)
        if (( used >= 40000000000 )); then
            echo "The census data directory must stay below 40 GB." >&2
            return 1
        fi
    fi
}

check_disk
if "$skip_sample"; then
    for manifest in ../data/manifests/{pypi,npm}.jsonl; do
        if [[ ! -f $manifest ]]; then
            echo "Missing manifest: $manifest" >&2
            exit 1
        fi
    done
elif [[ -e ../data/results/elf.jsonl || -e ../data/results/wheel_meta.jsonl ||
        -e ../data/results/done_pypi.txt || -e ../data/results/done_npm.txt ]]; then
    echo "Use --skip-sample to resume saved scans, or use a fresh checkout for a new sample." >&2
    exit 1
fi

mkdir -p -- "$TMPDIR"
if [[ ! -x .venv/bin/python3 ]]; then
    nice -n 10 uv --no-config venv --no-python-downloads --python 3.12 .venv
fi
nice -n 10 .venv/bin/python3 -I -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))'
nice -n 10 uv --no-config --no-cache pip install --only-binary :all: --python .venv/bin/python3 \
    -r requirements.txt packaging==26.4 matplotlib==3.10.8 \
    contourpy==1.4.0 cycler==0.12.1 fonttools==4.69.1 kiwisolver==1.5.1 \
    numpy==2.5.5 pillow==13.0.0 pyparsing==3.3.3 python-dateutil==2.9.0.post0 six==1.17.0

run_stage() {
    check_disk
    nice -n 10 .venv/bin/python3 -I -B "$@"
}

if ! "$skip_sample"; then
    run_stage pypi_sample.py
    run_stage npm_sample.py
fi

fetch_status=0
for fetcher in pypi_fetch.py npm_fetch.py; do
    check_disk
    nice -n 10 .venv/bin/python3 -I -B "$fetcher" || fetch_status=1
done
run_stage aggregate.py
run_stage charts.py
exit "$fetch_status"
