#!/bin/bash
set -euo pipefail
for package in "$@"; do
    status="logs/$package/status.json"
    if [[ -f $status ]]; then
        count=1
        while [[ -f "logs/$package/attempt-$count-status.json" ]]; do
            count=$((count+1))
        done
        mv -- "$status" "logs/$package/attempt-$count-status.json"
    fi
done
exec python3 -I run.py --lanes 1 --tree-limit-gib 7 --wait-minutes 10 "$@"
