#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
binary=$1
prefix=$2
{
  sha256sum "$binary"
  readelf -Wh "$binary" | awk '/Class:|Machine:|Type:/'
  readelf -Wl "$binary" | awk '/GNU_RELRO/ { print; found=1 } END { if (!found) print "GNU_RELRO absent" }'
  readelf -Wd "$binary" | awk '/BIND_NOW|\(FLAGS_1\).*NOW/ { print; found=1 } END { if (!found) print "BIND_NOW absent" }'
  readelf -Wd "$binary" | awk '/\(NEEDED\)|\(SONAME\)|\(RPATH\)|\(RUNPATH\)/'
  readelf -WV "$binary" | awk '/Version needs section/ { needs=1 } needs && /Name:/ { for (i=1;i<NF;i++) if ($i=="Name:" && $(i+1) ~ /^GLIBC_[0-9]/) print $(i+1) }' | sort -Vu | paste -sd ' ' -
  readelf -Wp .comment "$binary" 2>/dev/null | sed -n 's/^ *\[[^]]*\] *//p' | sort -u || true
} > "$prefix.elf.txt"
readelf -W --dyn-syms "$binary" | awk '{localentry=""; if (match($0, /\[<localentry>:[[:space:]]*[0-9]+\]/)) {localentry=substr($0,RSTART,RLENGTH); sub(/\[<localentry>:[[:space:]]*/, "", localentry); sub(/\]$/, "", localentry); sub(/\[<localentry>:[[:space:]]*[0-9]+\]/, "")}} $1 ~ /^[0-9]+:$/ && $7 != "UND" && ($5=="GLOBAL" || $5=="WEAK" || $5=="UNIQUE") && ($6=="DEFAULT" || $6=="PROTECTED") && NF>7 { print $8, $4, $5, $6, ($4=="OBJECT" || $4=="TLS" ? $3 : "-") (localentry!="" ? " localentry=" localentry : "") }' | sort -u > "$prefix.exports.txt"
readelf -W --dyn-syms "$binary" | awk '{localentry=""; if (match($0, /\[<localentry>:[[:space:]]*[0-9]+\]/)) {localentry=substr($0,RSTART,RLENGTH); sub(/\[<localentry>:[[:space:]]*/, "", localentry); sub(/\]$/, "", localentry); sub(/\[<localentry>:[[:space:]]*[0-9]+\]/, "")}} $1 ~ /^[0-9]+:$/ && $7=="UND" && NF>7 { print $8, $5, $6 (localentry!="" ? " localentry=" localentry : "") }' | sort -u > "$prefix.imports.txt"
