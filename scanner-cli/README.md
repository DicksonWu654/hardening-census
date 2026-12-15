# census-scan

`census-scan` records native hardening evidence from final Python wheels and npm tarballs. It reads local files offline and identifies ELF, PE and Mach-O members by magic. The MIT-licensed package is based on the hardening census parser. See [EVIDENCE.md](EVIDENCE.md) for the validation results and release controls.

## Install and run

Install the scanner itself with Python 3.12.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python3 -I -m pip install .
python3 -I -m census_scan scan dist/package.whl --json report.json
python3 -I -m census_scan diff baseline.json report.json
```

The installed entry point is `census-scan scan <archive> --json <report>` and `census-scan diff <old.json> <new.json>`. Use the isolated module form above when scanning. `diff` writes JSON to stdout unless you pass `--json path`. A completed report exits 0 even when it records missing markers or per-member errors. A command or archive-level failure exits 2. Reports are written atomically.

For a downloaded npm release tarball referenced by an install script, supply the downloaded local file separately from the registry tarball. The origin is caller-supplied provenance. Neither command resolves package dependencies or contacts the network.

```sh
python3 -I -m census_scan scan ./release-asset.tar.gz --json asset.json \
  --origin-kind external-npm \
  --origin 'https://example.org/releases/download/v1.2.3/prebuild.tar.gz'
```

## Read the report

[JSON Schema v1](report.schema.json) describes the archive SHA-256 and the native inventory. Within that archive, a result is identified by member path, SHA-256 of the full uncompressed member, and architecture. Mach-O keys include the CPU subtype and each slice carries its offset and length. If the parser cannot recover a slice architecture, the report uses `unknown` and its ordinal. The scanner revision hashes the installed Python sources. The report also records the source census commit and parser dependency versions.

The archive target uses wheel filename tags or selected fields from npm’s `package.json`. The slice target uses binary headers and, for ELF, a libc hint from the interpreter and needed libraries. Producer-role evidence records hints such as a `PyInit_` export, a `.node` path or a wheel library directory. These hints leave producer ownership and build provenance unresolved.

Each slice has its format-specific `raw` fields and evidence-backed `observations`. Observations describe markers and applicability. Release policy belongs to the caller.

| State | Meaning |
| --- | --- |
| `present` | The scanner found the marker. |
| `absent` | The check applies and the scanner found no marker. |
| `inapplicable` | The format, target or binary role falls outside the check’s applicability. |
| `unknown` | The available evidence cannot answer the check. |
| `parse-error` | The binary parser failed for this slice. See its `analysis_errors`. |

ELF checks include the RELRO segment, full RELRO and immediate binding. Full RELRO follows the census convention of a GNU RELRO segment plus a NOW marker on a dynamic image. Stack NX is unknown when the GNU stack header is missing. PIE applies to executable images. Stack-canary and FORTIFY checks report symbol/import evidence. The FORTIFY observation uses glibc linkage and the census import heuristic. Static linkage, inlining and stripping can hide markers. IBT and SHSTK are x86 GNU properties. Stack-clash probes and automatic variable initialization are unknown. PE checks read image and load-config metadata. Mach-O checks report load commands, imports and CPU subtype. Reports describe static evidence. Runtime enforcement, signature validation and ABI compatibility require separate checks.

`diff` pairs native slices by normalized path, format and architecture. The two member hashes remain in each reported feature change. A known applicable `present` → `absent` transition is a new gap, and `absent` → `present` is an improvement. Other transitions affect coverage. Added and removed native paths and slices have their own entries. Renamed paths show up as removal and addition. Compare like-for-like targets and pin the baseline archive and scanner revision. `scanner_changed` indicates a revision or dependency difference.

The scanner never extracts archive paths to disk. It skips links and special entries, rejects unsafe and duplicate normalized paths, and caps archive size at 512 MiB, individual member size at 256 MiB, decompressed tar at 2 GiB, entries at 100,000 and native members at 4,096. Coverage counts distinguish non-native, skipped, unreadable and parsed entries. Nested archives are outside the inventory. Run in a bounded non-root sandbox for untrusted inputs.

## Release CI

Use the [composite Action](action.yml) on the wheel after repair, or on the final `.tgz` after packing. The [example workflow](examples/.github/workflows/wheel-advisory.yml) builds a wheel per matrix job with read-only repository permissions. Each scan receives a single read-only archive mount and a separate writable output directory. The Action runs the parser offline with a pinned base image and hash-locked dependencies, a read-only root, and memory, PID, CPU and wall-clock limits. The local JSON path is exposed as `report`. Supply a checked-in baseline via `baseline` to get a comparison and gap counts in the job summary. Findings are advisory.

[cibuildwheel.toml](examples/cibuildwheel.toml) shows the optional `audit-command` integration. Merge its settings into your project configuration. It appends an advisory scan on `{wheel}`, preserving the default `abi3audit` command and the separate platform repair step. Set up the image and environment in the Linux CI job before invoking cibuildwheel.

```sh
export CENSUS_SCAN_DIR="$PWD/scanner-cli"
export CENSUS_SCAN_IMAGE="$(DOCKER_BUILDKIT=1 docker build --quiet \
  -f "$CENSUS_SCAN_DIR/Containerfile" "$CENSUS_SCAN_DIR")"
```
