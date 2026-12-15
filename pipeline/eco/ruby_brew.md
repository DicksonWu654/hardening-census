# RubyGems and Homebrew hardening census

Run from the pipeline directory with the project's Python 3.12 virtual environment. The spot checks use GNU readelf and LLVM objdump.

```sh
export TMPDIR="$(pwd -P)/../data/tmp"
for ecosystem in rubygems homebrew; do
  nice -n 10 .venv/bin/python3 -I eco/sampling.py "$ecosystem"
  nice -n 10 .venv/bin/python3 -I eco/collect.py "$ecosystem"
  nice -n 10 .venv/bin/python3 -I eco/spotcheck.py "$ecosystem" "../logs/eco-$ecosystem-spot.md"
  nice -n 10 .venv/bin/python3 -I eco/summarize.py "$ecosystem" --spot-log "../logs/eco-$ecosystem-spot.md"
done
nice -n 10 .venv/bin/python3 -I eco/ruby_brew_chart.py
```

Sampling saves the ranked population and selected downloads. Collection checks the archive SHA-256, copies regular files by magic into per-artifact scratch, invokes the shared scanner, and attaches the ecosystem and artifact identity before publishing. It writes the compressed artifact size to the manifest. Each result directory contains the inventory, scan rows, bundled-library detections, completion journal, and errors. The collector resumes by artifact filename and digest. Spot checks redownload the selected artifacts and verify both artifact and member digests.

The scanner CLI currently accepts the PyPI and npm labels. Collection invokes it in scratch using one of those labels and replaces the ecosystem on every staged output row. The original scanner and its PyPI and npm datasets stay outside the cross-ecosystem run.

Sampling defaults to 5,000 RubyGems packages and 1,000 Homebrew/core formulae, with a macOS arm64 slice requested for the first 200 formulae. The current manifests and completion journals pin the downloaded snapshot. Run from a fresh study workspace to collect a new ranking and latest releases. The sampling and collection scripts accept a worker count of 1–8. When running phases simultaneously, share the workspace's request budget across them.
