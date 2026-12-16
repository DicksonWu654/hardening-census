set -euo pipefail

stock_dir=$1
now_dir=$2
module=$3
shift 3
prepare_dir=$(mktemp -d)
trap 'python3 -I -c "import shutil,sys; shutil.rmtree(sys.argv[1])" "$prepare_dir"' EXIT
cd "$prepare_dir"

python_bin=/opt/python/cp313-cp313/bin/python
stock_wheels=("$stock_dir"/*.whl)
now_wheels=("$now_dir"/*.whl)
test "${#stock_wheels[@]}" -eq 1
test "${#now_wheels[@]}" -eq 1
"$python_bin" -Im venv stock
"$python_bin" -Im venv now
stock/bin/python -Im pip install --no-compile --only-binary=:all: "${stock_wheels[0]}" "$@" > install-stock.log 2>&1 || {
    cat install-stock.log >&2
    exit 1
}
stock/bin/python -Im pip list --format=freeze |
    awk -v project="$(basename "${stock_wheels[0]}" | cut -d- -f1)" '
        BEGIN {gsub(/[-_.]+/, "-", project); project=tolower(project)}
        {name=$0; sub(/==.*/, "", name); gsub(/[-_.]+/, "-", name); if(tolower(name)!=project) print}
    ' > constraints.txt
now/bin/python -Im pip install --no-compile --only-binary=:all: -c constraints.txt "${now_wheels[0]}" "$@" > install-now.log 2>&1 || {
    cat install-now.log >&2
    exit 1
}
now/bin/python -Im pip list --format=freeze |
    awk -v project="$(basename "${now_wheels[0]}" | cut -d- -f1)" '
        BEGIN {gsub(/[-_.]+/, "-", project); project=tolower(project)}
        {name=$0; sub(/==.*/, "", name); gsub(/[-_.]+/, "-", name); if(tolower(name)!=project) print}
    ' > constraints-now.txt
diff -u constraints.txt constraints-now.txt >&2
cat constraints.txt >&2
"$python_bin" -IB /trial/measure_import.py stock/bin/python now/bin/python "$module" --cwd "$prepare_dir"
if [[ -n ${TRIAL_WEBSOCKETS_SOURCE:-} ]]; then
    for attempt in {1..30}; do
        for variant in stock now; do
            printf '\nwebsockets reconnect %s %s\n' "$attempt" "$variant" >&2
            "$variant/bin/python" -IB -c '
import sys
import unittest
sys.path.insert(0, sys.argv[1])
unittest.main(module=None, argv=["unittest", "tests.sync.test_client.ClientTests.test_reconnect"])
' "$TRIAL_WEBSOCKETS_SOURCE" >&2 || printf 'websockets reconnect failed %s %s\n' "$attempt" "$variant" >&2
        done
    done
fi
