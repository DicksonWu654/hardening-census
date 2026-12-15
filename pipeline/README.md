# Native package hardening census

The census measures visible stack canary, FORTIFY, RELRO, BIND_NOW, NX and CET markers in popular native packages, by binary, package and download weight. [Results and denominators](../reports/numbers.md) · [Scanner field reference](../reports/scanner.md)

- **PyPI.** The December 1, 2026 download snapshot supplied the top 8,000 projects. The sampler selected one x86-64 manylinux wheel from each qualifying project's highest non-yanked PEP 440 release, including prereleases. It selected 1,200 wheels, of which 68 were prereleases.
- **npm.** Weekly downloads for December 3–9, 2026 ranked 20,000 names from a 25,000-entry ecosyste.ms candidate pool. The manifest covers platform packages, prebuilds, supported install-time assets and other bundled ELF, with 650 distinct artifacts and 649 scanned in the release. The headline view requires x86-64 Linux ELF with glibc evidence from a platform, prebuild or install-release mechanism. [Sampling details](../reports/npm_sample.md)

Headline rates use loadable ELF images and distinguish first-party payloads from bundled libraries. Canary and FORTIFY rates use eligible C/C++ binaries and exclude mixed Rust, Go or Zig binaries. Symbol stripping, inlining and functions that need no guard can all leave a missing marker. Download counts include all platforms and use different ranking windows. Source-only packages, unsupported installer paths and uninspected nested archives limit coverage.

## Run

From `pipeline/` in a Linux checkout with Python 3.12 and uv, run `./run_all.sh` for a fresh sample or `./run_all.sh --skip-sample` to resume with both saved manifests. Keep the manifests and `data/results/done_*.txt` together with their scan results. Use a fresh checkout for a new ranking snapshot. The npm sampler also checkpoints ranking and inventory under `logs/npm-sample/`.

Every stage runs at niceness 10. The runner caps downloads at eight concurrent requests, requires 50 GB free on the checkout filesystem and checks the 40 GB data budget. Treat downloads as untrusted data. Parse them with isolated Python and never execute, import, install or build a sampled package.

Run these commands from `pipeline/` to invoke individual stages. The venv command is needed once. The dependency command reads the scanner requirements and pins the reporting dependencies used to reproduce the charts.

```sh
mkdir -p ../data/tmp
export TMPDIR="$(cd ../data/tmp && pwd -P)"
export UV_CONCURRENT_DOWNLOADS=8
nice -n 10 uv --no-config venv --no-python-downloads --python 3.12 .venv
nice -n 10 uv --no-config --no-cache pip install --only-binary :all: --python .venv/bin/python3 \
    -r requirements.txt packaging==26.4 matplotlib==3.10.8 \
    contourpy==1.4.0 cycler==0.12.1 fonttools==4.69.1 kiwisolver==1.5.1 \
    numpy==2.5.5 pillow==13.0.0 pyparsing==3.3.3 python-dateutil==2.9.0.post0 six==1.17.0
```

| Command | Inputs and outputs |
| --- | --- |
| `nice -n 10 .venv/bin/python3 -I -B pypi_sample.py` | Download ranking and PyPI metadata → `data/manifests/pypi.jsonl`. |
| `nice -n 10 .venv/bin/python3 -I -B npm_sample.py` | Download ranking, registry metadata and archive inventory → `data/manifests/npm.jsonl`. |
| `nice -n 10 .venv/bin/python3 -I -B pypi_fetch.py` | PyPI manifest → verified wheels, shared binary and library records, wheel metadata, fetch errors and completion markers. |
| `nice -n 10 .venv/bin/python3 -I -B npm_fetch.py` | npm manifest → verified tarballs or release assets, shared binary and library records, fetch errors and completion markers. |
| `nice -n 10 .venv/bin/python3 -I -B aggregate.py` | Manifests, scan results and available attribution shards → `packages.jsonl`, `attrib_input.jsonl`, merged `attribution.jsonl` when labels are present, and `reports/numbers.md`. |
| `nice -n 10 .venv/bin/python3 -I -B charts.py` | Manifests, scan results and available attribution → PNG and SVG files in `reports/charts/`. |

Both fetchers call `scan.py` on extracted native members and remove each artifact's scratch files after scanning. Scan, metadata, error and completion files live in `data/results/`. The shared binary file is called `elf.jsonl` and also contains PE and Mach-O rows.

The recorded stage logs span about 1 minute for PyPI sampling, 38 minutes for PyPI scans, 2 hours for npm sampling, and 49 minutes across the two npm scan runs. Budget roughly 3½ hours for those stages in sequence. The PyPI fetch log recorded 5.03 GB peak scratch and 5.48 GB peak under `data/`. The npm logs record disk-pressure pauses and have no measured peak.

## Attribution and release replay

Attribution is a manual review of release build files and compiler evidence. [Review and validation](../reports/attribution_validation.md)

The release contains the inputs in `data/shards/`, the 12 completed label shards in `data/results/attribution/`, and 300 merged labels. To recalculate the published counts, set up the environment above and run the aggregate and chart commands on the extracted snapshot. A live `--skip-sample` run retries unfinished artifacts. If a retry adds a gap candidate, `numbers.md` reports unlabeled candidates and the attribution rates use the available labels. The verification retry fetched `kerberos@7.1.0`, whose release attempt had returned HTTP 504.
