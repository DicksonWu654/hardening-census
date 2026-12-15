# conda-forge and distro hardening census

Run from `pipeline/` with its Python 3.12 virtual environment. The host needs `zstd`, `dpkg`, `dpkg-deb`, `libarchive.so.13`, and GNU `readelf`. The RPM reader uses libarchive, which also powers `bsdtar`. The scanner handles archive payloads as data.

```sh
export TMPDIR="$(pwd -P)/../data/tmp"
nice -n 10 .venv/bin/python -I eco/run.py index conda-forge debian ubuntu fedora alpine
nice -n 10 .venv/bin/python -I eco/run.py scan conda-forge debian ubuntu fedora alpine
nice -n 10 .venv/bin/python -I eco/run.py spot conda-forge debian ubuntu fedora alpine
nice -n 10 .venv/bin/python -I eco/run.py report conda-forge debian ubuntu fedora alpine
```

The index phase caches ranked candidate lists in `data/manifests/eco/_candidates/`. Run in a fresh output directory with `--data` for a new snapshot. The scan phase reuses completed artifact states and retries unresolved candidates. A completed sample records one manifest row per package in `data/manifests/eco/` and scan rows, completion records, and any errors in `data/results/eco/<ecosystem>/`. Pass `--limit` for a smaller sample. Running the scan again without it grows the sample from its saved state.

The driver invokes the existing scanner CLI in per-artifact scratch with its `pypi` selector, then replaces the label with the requested ecosystem before publishing each row. The same scanner fields and bundled-library detection apply. The driver checks the package hash against repository metadata. For APKs it compares the compressed control member to the index SHA-1, compares the compressed data member to the control SHA-256, and records the full downloaded archive’s SHA-256. For all formats it copies regular native files into scratch by magic, with the distro runs limited to ELF. Archive links are ignored, and scratch is deleted after each artifact.
