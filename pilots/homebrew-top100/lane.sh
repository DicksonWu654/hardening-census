#!/bin/bash
set -uo pipefail
export LC_ALL=C.UTF-8
export HOMEBREW_NO_AUTO_UPDATE=1 HOMEBREW_NO_ANALYTICS=1 HOMEBREW_NO_INSTALL_FROM_API=1
export HOMEBREW_NO_INSTALL_CLEANUP=1 HOMEBREW_NO_INSTALLED_DEPENDENTS_CHECK=1 HOMEBREW_NO_ENV_HINTS=1
export HOMEBREW_CURL_RETRIES=3 HOMEBREW_DOWNLOAD_CONCURRENCY=2
export NPM_CONFIG_AUDIT=false NPM_CONFIG_FUND=false

stock=2c01a698fbf5bfb7b5bca2c510ebf179097263fb
patched=218654aac4988ff71a188f65fa060cd8844b52e6
core_pin=ecf7e9edd12b39eb25fbde38c53cd0073f0331a9
core="$HOMEBREW_REPOSITORY/Library/Taps/homebrew/homebrew-core"
operation=$1
name=$2

event() {
  printf '@@%s\n' "$*"
}

stage() {
  local label=$1
  local code
  shift
  event "start $label $(date -u +%FT%TZ)"
  case $label in
    build|test|linkage)
      "$@" 2>&1 | tee "/study-work/$label.output"
      code=${PIPESTATUS[0]}
      ;;
    *)
      "$@"
      code=$?
      ;;
  esac
  event "end $label $code $(date -u +%FT%TZ)"
  return "$code"
}

identity() {
  local expected_brew=$1 actual_brew actual_core
  actual_brew=$(git -C "$HOMEBREW_REPOSITORY" rev-parse HEAD) || return
  actual_core=$(git -c "safe.directory=$core" -C "$core" rev-parse HEAD) || return
  event "pins $actual_brew $actual_core"
  [[ $actual_brew == "$expected_brew" && $actual_core == "$core_pin" ]] || return 1
  git -C "$HOMEBREW_REPOSITORY" diff --quiet HEAD -- || return
  test -z "$(find "$HOMEBREW_CELLAR" -mindepth 1 -maxdepth 1 -print -quit)"
}

prepare() {
  if [[ -d /study-home-seed ]]; then
    cp -a --no-preserve=ownership /study-home-seed/.linuxbrew "$HOME/" || return
    mkdir -p "${core%/*}" || return
    cp -a --no-preserve=ownership /study-core-seed "$core" || return
  fi
  git config --global --add safe.directory "$core" || return
  mkdir -p "$HOMEBREW_CACHE" "$HOMEBREW_TEMP" "$TMPDIR"
}

checkout_patched() {
  git -C "$HOMEBREW_REPOSITORY" -c gc.auto=0 fetch --no-tags /study-patch.bundle refs/heads/candidate || return
  git -C "$HOMEBREW_REPOSITORY" checkout --detach "$patched"
}

seed_cache() {
  local item
  for item in /seed/*; do
    [[ -e $item ]] || continue
    if [[ ${item##*/} == downloads ]]; then
      cp -as "$item" "$HOMEBREW_CACHE/downloads" || return
    else
      cp -a --no-preserve=ownership "$item" "$HOMEBREW_CACHE/" || return
    fi
  done
}

scan_keg() {
  local rack="$HOMEBREW_CELLAR/$name"
  local file header magic relro
  [[ -d $rack ]] || return 1
  while IFS= read -r -d '' file; do
    IFS= read -r -N 4 magic < "$file" || continue
    [[ $magic == $'\177ELF' ]] || continue
    if ! header=$(readelf -W -h -l -d "$file" 2>&1); then
      printf '%s\n' "$header"
      event "scan_error ${file#"$rack"/}"
      continue
    fi
    [[ $header == *"DYN (Shared object file)"* || $header == *"DYN (Position-Independent Executable file)"* ]] || continue
    [[ $header == *"(NULL)"* && ! $header =~ \(FLAGS_1\).*flags:.*\ PIE ]] || continue
    if [[ $header == *" INTERP "* && $header != *"(SONAME)"* ]]; then
      continue
    fi
    relro=none
    if [[ $header == *GNU_RELRO* ]]; then
      relro=partial
      if [[ $header =~ \(FLAGS\).*BIND_NOW || $header == *"(BIND_NOW)"* || $header =~ \(FLAGS_1\).*flags:.*\ NOW ]]; then
        relro=full
      fi
    fi
    printf '@@dso %s\t%s\n' "$relro" "${file#"$rack"/}"
  done < <(find "$rack" -type f -print0 | sort -z)
}

receipts() {
  local receipt
  while IFS= read -r -d '' receipt; do
    printf '@@receipt %s\t' "${receipt#"$HOMEBREW_CELLAR"/}"
    tr -d '\n' < "$receipt"
    printf '\n'
  done < <(find "$HOMEBREW_CELLAR" -mindepth 3 -maxdepth 3 -name INSTALL_RECEIPT.json -print0 | sort -z)
}

formula_logs() {
  local logdir="$HOMEBREW_LOGS/$name" file
  [[ -d $logdir ]] || return 0
  while IFS= read -r -d '' file; do
    printf '\n@@formula_log %s\n' "${file#"$logdir"/}"
    cat -- "$file"
  done < <(find "$logdir" -maxdepth 2 -type f -print0 | sort -z)
}

loader_evidence() {
  local symbol file header matches
  local -a files
  mapfile -t files < <(find /study-work -maxdepth 1 -name '*.output' -type f)
  [[ ${#files[@]} -gt 0 ]] || return 0
  while IFS= read -r symbol; do
    event "loader_symbol $symbol"
    while IFS= read -r -d '' file; do
      IFS= read -r -N 4 header < "$file" || continue
      [[ $header == $'\177ELF' ]] || continue
      matches=$(readelf -W --dyn-syms --relocs "$file" 2>/dev/null | grep -Fw -- "$symbol" | head -n 20)
      [[ -n $matches ]] || continue
      printf '%s\n%s\n' "$file" "$matches"
      readelf -W -d "$file" 2>/dev/null | grep -E 'NEEDED|SONAME|RPATH|RUNPATH|FLAGS|BIND_NOW'
    done < <(find "$HOMEBREW_CELLAR" "$HOMEBREW_PREFIX/var/homebrew/tmp/.cellar" -type f -print0 2>/dev/null)
  done < <(grep -hoE 'undefined symbol: [a-zA-Z_][a-zA-Z0-9_.$@]*' "${files[@]}" | cut -d' ' -f3 | sort -u | head -n 8)
}

stage prepare prepare || exit "$?"
if [[ $operation == fetch ]]; then
  stage setup identity "$stock" || exit "$?"
  stage fetch brew fetch --formula --retry --deps --test --build-from-source "$name"
  exit "$?"
fi

expected=$stock
if [[ $operation == patched ]]; then
  stage checkout checkout_patched || exit "$?"
  expected=$patched
fi
stage setup identity "$expected" || exit "$?"
if [[ -d /seed ]]; then
  stage seed seed_cache || exit "$?"
fi
build_code=0
test_code=0
link_code=0
stage build brew install --formula --build-from-source --include-test --verbose "$name" || build_code=$?
if (( build_code == 0 )); then
  stage receipts receipts
  stage scan scan_keg
  stage test brew test --verbose "$name" || test_code=$?
  stage linkage brew linkage --test "$name" || link_code=$?
fi
formula_logs
if (( build_code || test_code || link_code )); then
  loader_evidence
fi
event "done $(date -u +%FT%TZ)"
