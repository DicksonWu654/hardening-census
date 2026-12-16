set -euo pipefail

mode=${1:?specify stock or now}
source_dir=${2:?specify the directory containing probe.c}
spec_path=/opt/rh/gcc-toolset-14/root/usr/lib/gcc/x86_64-redhat-linux/14/specs
scratch=$(mktemp -d "${TMPDIR:?}/relro-probe.XXXXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
cd "$scratch"

binding() {
    local programs dynamic relro=0 now=0
    programs=$(readelf --wide --program-headers "$1")
    dynamic=$(readelf --wide --dynamic "$1")
    if [[ "$programs" == *GNU_RELRO* ]]; then relro=1; fi
    if [[ "$dynamic" =~ \(BIND_NOW\)|\(FLAGS\).*BIND_NOW|\(FLAGS_1\).*Flags:.*[[:space:]]NOW ]]; then now=1; fi
    printf '%d %d\n' "$relro" "$now"
}

case "$mode" in
    stock)
        test ! -e "$spec_path"
        shared_expected='1 0'
        ;;
    now)
        cmp "$spec_path" "$source_dir/gcc-now.specs"
        sha256sum "$spec_path"
        shared_expected='1 1'
        ;;
    *) exit 2 ;;
esac

for driver in gcc g++; do
    compiler=$(command -v "$driver")
    libgcc=$("$driver" -print-libgcc-file-name)
    test "$compiler" = "/opt/rh/gcc-toolset-14/root/usr/bin/$driver"
    test "$(realpath -m "$(dirname "$libgcc")/specs")" = "$spec_path"
    printf '\n%s %s\n' "$compiler" "$libgcc"
    "$driver" --version
    "$driver" -print-prog-name=ld
    "$driver" -fPIC -shared "$source_dir/probe.c" -o "$driver-default.so"
    "$driver" -fPIC -shared "$source_dir/probe.c" -Wl,-z,lazy -o "$driver-lazy.so"
    "$driver" "$source_dir/probe.c" -o "$driver-executable"
    test "$(binding "$driver-default.so")" = "$shared_expected"
    test "$(binding "$driver-lazy.so")" = '1 0'
    for file in "$driver-default.so" "$driver-lazy.so" "$driver-executable"; do
        printf 'PT_GNU_RELRO BIND_NOW %s %s\n' "$(binding "$file")" "$file"
        sha256sum "$file"
        readelf -Whld "$file"
    done
    "$driver" -fPIC -shared "$source_dir/probe.c" -Wl,-z,lazy -o "$driver-lazy.so" '-###'
    "$driver" "$source_dir/probe.c" -o "$driver-executable" '-###'
done
