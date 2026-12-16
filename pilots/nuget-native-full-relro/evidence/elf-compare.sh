set -euo pipefail
stock=$1
patched=$2
output=$3
published=${4:-}
for lane in stock patched published; do
    library=${!lane}
    [ -n "$library" ] || continue
    readelf -W -h -l -d -V -p .comment "$library" > "$output/$lane.readelf.txt" 2>&1
    readelf --dyn-syms -W "$library" |
        awk '$1 ~ /^[0-9]+:$/ && $7 != "UND" && $5 ~ /^(GLOBAL|WEAK|UNIQUE)$/ && $6 ~ /^(DEFAULT|PROTECTED)$/ {print $4, $5, $6, $8, ($4 == "OBJECT" ? $3 : "")}' |
        LC_ALL=C sort -u > "$output/$lane.exports.txt"
    awk '/Version needs section/ {wanted=1} wanted' "$output/$lane.readelf.txt" |
        { grep -oE 'GLIBC_[0-9]+(\.[0-9]+)+' || true; } |
        sort -Vu > "$output/$lane.glibc.txt"
    awk '/\(NEEDED\)/ {print $NF}' "$output/$lane.readelf.txt" |
        LC_ALL=C sort -u > "$output/$lane.needed.txt"
    printf '%s: ' "$lane"
    sha256sum "$library"
    grep -E 'GNU_RELRO|BIND_NOW|Flags:.*\bNOW\b' "$output/$lane.readelf.txt" || true
    printf 'Exports: %s\n' "$(wc -l < "$output/$lane.exports.txt")"
    printf 'glibc floor: %s\n' "$(tail -1 "$output/$lane.glibc.txt")"
done
for property in exports glibc needed; do
    diff -u "$output/stock.$property.txt" "$output/patched.$property.txt" > "$output/paired.$property.diff"
    if [ -n "$published" ]; then
        diff -u "$output/published.$property.txt" "$output/patched.$property.txt" > "$output/published.$property.diff" || test "$?" -eq 1
    fi
done
grep -q GNU_RELRO "$output/patched.readelf.txt"
grep -Eq 'BIND_NOW|Flags:.*\bNOW\b' "$output/patched.readelf.txt"
