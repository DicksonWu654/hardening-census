set -euo pipefail
image=$1
archive=$(realpath -e -- "$2")
baseline=${3:-}
[[ -f "$archive" ]]
case "$archive" in
  *.whl|*.tgz|*.tar.gz|*.tar) ;;
  *) exit 2 ;;
esac
[[ "$(id -u)" != 0 ]]
out=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/census-scan.XXXXXXXX")
archive_mount="/input/${archive##*/}"
scan=(docker run --rm --init --network none --read-only --cap-drop ALL
      --security-opt no-new-privileges --pids-limit 32 --cpus 2 --memory 2g --memory-swap 2g
      --user "$(id -u):$(id -g)" --mount "type=bind,src=$out,dst=/output")
timeout --kill-after=10s 180s "${scan[@]}" --mount "type=bind,src=$archive,dst=$archive_mount,readonly" \
  "$image" scan "$archive_mount" --json /output/report.json
printf '%s\n' "$out/report.json"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
  printf 'report=%s\n' "$out/report.json" >> "$GITHUB_OUTPUT"
fi
if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
  jq -r '["### Native hardening advisory",
          "Archive SHA-256: `" + .archive.sha256 + "`",
          "\(.coverage.parsed_slices)/\(.coverage.architecture_slices) native slices parsed",
          "\(.coverage.unclassified_members) unclassified members",
          "\(.coverage.skipped_members) skipped links or special entries",
          "\([.members[].slices[].observations.full_relro.state | select(. == \"absent\")] | length) ELF slices without full RELRO",
          "\([.members[].slices[].observations.stack_canary.state | select(. == \"absent\")] | length) slices without a canary marker",
          ""][]' \
    "$out/report.json" >> "$GITHUB_STEP_SUMMARY"
fi
if [[ -n "$baseline" ]]; then
  baseline=$(realpath -e -- "$baseline")
  [[ -f "$baseline" ]]
  timeout --kill-after=10s 180s "${scan[@]}" --mount "type=bind,src=$baseline,dst=/baseline.json,readonly" \
    "$image" diff /baseline.json /output/report.json --json /output/diff.json
  if [[ -n "${GITHUB_OUTPUT:-}" ]]; then
    printf 'comparison=%s\n' "$out/diff.json" >> "$GITHUB_OUTPUT"
  fi
  if [[ -n "${GITHUB_STEP_SUMMARY:-}" ]]; then
    jq -r '"Compared with `\(.old_archive.sha256)`",
           "\(.new_gaps | length) new gaps, \(.improvements | length) improvements",
           "\(.added_members | length) added native members, \(.removed_members | length) removed native members", ""' \
      "$out/diff.json" >> "$GITHUB_STEP_SUMMARY"
  fi
fi
