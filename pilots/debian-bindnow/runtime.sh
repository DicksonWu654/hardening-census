#!/bin/bash
set -uo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8 TZ=UTC
trap 'apt-get clean >/dev/null 2>&1 || true' EXIT
jobs=${TRIAL_JOBS:-6}
export DEB_BUILD_OPTIONS="parallel=$jobs" MAKEFLAGS="-j$jobs" CARGO_BUILD_JOBS="$jobs" CMAKE_BUILD_PARALLEL_LEVEL="$jobs"
package=$1
arm=$2
version=$(cat /output/version)
repo=/output/$arm
source_dir=/runtime-source
status=/output/$arm-runtime.tsv

stage() {
    local name=$1
    shift
    printf '\n>>> %s\n' "$name"
    "$@"
    local rc=$?
    printf '%s\t%s\n' "$name" "$rc" >> "$status"
    return "$rc"
}

repo_setup() {
    (
        set -e
        cd "$repo"
        apt-ftparchive packages . > Packages
        gzip -n -c Packages > Packages.gz
        apt-ftparchive release . > /tmp/census-release
        mv -- /tmp/census-release Release
        printf 'deb [trusted=yes] file:%s ./\n' "$repo" > /etc/apt/sources.list.d/trial.list
        apt-get -o Dir::Etc::sourcelist=/etc/apt/sources.list.d/trial.list -o Dir::Etc::sourceparts=- \
            -o APT::Get::List-Cleanup=false update
    )
}

install_rebuilt() {
    local binary args=()
    for binary in $install; do
        args+=("$binary=$version+bindnowtrial1")
    done
    local installed
    while IFS= read -r installed; do
        if [[ " $install " != *" $installed "* ]]; then
            args+=("$installed=$version+bindnowtrial1")
        fi
    done < <(python3 -I /trial/installed-siblings.py "/output/$arm-elf.json")
    apt-get install -y --no-install-recommends "${args[@]}" $dependencies
}

prepare_source() {
    dpkg-source -x /output/source/*.dsc "$source_dir"
}

verify_installed() {
    python3 -I /trial/verify-installed.py "/output/$arm-elf.json" "$phase" $install
}

readarray -t settings < <(awk -F '\t' -v pkg="$package" '$1 == pkg {print $3; print $4}' /trial/cohort.tsv)
install=${settings[0]}
probe=${settings[1]}
dependencies=$(/bin/bash /trial/probes.sh deps "$probe")
: > "$status"
stage repo repo_setup || exit $?
stage install install_rebuilt || exit $?
phase=before
stage verified_before verify_installed || exit $?
if [[ $arm == stock && -s /output/now-elf.json ]]; then
    stage timing timeout --kill-after=15s 5m python3 -I /trial/timing.py
fi
stage probe timeout --kill-after=15s 5m /bin/bash /trial/probes.sh run "$probe" "$repo" "$package"
stage source prepare_source || exit $?
if [[ -f "$source_dir/debian/tests/control" ]] || grep -qE '^Testsuite:' "$source_dir/debian/control"; then
    if [[ -f "$source_dir/debian/tests/control" ]]; then
        cat "$source_dir/debian/tests/control"
    fi
    stage autopkgtest timeout --kill-after=30s 25m autopkgtest         --no-built-binaries --user=builder --timeout-test=600 --summary=/output/"$arm"-autopkgtest-summary         "$source_dir" -- null
else
    printf 'autopkgtest\tno-declared-tests\n' >> "$status"
fi
phase=after
stage verified_after verify_installed
