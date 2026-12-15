# Native package hardening census

Dickson Wu’s census measures compiler and linker hardening visible in published native packages. The main study scans manylinux wheels from PyPI and Linux prebuilds from npm. It checks stack canaries, FORTIFY imports, RELRO, immediate binding, non-executable stacks, and the Intel CET markers for indirect branch tracking and shadow stacks.

## Headline results

| Measure | PyPI | npm |
| --- | ---: | ---: |
| Selected artifacts scanned | 1,200/1,200 (100.00%) | 649/650 (99.85%) |
| Scanned projects with an eligible ELF, including bundled libraries | 1,192/1,200 (99.33%) | 183/637 (28.73%) |
| Missing a canary marker in any eligible first-party C/C++ ELF | 706/855 (82.57%) | 27/75 (36.00%) |
| No canary marker in every identified first-party C/C++ ELF (strict) | 621/853 (72.80%) | 26/75 (34.67%) |
| Unfortified imports in at least one eligible first-party C/C++ ELF | 722/855 (84.44%) | 57/75 (76.00%) |
| Missing full RELRO in any eligible first-party ELF | 854/1,190 (71.76%) | 76/179 (42.46%) |
| Shadow-stack marker on every eligible first-party ELF | 17/1,190 (1.43%) | 36/179 (20.11%) |

The headline targets x86-64 Linux glibc ELF. The denominator for each protection requires a qualifying first-party binary. Canary and FORTIFY use the C/C++ subset. Full RELRO and shadow stacks use all eligible languages. An npm project can have several artifacts, including platform packages or separately published prebuilds. [Main census and scan reconciliation](reports/numbers.md) · [Comparison and denominators](reports/compare.md) · [Strict canary rule](reports/compare.md#canary-sensitivity-to-language-and-package-rules)

## Evidence

- [PyPI per-project results](reports/packages-pypi.csv) and [npm per-project results](reports/packages-npm.csv) include first-party and bundled-library rollups. [npm sampling](reports/npm_sample.md)
- [Ecosystem comparison](reports/compare.md) and [source reports](reports/eco/) cover Maven Central, NuGet, RubyGems, Homebrew, conda-forge, Debian, Ubuntu, Fedora and Alpine. [Comparison chart](reports/charts/ecosystem-hardening-gaps.svg) · [All charts](reports/charts/)
- [Toolchain matrix](reports/toolchain-matrix.md), [measured defaults](reports/defaults.md), [attribution review](reports/attribution_validation.md) and [rebuild verification](reports/fix-VERIFY.md) document flag propagation, feature changes, tests and overhead.
- [PyPI shadow-stack cross-tab](reports/cet_crosstab.md) pairs first-party and bundled coverage. [Bundled-library trace](bundled-trace/TRACE.md) links selected binaries to upstream builds using hashes and packaging evidence.
- [Pilot evidence index](pilots/README.md) records which controls and pilot materials are included.

## Reproduce

Download `hardening-census-2026-12.tar.zst` from the GitHub release into `release-assets/`. Run these commands at the repository root on Linux with Python and Zstandard installed.

```sh
sha256sum -c RELEASE.sha256
tar --zstd -xf release-assets/hardening-census-2026-12.tar.zst
sha256sum -c MANIFEST.sha256
cd pipeline
python3 -I -B reproduce.py packages
python3 -I -B reproduce.py cet
```

[Methods and offline replay](METHODS.md) include the commands for the headline tables, charts and derived results. [Pipeline setup and fresh collection](pipeline/README.md) describe sampling and rescanning with Python 3.12. [Census scanner fields](reports/scanner.md) · [Standalone `census-scan` CLI](scanner-cli/README.md)

## Limits

The samples reflect selected releases and popularity snapshots. Download totals include other platforms. Each ecosystem has different discovery and popularity measures. Missing markers can reflect inlining, stripping, language, or the absence of calls or functions that need protection. Ownership and build-tool attribution use archive layout, compiler metadata and release-source review. CET properties record what an ELF advertises. Runtime enforcement also depends on the system, loader and dependency chain. [Methods](METHODS.md)

## Prior work

- Mark Esler’s *python-shadow-stacks* measured shadow-stack marking in PyPI wheels. His build-image datagram and startup-file experiments trace how marking changes across the manylinux link. [Wheel census](https://github.com/hexproofdev/python-shadow-stacks#pypi-wheels) · [Build-image measurements](https://github.com/hexproofdev/python-shadow-stacks#startup-files-in-the-manylinux-images-manylinux)
- Ralf Gommers used a GCC specs experiment to compare marking and frame pointers in NumPy wheel builds. [Experiment](https://discuss.python.org/t/108354/20)
- Christoph Erhardt proposed changing manylinux image hardening and flag propagation in support of Fedora’s CET rollout. [manylinux #1970](https://github.com/pypa/manylinux/pull/1970)

Code is available under the [MIT License](LICENSE). Original census data and documentation are available under [CC BY 4.0](LICENSE-DATA). Cite Dickson Wu, *Native package hardening census*, and the release or revision you used.
