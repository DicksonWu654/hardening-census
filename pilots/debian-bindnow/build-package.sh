#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8
export TZ=UTC
root=/build
source=/build/source
vendor=/usr/share/perl5/Dpkg/Vendor/Debian.pm
jobs=${TRIAL_JOBS:-6}
action=$1
shift
case "$action" in
    prepare)
        package=$1
        mkdir -p "$source" "$root/target"
        cd "$source"
        apt-cache showsrc "$package" | grep-dctrl -s Version -n -X -F Package "$package" > /build/versions
        version=
        while IFS= read -r candidate; do
            if [[ -z $version ]] || dpkg --compare-versions "$candidate" gt "$version"; then
                version=$candidate
            fi
        done < /build/versions
        test -n "$version"
        printf '%s\n' "$version" > /output/version
        apt-get source --only-source --download-only "$package=$version"
        sha256sum ./*
        mkdir -m 777 /output/source
        cp -- ./* /output/source/
        cp -- "$vendor" /build/vendor-stock
        apt-get build-dep --only-source -y --no-install-recommends "$package=$version"
        apt-get clean
        cc -O2 -Wall -Wextra -Wl,-z,relro,-z,now /trial/dlopen.c -o /output/dlopen
        dpkg-query -W -f='${binary:Package}\t${Version}\n'
        ;;
    build)
        arm=$1
        mkdir -m 777 "/output/$arm"
        install -o builder -g builder -d "$root/target"
        cd "$root/target"
        trap 'find "$root/target" -mindepth 1 -maxdepth 1 -exec rm -r -- {} +' EXIT
        cp -- /build/vendor-stock "$vendor"
        if [[ $arm == now ]]; then
            test "$(grep -Ec '^[[:space:]]*bindnow => 0,$' "$vendor")" -eq 1
            sed -i 's/\(bindnow => \)0,/\11,/' "$vendor"
            diff -u /build/vendor-stock "$vendor" || test "$?" -eq 1
        fi
        sha256sum "$vendor"
        env -u DEB_BUILD_OPTIONS -u DEB_BUILD_MAINT_OPTIONS dpkg-buildflags --query
        DEB_BUILD_MAINT_OPTIONS=hardening=-bindnow dpkg-buildflags --get LDFLAGS
        DEB_BUILD_MAINT_OPTIONS=hardening=-relro dpkg-buildflags --get LDFLAGS
        runuser -u builder -- dpkg-source -x "$source"/*.dsc work
        cd work
        cp -- debian/changelog /build/changelog
        version=$(dpkg-parsechangelog -SVersion)
        package=$(dpkg-parsechangelog -SSource)
        if [[ $package == libxml2 ]]; then jobs=1; fi
        stamp=$(dpkg-parsechangelog -SDate)
        printf '%s (%s+bindnowtrial1) unstable; urgency=medium\n\n  * Prepare a paired local rebuild.\n\n -- Dickson <dickson.wu654@gmail.com>  %s\n\n' \
            "$package" "$version" "$stamp" > debian/changelog
        cat /build/changelog >> debian/changelog
        options="parallel=$jobs"
        if [[ ${TRIAL_GST_RUNTIME_ONLY:-0} == 1 && $package == gst-plugins-good1.0 ]]; then
            options+=" nocheck"
            printf 'Packaging both arms for supplemental installed-runtime checks after the ordinary build attempts\n'
        fi
        rc=0
        timeout --kill-after=30s 45m runuser -u builder -- env -u DEB_BUILD_MAINT_OPTIONS \
            DEB_BUILD_OPTIONS="$options" DH_VERBOSE=1 MAKEFLAGS="-j$jobs" CARGO_BUILD_JOBS="$jobs" CMAKE_BUILD_PARALLEL_LEVEL="$jobs" \
            dpkg-buildpackage -b -us -uc "-j$jobs" || rc=$?
        if [[ $package == gst-plugins-good1.0 && -f obj-x86_64-linux-gnu/meson-info/intro-tests.json && $rc != 124 && ${TRIAL_GST_RUNTIME_ONLY:-0} != 1 ]]; then
            printf '\n>>> Repeating elements_splitmuxsink with the same build\n'
            set +e
            timeout --kill-after=15s 5m runuser -u builder -- meson test \
                -C obj-x86_64-linux-gnu --no-rebuild --num-processes 1 --repeat 30 --print-errorlogs elements_splitmuxsink
            repeat_rc=$?
            set -e
            printf 'Repeated elements_splitmuxsink exit status: %s\n' "$repeat_rc"
        fi
        if (( rc != 0 )); then exit "$rc"; fi
        cd ..
        python3 -I /trial/scan.py "/output/$arm-elf.json" ./*.deb ./*.udeb
        for receipt in ./*.buildinfo ./*.changes; do
            cp -- "$receipt" "/output/$arm/"
        done
        shopt -s nullglob
        mv -- ./*.deb ./*.udeb "/output/$arm/"
        chmod -R a+rX "/output/$arm"
        ;;
    *)
        exit 2
        ;;
esac
