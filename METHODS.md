# Methods and reproduction

## Frozen sampling

- **PyPI.** Select one x86-64 manylinux wheel per qualifying project from the December 1, 2026 rolling 30-day ranking of 8,000 projects. Use the highest non-yanked PEP 440 release, including prereleases. The final-release sensitivity removes prerelease projects from the frozen sample. [Selection code](pipeline/pypi_sample.py) · [Population and filters](reports/numbers.md#headline-populations-and-filters)
- **npm.** Rank 20,000 names from an ecosyste.ms candidate pool using npm weekly downloads for December 3–9, 2026. Inspect registry tarballs by member magic and follow supported metadata-based platform and release-asset paths. Merge selected artifacts under the ranked parent project. The main comparison uses Linux x86-64 glibc prebuilds with an explicit target or supporting binary metadata. [Registry sampling](reports/npm_sample.md) · [Selection code](pipeline/npm_sample.py)
- **Other ecosystems.** The comparison uses the original frozen manifest and ELF data for each ecosystem. Native sampling, target filters and popularity weights vary. Alpine has its own musl row. The comparison includes a language-sensitivity analysis. [Cross-ecosystem comparison](reports/compare.md) · [Source studies](reports/eco/)

## Scanning and aggregation

Treat sampled packages as untrusted data. Verify artifact digests and inspect their bytes with isolated Python. The fetchers stage native members in per-artifact scratch, pass the staged tree to the scanner, and clean up. The scanner identifies ELF, PE and Mach-O by magic and records per-file parse failures. The headline uses successfully parsed, loadable Linux ELF (`ET_DYN` and `ET_EXEC`). [Scanner source](pipeline/scan.py) · [Field reference](reports/scanner.md)

The PyPI/npm aggregator deduplicates scan records by artifact identity and member path. It infers first-party and bundled ownership from archive layout and known packaging mechanisms. Canary and FORTIFY use C/C++ eligibility and exclude mixed Rust, Go and Zig signatures under the frozen rule. A canary gap requires at least one eligible file without a visible canary marker. An unfortified file has candidate unchecked imports and no checked import. Packages with only inapplicable FORTIFY files stay in the denominator. The package rollup uses the weakest applicable file. The language-sensitivity analysis additionally identifies other language signatures that the frozen rule missed.

Full RELRO requires a GNU RELRO segment and immediate binding. A package has a full-RELRO gap if any eligible binary lacks it. CET IBT and SHSTK use GNU properties. An all-marked package has the property on every eligible file. Language, optimization, symbol stripping and ABI affect visibility. Study counts give each package one vote. Weighted counts use the ecosystem-specific popularity measure once per eligible project. Those measures have different windows and units. [Aggregation code](pipeline/aggregate.py) · [Comparison code](pipeline/compare.py)

The [per-project PyPI](reports/packages-pypi.csv) and [npm](reports/packages-npm.csv) tables export the frozen rollup. The `name` column is the project identity and `artifact` is the representative artifact filename. The full JSONL and manifests enumerate the underlying artifacts. Columns without a prefix describe the first-party view. `bundled_*` columns describe the bundled-library view. Empty marker cells mean the rollup had no result for that field. Archive and binary digests are available in the release data.

## Release files

The GitHub release archive extracts into the checkout root. Verify the archive with [RELEASE.sha256](RELEASE.sha256) and its members with the extracted `MANIFEST.sha256`. For the unpacked JSONL downloads, use the accompanying `SHA256SUMS`.

| Archive location | Contents |
| --- | --- |
| `data/manifests/` | PyPI, npm and other ecosystem manifests with source URLs and recorded artifact digests. |
| `data/results/elf.jsonl` | Main per-file scan records. The filename also covers PE and Mach-O entries. |
| `data/results/eco/` | Cross-ecosystem per-file scans and inventory files used by the comparison. |
| `data/results/packages.jsonl` | Frozen project rollups. SHA-256 `79a0477b9c8eae5dd88e2d65b4eabd6311ac3741cab2902e1c133ac9b0926c6f`. |
| `data/results/bundled_libs.jsonl` | Scanner evidence for known bundled libraries in the main sample. |
| `data/results/attribution/`, `data/shards/` | Build-path review labels and their input cohorts. |
| `data/bundled-trace/objects.jsonl` | Per-member trace evidence, including SHA-256, ELF marker observations and exact-copy matches. [Trace report](bundled-trace/TRACE.md) |

The public snapshot replaces absolute home and build-workspace prefixes in scan metadata with redaction markers. Archive hashes, member hashes and the frozen package rollup are preserved. The scanner source has SHA-256 `01e846abaec47e5f9fec1558bcae4c4aa742605d5aa2562518531e297b34d5ae`. Release contents use [CC BY 4.0](LICENSE-DATA).

## Offline replay

Extract and verify the release as shown in the [README](README.md#reproduce). Run from `pipeline/` with the environment in the [pipeline setup guide](pipeline/README.md#run). The `packages` and `cet` commands use the standard library. Write-enabled commands update generated files in the checkout.

| Command | Output |
| --- | --- |
| `.venv/bin/python -I -B aggregate.py` | Recalculates the main tables and package rollups from individual scans and merged review labels. |
| `.venv/bin/python -I -B reproduce.py packages` | Exports the per-project PyPI and npm CSVs from the current rollup. |
| `.venv/bin/python -I -B compare.py --jsonl` | Emits the cross-ecosystem metrics. Drop `--jsonl` to regenerate the Markdown comparison. |
| `.venv/bin/python -I -B reproduce.py comparison` | Recomputes canary sensitivity and full-RELRO counts and prints the revised PyPI language crosswalk. |
| `.venv/bin/python -I -B reproduce.py npm` | Checks npm coverage, failure reconciliation and file counts. |
| `.venv/bin/python -I -B reproduce.py cet` | Recomputes the first-party and bundled shadow-stack cross-tab. |
| `.venv/bin/python -I -B reproduce.py compiler` | Recomputes coverage by observed compiler signature. |
| `.venv/bin/python -I -B reproduce.py canary-audit` | Retallies recorded readelf classifications in the comparison report. |
| `.venv/bin/python -I -B reproduce.py attribution` | Retallies build-tool labels and blinded agreement. |
| `.venv/bin/python -I -B reproduce.py benchmark` | Recomputes instruction overhead, recorded suite counts and wheel-repair coverage from the archived report tables. |
| `.venv/bin/python -I -B charts.py` | Regenerates the main and cross-ecosystem PNG and SVG charts. |

## Attribution and runtime evidence

The review used release build definitions, compiler signatures and artifact evidence for selected affected projects. The labeled cohort has 200 top-ranked PyPI projects, 25 randomly selected PyPI tail projects and 75 npm projects. The independent validation compares 30 review pairs. Attribution estimates depend on those cohorts, their label confidence and the scope of the proposed changes. [Attribution report](reports/numbers.md#root-causes) · [Blinded review](reports/attribution_validation.md)

The toolchain matrix and paired rebuilds record separately measured build behavior and the overhead of selected workloads. The archived reports preserve measurements and command excerpts. Some original probe sources, patches and raw build logs are unavailable here. The offline benchmark command recomputes from the published per-trial tables. The [pilot index](pilots/README.md) lists available companion evidence. Static properties alone cannot establish runtime CET enforcement. [Build defaults](reports/defaults.md) · [Toolchain matrix](reports/toolchain-matrix.md) · [Paired rebuilds](reports/fix-REPORT.md) · [Independent verification](reports/fix-VERIFY.md)
