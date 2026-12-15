# Native hardening across ecosystems

From `pipeline/`, regenerate this report with
`TMPDIR=../data/tmp nice -n 10 .venv/bin/python -I compare.py`.
Add `--jsonl` for one machine-readable row per ecosystem, `--audit` for the readelf spot checks,
or `--canary-audit` to repeat the missing-marker classification and fresh inspection.
Regenerate the charts with `TMPDIR=../data/tmp nice -n 10 .venv/bin/python -I charts.py`.

[Protection gaps by build model](charts/ecosystem-hardening-gaps.svg) ·
[Canary eligibility comparison](charts/ecosystem-canary-sensitivity.svg) ·
[Who runs the compiler](charts/ecosystem-compiler-ownership.svg)

## Package-weighted headline

The headline covers successfully parsed, loadable x86-64 Linux ELF. It uses glibc except in the
explicit Alpine musl row. PyPI and npm use the frozen first-party C/C++ scope for canary and
FORTIFY and all first-party languages for linker markers. Other rows retain the published
ELF scope, including explicit libc evidence and the target inference where the source study
used it. The language-restricted sensitivity analysis follows the headline tables.

Canary, full RELRO, BIND_NOW and NX gaps count a package if any eligible binary lacks the marker.
FORTIFY counts a package with an unfortified file (candidate unchecked imports and no checked import).
Packages with only inapplicable files stay in the denominator. A partial file alone does
not count as unfortified. Each CET column requires every eligible binary to carry its GNU
property marker. Missing markers are binary evidence and can reflect the language,
optimization, inlining, stripping or a function that did not need protection.
[Scanner semantics](scanner.md)

Headline/sample compares packages with eligible linkable ELF to the original screening frame
or native sample. Each metric displays its own denominator.
The PyPI and npm sample counts are distinct scanned projects. The Maven and NuGet counts are
screened coordinates or IDs. The RubyGems and Homebrew counts are ranked projects. The conda-forge
and distro counts are sampled native packages.

| Ecosystem | Compiler operator | Headline/sample | Popularity source | Canary missing | FORTIFY unfortified | Full RELRO missing | BIND_NOW missing | NX missing | CET IBT present | CET SHSTK present |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PyPI | Publisher wheel CI | 1,190/1,200 (99.17%) | Top PyPI Packages, rolling 30-day downloads | 706/855 (82.57%) | 722/855 (84.44%) | 854/1,190 (71.76%) | 853/1,190 (71.68%) | 0/1,190 (0.00%) | 17/1,190 (1.43%) | 17/1,190 (1.43%) |
| npm | Publisher prebuild CI | 179/637 (28.10%) | npm API weekly downloads, ranked from ecosyste.ms | 27/75 (36.00%) | 57/75 (76.00%) | 76/179 (42.46%) | 74/179 (41.34%) | 1/179 (0.56%) | 35/179 (19.55%) | 36/179 (20.11%) |
| Maven Central | Publisher JNI/release CI | 228/503 (45.33%) | deps.dev direct dependents proxy | 146/228 (64.04%) | 169/228 (74.12%) | 218/228 (95.61%) | 218/228 (95.61%) | 1/228 (0.44%) | 33/228 (14.47%) | 33/228 (14.47%) |
| NuGet | Publisher native-asset CI | 111/5,000 (2.22%) | NuGet Search lifetime totalDownloads | 47/111 (42.34%) | 75/111 (67.57%) | 88/111 (79.28%) | 88/111 (79.28%) | 0/111 (0.00%) | 14/111 (12.61%) | 14/111 (12.61%) |
| RubyGems | Publisher platform-gem CI, user at install for source gems | 29/5,000 (0.58%) | RubyGems project lifetime downloads | 8/29 (27.59%) | 12/29 (41.38%) | 18/29 (62.07%) | 18/29 (62.07%) | 0/29 (0.00%) | 14/29 (48.28%) | 14/29 (48.28%) |
| Homebrew | BrewTestBot bottle CI | 858/1,000 (85.80%) | Homebrew/core 365-day installs | 297/858 (34.62%) | 297/858 (34.62%) | 628/858 (73.19%) | 628/858 (73.19%) | 1/858 (0.12%) | 598/858 (69.70%) | 605/858 (70.51%) |
| conda-forge | Feedstock recipes on central CI | 995/1,000 (99.50%) | Anaconda Repocore cumulative channel downloads | 233/995 (23.42%) | 655/995 (65.83%) | 75/995 (7.54%) | 75/995 (7.54%) | 0/995 (0.00%) | 1/995 (0.10%) | 1/995 (0.10%) |
| Debian | Debian Bookworm build farm | 299/300 (99.67%) | Debian Popcon by_inst | 37/299 (12.37%) | 59/299 (19.73%) | 105/299 (35.12%) | 105/299 (35.12%) | 0/299 (0.00%) | 0/299 (0.00%) | 0/299 (0.00%) |
| Ubuntu | Ubuntu Noble Launchpad | 299/300 (99.67%) | Ubuntu Popcon by_inst, archived 2022-06-27 | 39/299 (13.04%) | 44/299 (14.72%) | 80/299 (26.76%) | 80/299 (26.76%) | 0/299 (0.00%) | 293/299 (97.99%) | 293/299 (97.99%) |
| Fedora | Fedora 45 Koji/rpmbuild | 300/300 (100.00%) | Fedora metadata direct reverse-dependency proxy | 151/300 (50.33%) | 122/300 (40.67%) | 106/300 (35.33%) | 106/300 (35.33%) | 0/300 (0.00%) | 181/300 (60.33%) | 187/300 (62.33%) |
| Alpine (musl) | Alpine v3.25 abuild farm | 300/300 (100.00%) | Alpine APKINDEX direct reverse-dependency proxy | 52/300 (17.33%) | 282/300 (94.00%) | 0/300 (0.00%) | 0/300 (0.00%) | 0/300 (0.00%) | 0/300 (0.00%) | 0/300 (0.00%) |

## Popularity-weighted headline

Each headline package contributes its full recorded popularity once per metric. The counts
in each denominator sum the eligible packages' weights within that ecosystem. Download,
install and dependency proxies differ in units, time windows and platform reach. Among
Maven projects, unavailable dependent counts contributed zero as in the source study.

| Ecosystem | Compiler operator | Headline/sample | Popularity source | Canary missing | FORTIFY unfortified | Full RELRO missing | BIND_NOW missing | NX missing | CET IBT present | CET SHSTK present |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PyPI | Publisher wheel CI | 1,190/1,200 (99.17%) | Top PyPI Packages, rolling 30-day downloads | 25,316,643,972/26,925,792,200 (94.02%) | 24,516,172,014/26,925,792,200 (91.05%) | 26,746,551,240/35,222,154,052 (75.94%) | 26,745,845,187/35,222,154,052 (75.93%) | 0/35,222,154,052 (0.00%) | 29,598,222/35,222,154,052 (0.08%) | 29,598,222/35,222,154,052 (0.08%) |
| npm | Publisher prebuild CI | 179/637 (28.10%) | npm API weekly downloads, ranked from ecosyste.ms | 134,143,037/520,692,073 (25.76%) | 395,472,056/520,692,073 (75.95%) | 528,883,418/2,310,602,067 (22.89%) | 526,321,470/2,310,602,067 (22.78%) | 15,254,061/2,310,602,067 (0.66%) | 96,808,509/2,310,602,067 (4.19%) | 98,112,553/2,310,602,067 (4.25%) |
| Maven Central | Publisher JNI/release CI | 228/503 (45.33%) | deps.dev direct dependents proxy | 3,521/4,575 (76.96%) | 3,856/4,575 (84.28%) | 4,100/4,575 (89.62%) | 4,100/4,575 (89.62%) | 2/4,575 (0.04%) | 192/4,575 (4.20%) | 192/4,575 (4.20%) |
| NuGet | Publisher native-asset CI | 111/5,000 (2.22%) | NuGet Search lifetime totalDownloads | 1,754,486,312/4,824,763,510 (36.36%) | 3,649,022,313/4,824,763,510 (75.63%) | 3,725,279,751/4,824,763,510 (77.21%) | 3,725,279,751/4,824,763,510 (77.21%) | 0/4,824,763,510 (0.00%) | 488,705,542/4,824,763,510 (10.13%) | 488,705,542/4,824,763,510 (10.13%) |
| RubyGems | Publisher platform-gem CI, user at install for source gems | 29/5,000 (0.58%) | RubyGems project lifetime downloads | 238,472,762/4,693,874,621 (5.08%) | 762,988,108/4,693,874,621 (16.25%) | 4,364,267,479/4,693,874,621 (92.98%) | 4,364,267,479/4,693,874,621 (92.98%) | 0/4,693,874,621 (0.00%) | 4,241,539,058/4,693,874,621 (90.36%) | 4,241,539,058/4,693,874,621 (90.36%) |
| Homebrew | BrewTestBot bottle CI | 858/1,000 (85.80%) | Homebrew/core 365-day installs | 78,837,285/232,790,814 (33.87%) | 74,540,465/232,790,814 (32.02%) | 193,559,610/232,790,814 (83.15%) | 193,559,610/232,790,814 (83.15%) | 23,850/232,790,814 (0.01%) | 181,469,046/232,790,814 (77.95%) | 186,664,615/232,790,814 (80.19%) |
| conda-forge | Feedstock recipes on central CI | 995/1,000 (99.50%) | Anaconda Repocore cumulative channel downloads | 6,133,915,144/21,411,793,690 (28.65%) | 13,062,033,721/21,411,793,690 (61.00%) | 1,622,474,173/21,411,793,690 (7.58%) | 1,622,474,173/21,411,793,690 (7.58%) | 0/21,411,793,690 (0.00%) | 30,091,425/21,411,793,690 (0.14%) | 30,091,425/21,411,793,690 (0.14%) |
| Debian | Debian Bookworm build farm | 299/300 (99.67%) | Debian Popcon by_inst | 9,669,434/77,075,888 (12.55%) | 14,804,991/77,075,888 (19.21%) | 25,967,924/77,075,888 (33.69%) | 25,967,924/77,075,888 (33.69%) | 0/77,075,888 (0.00%) | 0/77,075,888 (0.00%) | 0/77,075,888 (0.00%) |
| Ubuntu | Ubuntu Noble Launchpad | 299/300 (99.67%) | Ubuntu Popcon by_inst, archived 2022-06-27 | 103,015,069/795,683,418 (12.95%) | 114,247,580/795,683,418 (14.36%) | 211,878,581/795,683,418 (26.63%) | 211,878,581/795,683,418 (26.63%) | 0/795,683,418 (0.00%) | 779,598,111/795,683,418 (97.98%) | 779,598,111/795,683,418 (97.98%) |
| Fedora | Fedora 45 Koji/rpmbuild | 300/300 (100.00%) | Fedora metadata direct reverse-dependency proxy | 105,176/147,957 (71.09%) | 92,085/147,957 (62.24%) | 33,345/147,957 (22.54%) | 33,345/147,957 (22.54%) | 0/147,957 (0.00%) | 91,776/147,957 (62.03%) | 110,623/147,957 (74.77%) |
| Alpine (musl) | Alpine v3.25 abuild farm | 300/300 (100.00%) | Alpine APKINDEX direct reverse-dependency proxy | 16,464/51,567 (31.93%) | 40,893/51,567 (79.30%) | 0/51,567 (0.00%) | 0/51,567 (0.00%) | 0/51,567 (0.00%) | 0/51,567 (0.00%) | 0/51,567 (0.00%) |

## Grouped by who runs the compiler

These descriptive rates pool packages within each group. Each eligible package gets one vote.
Popularity totals use incompatible units across ecosystems. The group differences combine
build practices with language, package format and sample design. The distro band in the chart
spans the observed minimum and maximum of the eligible glibc distro rates for each metric.

| Build model | Ecosystems with headline/sample | Canary missing | FORTIFY unfortified | Full RELRO missing | BIND_NOW missing | NX missing | CET IBT present | CET SHSTK present |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Publisher CI | 5/5 (100.00%) | 934/1,298 (71.96%) | 1,035/1,298 (79.74%) | 1,254/1,737 (72.19%) | 1,251/1,737 (72.02%) | 2/1,737 (0.12%) | 113/1,737 (6.51%) | 114/1,737 (6.56%) |
| Central build farm | 2/2 (100.00%) | 530/1,853 (28.60%) | 952/1,853 (51.38%) | 703/1,853 (37.94%) | 703/1,853 (37.94%) | 1/1,853 (0.05%) | 599/1,853 (32.33%) | 606/1,853 (32.70%) |
| Distro | 3/4 (75.00%) | 227/898 (25.28%) | 225/898 (25.06%) | 291/898 (32.41%) | 291/898 (32.41%) | 0/898 (0.00%) | 474/898 (52.78%) | 480/898 (53.45%) |

## How the build models affect the markers

**PyPI.** Publishers select the wheel image, backend and flags. The measured manylinux examples omit canary and FORTIFY markers and use partial RELRO by default, matching the large gaps in the sampled C/C++ wheel code. [Census](numbers.md) · [Toolchain matrix](toolchain-matrix.md) · [Measured build defaults](defaults.md)

**npm.** Publisher prebuilds reflect their chosen compiler, image and Node build path. The measured node-gyp path shows that shared links can remain lazy by default. The frozen headline includes non-C/C++ payloads whose linker defaults can differ. [Census](npm_sample.md) · [Toolchain matrix](toolchain-matrix.md) · [Measured build defaults](defaults.md)

**Maven Central.** Publishers put JNI libraries and executables into jars or classifier artifacts. The measured Ubuntu JNI probe gains checked imports in CMake Release while its shared link keeps lazy binding. Central distributes artifacts produced under many such configurations. [Census](eco/maven.md) · [Toolchain matrix](toolchain-matrix.md)

**NuGet.** Publishers ship or repackage runtime-specific native assets. The SDK resolves those assets on restore. The measured NativeAOT probe supplies its own link hardening, while the Linux binaries here can come from an independent native dependency or toolchain. [Census](eco/nuget.md) · [Toolchain matrix](toolchain-matrix.md)

**RubyGems.** Publishers compile platform gems, often in rake-compiler-dock. Generic source gems can compile on the user's machine with mkmf and the installed Ruby configuration. The measured paths differ in canary and linker flags. Only prebuilt GNU-targeted gems contribute to the table. [Census](eco/rubygems.md) · [Toolchain matrix](toolchain-matrix.md)

**Homebrew.** BrewTestBot builds bottles with formula and superenv settings. The measured superenv probe gets canary and CET from its underlying Ubuntu GCC, with immediate binding split by link mode. Package-level gaps persist when a bottle contains one weaker shared object. [Census](eco/homebrew.md) · [Toolchain matrix](toolchain-matrix.md)

**conda-forge.** Compiler activation injects stack protector, FORTIFY and full-RELRO flags into feedstock builds. Recipes can override the environment or repackage binaries. Rust and Go link defaults also differ. Full RELRO is widespread while checked-import and CET evidence remains uneven. [Census](eco/conda-forge.md) · [Toolchain matrix](toolchain-matrix.md) · [Measured build defaults](defaults.md)

**Debian.** Debian's dpkg profile adds stack protection and FORTIFY to the measured Bookworm build. The probe retains lazy binding and lacks CET notes, consistent with stronger canary coverage than full RELRO or CET in the package sample. [Census](eco/debian.md) · [Toolchain matrix](toolchain-matrix.md)

**Ubuntu.** Noble's measured GCC and dpkg path supply canary and CET markers. Executables receive immediate binding by default, while the shared link remains lazy. The historical popularity proxy predates Noble. [Census](eco/ubuntu.md) · [Toolchain matrix](toolchain-matrix.md)

**Fedora.** The measured RPM profile adds stack protection, FORTIFY, immediate binding and CET beyond plain GCC. The package rates include mixed languages, recipes and payloads. One file without a marker lowers the package rollup. [Census](eco/fedora.md) · [Toolchain matrix](toolchain-matrix.md)

**Alpine (musl).** The abuild farm targets musl. The measured compiler uses strong stack protection, immediate binding and inline fortification. The musl import markers are useful context for that ABI and are shown in a separate musl row. [Census](eco/alpine.md) · [Toolchain matrix](toolchain-matrix.md)

## Reconciliation with the source reports

The original package and popularity definitions reproduce the headline numerators and denominators for 9/9 new ecosystem reports, including Alpine's musl table. The scope and aggregation differences below change some comparison rates.

Homebrew and RubyGems count any file with evidence in most source protection rows. Their published canary and full-RELRO gap rows already count any missing file. The comparison applies that same gap rule to NX and BIND_NOW and requires every file for CET. The following rows quantify where that changes the result. [Homebrew source](eco/homebrew.md) · [RubyGems source](eco/rubygems.md)

| Ecosystem | Comparison metric | Source packages with any marker | Source popularity with any marker | Comparison packages | Comparison popularity |
| --- | --- | --- | --- | --- | --- |
| RubyGems | BIND_NOW missing | 15/29 (51.72%) | 454,070,551/4,693,874,621 (9.67%) | 18/29 (62.07%) | 4,364,267,479/4,693,874,621 (92.98%) |
| RubyGems | CET IBT present | 15/29 (51.72%) | 4,247,251,907/4,693,874,621 (90.48%) | 14/29 (48.28%) | 4,241,539,058/4,693,874,621 (90.36%) |
| RubyGems | CET SHSTK present | 15/29 (51.72%) | 4,247,251,907/4,693,874,621 (90.48%) | 14/29 (48.28%) | 4,241,539,058/4,693,874,621 (90.36%) |
| Homebrew | BIND_NOW missing | 532/858 (62.00%) | 152,136,262/232,790,814 (65.35%) | 628/858 (73.19%) | 193,559,610/232,790,814 (83.15%) |
| Homebrew | NX missing | 858/858 (100.00%) | 232,790,814/232,790,814 (100.00%) | 1/858 (0.12%) | 23,850/232,790,814 (0.01%) |
| Homebrew | CET IBT present | 660/858 (76.92%) | 202,722,232/232,790,814 (87.08%) | 598/858 (69.70%) | 181,469,046/232,790,814 (77.95%) |
| Homebrew | CET SHSTK present | 664/858 (77.39%) | 204,849,900/232,790,814 (88.00%) | 605/858 (70.51%) | 186,664,615/232,790,814 (80.19%) |

The earlier comparison mistakenly carried the C/C++ eligibility rule into all linker metrics. The narrower shares are valid for that slice. The headline now uses all first-party loadable ELF for linker markers, as in the frozen census. Full RELRO missing means `relro_full_all == false` and includes both partial and absent RELRO. I checked package and popularity numerators for all five linker measures against the frozen rollups. [Frozen census](numbers.md)

| Ecosystem | Earlier C/C++ full RELRO missing | Corrected full RELRO missing | Corrected download weight |
| --- | --- | --- | --- |
| PyPI | 815/855 (95.32%) | 854/1,190 (71.76%) | 26,746,551,240/35,222,154,052 (75.94%) |
| npm | 69/75 (92.00%) | 76/179 (42.46%) | 528,883,418/2,310,602,067 (22.89%) |

Alpine has 0/300 sampled packages in the glibc slice. All 300/300 sampled packages have musl headline ELF. Its table row is excluded from the pooled glibc rates and the distro control band. Inline checks can leave ordinary imports, so the musl FORTIFY marker does not measure compiler fortification directly. [Alpine census](eco/alpine.md) · [Alpine compiler probe](toolchain-matrix.md)

## Distro sample and linker defaults

Fedora ranks packages by distinct in-repository direct reverse dependents from Everything and
updates metadata. The proxy resolves each named requirement to every provider, ignores
version constraints and allows noarch votes. Debian and Ubuntu rank Popcon installation
submissions across releases. Ubuntu uses a historical 2022-06-27 capture, predating Noble.
The package sets and popularity weights measure different things, so the distro comparison is
descriptive. Counts below use positive ELF scanner evidence and the matching Cargo/Rust RPM,
cryptography Rust extension path and librsvg library identity where available. Stripping can
hide other language evidence. A libc or C++ runtime dependency alone does not identify the
language of the main payload.
[Fedora sampling](eco/fedora.md) · [Debian sampling](eco/debian.md) · [Ubuntu sampling](eco/ubuntu.md) ·
[librsvg](https://gitlab.gnome.org/GNOME/librsvg)

| Distro | Go evidence | Rust evidence | Go or Rust | GHC evidence | GHC packages among canary misses | Canary missing after removing GHC packages |
| --- | --- | --- | --- | --- | --- | --- |
| Debian | 0/299 (0.00%) | 1/299 (0.33%) | 1/299 (0.33%) | 0/299 (0.00%) | 0/37 (0.00%) | 37/299 (12.37%) |
| Ubuntu | 0/299 (0.00%) | 1/299 (0.33%) | 1/299 (0.33%) | 0/299 (0.00%) | 0/39 (0.00%) | 39/299 (13.04%) |
| Fedora | 0/300 (0.00%) | 4/300 (1.33%) | 4/300 (1.33%) | 104/300 (34.67%) | 102/151 (67.55%) | 49/196 (25.00%) |

Fedora's Rust-bearing packages are `cargo`, `librsvg2`, `python3-cryptography`, `rust`. No Fedora headline binary had a verified Go marker.

In Fedora, 42/104 (40.38%) GHC-bearing package names share a byte-identical headline ELF with another GHC-bearing name. The census weights these as distinct RPM packages. GHC-bearing misses account for 32,661/147,957 (22.07%) of Fedora headline popularity. This concentration explains much of the headline Fedora–Debian difference. The flag audit below distinguishes it from packages that only miss markers in helpers or that omit protection in a build path. [Fedora toolchain probe](toolchain-matrix.md)

The Fedora packages below carry the largest proxy weights among packages with at least one canary miss. The classification section lists every contributing package and binary.

| Fedora package | Reverse-dependency votes / headline total | ELF files missing a canary | Example ELF path |
| --- | --- | --- | --- |
| cargo | 18,271/147,957 (12.35%) | 1/1 (100.00%) | usr/bin/cargo |
| glibc | 16,838/147,957 (11.38%) | 10/26 (38.46%) | usr/lib64/ld-linux-x86-64.so.2 |
| libgcc | 5,818/147,957 (3.93%) | 1/1 (100.00%) | lib64/libgcc_s-16-20261029.so.1 |
| libstdc++ | 5,392/147,957 (3.64%) | 1/1 (100.00%) | usr/lib64/libstdc++.so.6.0.36 |
| python3 | 4,979/147,957 (3.37%) | 1/1 (100.00%) | usr/bin/python3.15 |
| texlive-kpathsea | 4,753/147,957 (3.21%) | 1/4 (25.00%) | usr/bin/kpseaccess |
| glib2 | 2,381/147,957 (1.61%) | 1/13 (7.69%) | usr/lib64/libgthread-2.0.so.0.9000.1 |
| rust | 1,908/147,957 (1.29%) | 3/4 (75.00%) | usr/bin/rustc |
| qt6-qtbase | 1,157/147,957 (0.78%) | 1/14 (7.14%) | usr/lib64/qt6/plugins/networkinformation/libqglib.so |
| qt6-qtbase-gui | 993/147,957 (0.67%) | 5/50 (10.00%) | usr/lib64/qt6/plugins/egldeviceintegrations/libqeglfs-kms-integration.so |

Debian Bookworm's `dpkg-buildflags` enables `relro` by default and leaves `bindnow` off.
The Bookworm probe has `PT_GNU_RELRO` with lazy binding. Ubuntu Noble's package profile also
leaves the bindnow feature off, as confirmed on this Noble host by `dpkg-buildflags --query-features hardening`
and `--get LDFLAGS`. Adding `DEB_BUILD_MAINT_OPTIONS=hardening=+bindnow` appends `-Wl,-z,now`.
The measured Ubuntu GCC driver supplies immediate binding for executables itself. The default
shared-object link in the probe remains lazy. These policies are consistent with Debian's
104/299 and Ubuntu's 79/299 partial-RELRO package rollups. Each also has 1/299 with no RELRO.
[Debian dpkg-buildflags](https://manpages.debian.org/bookworm/dpkg-dev/dpkg-buildflags.1.en.html#bindnow) ·
[Ubuntu dpkg-buildflags](https://manpages.ubuntu.com/manpages/noble/en/man1/dpkg-buildflags.1.html) ·
[Measured compiler and package profiles](toolchain-matrix.md) · [Debian rates](eco/debian.md) · [Ubuntu rates](eco/ubuntu.md)

## Canary sensitivity to language and package rules

“Any missing” is the original ecosystem result. “Any C/C++ missing” shifts to C/C++ identified by
scanner evidence after excluding known other-language payloads such as GHC libraries and Rust artifacts.
“All C/C++ missing” requires every identified C/C++ ELF in the package to lack the marker. Packages
with no identified C/C++ ELF have no vote. “Candidate binaries” counts identified C/C++ ELFs with
at least one FORTIFY-candidate import or at least 20 scanner function symbols. A function count can
include imported symbols and can shrink after stripping. These proxies do not establish that a function
has an instrumentable stack object. The narrow Debian and Ubuntu denominators reflect heavy stripping.

| Ecosystem | Any missing, original | Any C/C++ missing | All C/C++ missing | All vs original | All vs any C/C++ | Missing C/C++ binaries | Missing candidate binaries | Candidate vs all binary |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| PyPI | 706/855 (82.57%) | 704/853 (82.53%) | 621/853 (72.80%) | -9.77 pp | -9.73 pp | 6,069/7,532 (80.58%) | 5,233/6,694 (78.17%) | -2.40 pp |
| npm | 27/75 (36.00%) | 27/75 (36.00%) | 26/75 (34.67%) | -1.33 pp | -1.33 pp | 33/99 (33.33%) | 31/93 (33.33%) | +0.00 pp |
| Maven Central | 146/228 (64.04%) | 139/218 (63.76%) | 99/218 (45.41%) | -18.62 pp | -18.35 pp | 575/1,386 (41.49%) | 538/1,311 (41.04%) | -0.45 pp |
| NuGet | 47/111 (42.34%) | 41/106 (38.68%) | 33/106 (31.13%) | -11.21 pp | -7.55 pp | 152/304 (50.00%) | 128/279 (45.88%) | -4.12 pp |
| RubyGems | 8/29 (27.59%) | 3/19 (15.79%) | 2/19 (10.53%) | -17.06 pp | -5.26 pp | 26/90 (28.89%) | 26/90 (28.89%) | +0.00 pp |
| Homebrew | 297/858 (34.62%) | 194/703 (27.60%) | 13/703 (1.85%) | -32.77 pp | -25.75 pp | 2,033/12,935 (15.72%) | 1,280/11,859 (10.79%) | -4.92 pp |
| conda-forge | 233/995 (23.42%) | 187/917 (20.39%) | 59/917 (6.43%) | -16.98 pp | -13.96 pp | 1,452/9,076 (16.00%) | 1,015/8,611 (11.79%) | -4.21 pp |
| Debian | 37/299 (12.37%) | 2/18 (11.11%) | 1/18 (5.56%) | -6.82 pp | -5.56 pp | 4/59 (6.78%) | 1/55 (1.82%) | -4.96 pp |
| Ubuntu | 39/299 (13.04%) | 2/21 (9.52%) | 1/21 (4.76%) | -8.28 pp | -4.76 pp | 4/81 (4.94%) | 1/78 (1.28%) | -3.66 pp |
| Fedora | 151/300 (50.33%) | 16/51 (31.37%) | 2/51 (3.92%) | -46.41 pp | -27.45 pp | 75/690 (10.87%) | 68/655 (10.38%) | -0.49 pp |
| Alpine (musl) | 52/300 (17.33%) | 34/231 (14.72%) | 3/231 (1.30%) | -16.03 pp | -13.42 pp | 405/5,861 (6.91%) | 88/4,086 (2.15%) | -4.76 pp |

| Ecosystem | Popularity · original any | Popularity · any C/C++ | Popularity · all C/C++ | All vs original |
| --- | --- | --- | --- | --- |
| PyPI | 25,316,643,972/26,925,792,200 (94.02%) | 25,306,607,333/26,915,755,561 (94.02%) | 23,804,871,545/26,915,755,561 (88.44%) | -5.58 pp |
| npm | 134,143,037/520,692,073 (25.76%) | 134,143,037/520,692,073 (25.76%) | 133,038,770/520,692,073 (25.55%) | -0.21 pp |
| Maven Central | 3,521/4,575 (76.96%) | 3,440/4,484 (76.72%) | 2,785/4,484 (62.11%) | -14.85 pp |
| NuGet | 1,754,486,312/4,824,763,510 (36.36%) | 1,623,161,818/4,721,222,854 (34.38%) | 1,414,753,655/4,721,222,854 (29.97%) | -6.40 pp |
| RubyGems | 238,472,762/4,693,874,621 (5.08%) | 104,816,373/4,434,679,212 (2.36%) | 97,914,348/4,434,679,212 (2.21%) | -2.87 pp |
| Homebrew | 78,837,285/232,790,814 (33.87%) | 62,670,545/210,162,815 (29.82%) | 6,662,678/210,162,815 (3.17%) | -30.70 pp |
| conda-forge | 6,133,915,144/21,411,793,690 (28.65%) | 5,524,089,129/20,577,859,671 (26.84%) | 1,824,091,761/20,577,859,671 (8.86%) | -19.78 pp |
| Debian | 9,669,434/77,075,888 (12.55%) | 492,114/4,156,154 (11.84%) | 299,738/4,156,154 (7.21%) | -5.33 pp |
| Ubuntu | 103,015,069/795,683,418 (12.95%) | 5,480,572/55,026,070 (9.96%) | 2,724,061/55,026,070 (4.95%) | -8.00 pp |
| Fedora | 105,176/147,957 (71.09%) | 27,313/33,166 (82.35%) | 5,486/33,166 (16.54%) | -54.54 pp |
| Alpine (musl) | 16,464/51,567 (31.93%) | 12,314/31,214 (39.45%) | 2,806/31,214 (8.99%) | -22.94 pp |

## Classification of missing canaries

<!-- compare-canary-v1 5c2cc96ae9b5f50d2d88b9848a3d43cda31b5fc4570c2b13733a1eabf42b84bb -->

I audited every Fedora package contributing a canary miss and drew 10 packages separately from each of the PyPI, conda-forge and Homebrew missing-canary lists using `random.Random(20261212)` on sorted names. I inspected all their missing headline files. Existing language evidence can classify a file directly. Other files were re-downloaded and verified against the manifest and ELF hashes before sandboxed `objdump -d --no-show-raw-insn`. The disassembly pass is bounded by 500,000 decoded instructions or 36 seconds per file. Scan-only rows and fresh byte checks are counted separately.

- **a** means the executable code inspected shows no local stack address or indexed stack access. It covers stubs, dispatch helpers and data images. It is evidence about emitted code, with no claim about source arrays optimized away.
- **b** means positive evidence of Haskell, Rust, Go, Fortran or a managed/native-code runtime outside ordinary C/C++ instrumentation. Mixed objects can still contain C code.
- **c** requires evidence that a build disabled stack protection. **c?** means a stack address is passed to a known C routine using the matching ABI argument register and the image shows no ordinary guard access in the inspected code. This is evidence of a likely uninstrumented eligible operation. It does not identify the exact flag or rule responsible.
- **u** means the available evidence does not resolve a cause. A recorded symbol absence, a stack frame or an unknown language label alone cannot establish the build flags.

| Ecosystem | Packages audited / gap packages | Fresh ELF checks | a | b | c | c? | u |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Fedora | 151/151 (100.00%) | 266/389 (68.38%) | 208/389 (53.47%) | 123/389 (31.62%) | 1/389 (0.26%) | 20/389 (5.14%) | 37/389 (9.51%) |
| PyPI | 10/706 (1.42%) | 32/32 (100.00%) | 1/32 (3.12%) | 0/32 (0.00%) | 0/32 (0.00%) | 13/32 (40.62%) | 18/32 (56.25%) |
| conda-forge | 10/233 (4.29%) | 24/27 (88.89%) | 4/27 (14.81%) | 3/27 (11.11%) | 0/27 (0.00%) | 1/27 (3.70%) | 19/27 (70.37%) |
| Homebrew | 10/297 (3.37%) | 149/159 (93.71%) | 80/159 (50.31%) | 17/159 (10.69%) | 1/159 (0.63%) | 43/159 (27.04%) | 18/159 (11.32%) |

The Fedora glibc source RPM, SHA-256 `4fc86035b84047b31de4b4ab0e5faa1b79095cb0f95f99b120d3f386954e91c8`, configures strong SSP in `glibc.spec:1369`. The bundled source at `67dd5150c6` explicitly elides the flag for the loader in `elf/Makefile:162–168` via `Makeconfig:966–968`. The loader is a verified build exception within a package that opts into strong SSP. [Fedora glibc source RPM](https://kojipkgs.fedoraproject.org/packages/glibc/2.44/2.fc45/src/glibc-2.44-2.fc45.src.rpm)

<details>
<summary>Fedora · every audited missing-canary ELF</summary>

| Package | Pinned artifact | ELF path | Class | Evidence | Fresh byte check |
| --- | --- | --- | --- | --- | --- |
| R-core | R-core-4.6.2-1.fc45.x86_64.rpm | usr/lib64/R/bin/exec/R | u | 1 stack-address or indexed-stack operations in 83 instructions, no verified qualifying object | yes |
| R-core | R-core-4.6.2-1.fc45.x86_64.rpm | usr/lib64/R/library/splines/libs/splines.so | a | no local stack address or indexed stack access in 646 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/bin/astcanary | u | 1 stack-address or indexed-stack operations in 128 instructions, no verified qualifying object | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/bin/streamplayer | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/libasteriskssl.so.1 | a | no local stack address or indexed stack access in 49 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/app_playtones.so | a | no local stack address or indexed stack access in 167 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/cdr_custom.so | a | no local stack address or indexed stack access in 175 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/cel_custom.so | a | no local stack address or indexed stack access in 173 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/chan_bridge_media.so | a | no local stack address or indexed stack access in 320 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/codec_a_mu.so | a | no local stack address or indexed stack access in 190 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/codec_adpcm.so | a | no local stack address or indexed stack access in 573 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/codec_alaw.so | a | no local stack address or indexed stack access in 168 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/codec_g722.so | a | no local stack address or indexed stack access in 1,637 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/codec_g726.so | a | no local stack address or indexed stack access in 1,040 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/codec_ulaw.so | a | no local stack address or indexed stack access in 168 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/format_g719.so | a | no local stack address or indexed stack access in 367 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/format_g726.so | a | no local stack address or indexed stack access in 831 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/format_g729.so | a | no local stack address or indexed stack access in 330 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/format_ilbc.so | a | no local stack address or indexed stack access in 328 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/format_ogg_speex.so | a | no local stack address or indexed stack access in 564 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/format_siren14.so | a | no local stack address or indexed stack access in 367 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/format_siren7.so | a | no local stack address or indexed stack access in 353 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/format_sln.so | a | no local stack address or indexed stack access in 436 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/format_vox.so | a | no local stack address or indexed stack access in 320 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/func_base64.so | a | no local stack address or indexed stack access in 400 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/func_callcompletion.so | a | no local stack address or indexed stack access in 189 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/func_holdintercept.so | a | no local stack address or indexed stack access in 348 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/func_md5.so | a | no local stack address or indexed stack access in 89 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/func_module.so | a | no local stack address or indexed stack access in 97 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/func_sha1.so | a | no local stack address or indexed stack access in 98 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/func_uri.so | a | no local stack address or indexed stack access in 155 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/func_uuid.so | a | no local stack address or indexed stack access in 69 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/res_ari_device_states.so | a | no local stack address or indexed stack access in 318 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/res_ari_model.so | a | no local stack address or indexed stack access in 22,817 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/res_ari_playbacks.so | a | no local stack address or indexed stack access in 427 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/res_endpoint_stats.so | a | no local stack address or indexed stack access in 362 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/res_mwi_devstate.so | a | no local stack address or indexed stack access in 269 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/res_realtime.so | a | no local stack address or indexed stack access in 622 decoded instructions | yes |
| asterisk | asterisk-24.0.0-1.fc45.x86_64.rpm | usr/lib64/asterisk/modules/res_stasis_answer.so | a | no local stack address or indexed stack access in 178 decoded instructions | yes |
| cairo-gobject | cairo-gobject-1.18.6-1.fc45.x86_64.rpm | usr/lib64/libcairo-gobject.so.2.11806.6 | a | no local stack address or indexed stack access in 1,115 decoded instructions | yes |
| cargo | cargo-1.100.0-1.fc45.x86_64.rpm | usr/bin/cargo | b | Rust, Cargo built from the Fedora rust source RPM | scan/source |
| fontconfig | fontconfig-2.18.4-1.fc45.x86_64.rpm | usr/bin/fc-list | u | 1 stack-address or indexed-stack operations in 384 instructions, no verified qualifying object | yes |
| fontconfig | fontconfig-2.18.4-1.fc45.x86_64.rpm | usr/bin/fc-pattern | u | 1 stack-address or indexed-stack operations in 307 instructions, no verified qualifying object | yes |
| fontconfig | fontconfig-2.18.4-1.fc45.x86_64.rpm | usr/bin/fc-query | u | 1 stack-address or indexed-stack operations in 305 instructions, no verified qualifying object | yes |
| fontconfig | fontconfig-2.18.4-1.fc45.x86_64.rpm | usr/bin/fc-scan | u | 1 stack-address or indexed-stack operations in 334 instructions, no verified qualifying object | yes |
| gambas3-runtime | gambas3-runtime-3.22.1-2.fc45.x86_64.rpm | usr/lib64/gambas3/gb.gui.opengl.so.0.0.0 | a | no local stack address or indexed stack access in 132 decoded instructions | yes |
| gambas3-runtime | gambas3-runtime-3.22.1-2.fc45.x86_64.rpm | usr/lib64/gambas3/gb.gui.qt.ext.so.0.0.0 | a | no local stack address or indexed stack access in 119 decoded instructions | yes |
| gambas3-runtime | gambas3-runtime-3.22.1-2.fc45.x86_64.rpm | usr/lib64/gambas3/gb.gui.qt.opengl.so.0.0.0 | a | no local stack address or indexed stack access in 119 decoded instructions | yes |
| gambas3-runtime | gambas3-runtime-3.22.1-2.fc45.x86_64.rpm | usr/lib64/gambas3/gb.gui.qt.webkit.so.0.0.0 | a | no local stack address or indexed stack access in 111 decoded instructions | yes |
| gambas3-runtime | gambas3-runtime-3.22.1-2.fc45.x86_64.rpm | usr/lib64/gambas3/gb.gui.qt.webview.so.0.0.0 | a | no local stack address or indexed stack access in 119 decoded instructions | yes |
| gambas3-runtime | gambas3-runtime-3.22.1-2.fc45.x86_64.rpm | usr/lib64/gambas3/gb.gui.webview.so.0.0.0 | a | no local stack address or indexed stack access in 126 decoded instructions | yes |
| gambas3-runtime | gambas3-runtime-3.22.1-2.fc45.x86_64.rpm | usr/lib64/gambas3/gb.test.so.0.0.0 | a | no local stack address or indexed stack access in 72 decoded instructions | yes |
| gawk | gawk-5.4.1-1.fc45.x86_64.rpm | usr/lib64/gawk/revtwoway.so | a | no local stack address or indexed stack access in 403 decoded instructions | yes |
| gawk | gawk-5.4.1-1.fc45.x86_64.rpm | usr/libexec/awk/grcat | u | 1 stack-address or indexed-stack operations in 112 instructions, no verified qualifying object | yes |
| gawk | gawk-5.4.1-1.fc45.x86_64.rpm | usr/libexec/awk/pwcat | u | 1 stack-address or indexed-stack operations in 85 instructions, no verified qualifying object | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/bin/gcc-ar | c? | .text · stack address at 0x404a6e in %rsi, stat call at 0x404a7e (2,457 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/bin/gcc-nm | c? | .text · stack address at 0x404a03 in %rsi, stat call at 0x404a13 (2,437 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/bin/gcc-ranlib | c? | .text · stack address at 0x404a23 in %rsi, stat call at 0x404a33 (2,439 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/bin/gcov | c? | _obstack_begin_1@@Base-0x2ca77 · stack address at 0x42e3df in %rdi, sprintf call at 0x42e3ef (114,518 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/bin/gcov-dump | c? | _obstack_begin_1@@Base-0x203b2 · stack address at 0x4258b5 in %rdi, sprintf call at 0x4258c5 (79,185 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/bin/gcov-tool | c? | _obstack_begin_1@@Base-0x20b7b · stack address at 0x426c6b in %rdi, sprintf call at 0x426c7b (83,464 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/bin/lto-dump | c? | _Z11fatal_errormPKcz@@Base · stack address at 0x1142eb1 in %rdi, strncpy call at 0x1142ec2 (500,001 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/bin/x86_64-redhat-linux-gcc-16 | c? | _obstack_begin_1@@Base-0x513ca · stack address at 0x4d8dc0 in %rdi, snprintf call at 0x4d8dd1 (144,723 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/lib/gcc/x86_64-redhat-linux/16/libisl.so.23 | u | 1,840 stack-address or indexed-stack operations in 325,946 instructions, no verified qualifying object | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/libexec/gcc/x86_64-redhat-linux/16/collect2 | c? | _obstack_begin_1@@Base-0x260c1 · stack address at 0x42aba7 in %rdi, sprintf call at 0x42abb7 (88,382 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/libexec/gcc/x86_64-redhat-linux/16/liblto_plugin.so | c? | onload@@Base-0x6240 · stack address at 0x85db in %rdi, strncpy call at 0x85e0 (9,938 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/libexec/gcc/x86_64-redhat-linux/16/lto-wrapper | c? | _obstack_begin_1@@Base-0x3417d · stack address at 0x4b1da8 in %rdi, fread call at 0x4b1db0 (103,070 decoded instructions) | yes |
| gcc | gcc-16.2.1-3.fc45.x86_64.rpm | usr/libexec/gcc/x86_64-redhat-linux/16/lto1 | c? | _Z11fatal_errormPKcz@@Base · stack address at 0x1141c27 in %rdi, strncpy call at 0x1141c38 (500,001 decoded instructions) | yes |
| ghc-OneTuple | ghc-OneTuple-0.4.2.1-13.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSOneTuple-0.4.2.1-4MtM0lqzRLKKDPNaXER0nU-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-QuickCheck | ghc-QuickCheck-2.15.0.1-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSQuickCheck-2.15.0.1-JMhVhcowMXGJyFe8Co1MqH-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-StateVar | ghc-StateVar-1.2.2-20.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSStateVar-1.2.2-Ix7fK74pSlg9B6y4NN87Z9-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-aeson | ghc-aeson-2.2.3.0-13.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSaeson-2.2.3.0-8JywNx21WwfJj8dkPmCJKP-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-array | ghc-array-0.5.8.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSarray-0.5.8.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-assoc | ghc-assoc-1.1.1-10.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSassoc-1.1.1-30BCdn01wuCLUYQedFJHQR-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-async | ghc-async-2.2.6-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSasync-2.2.6-660H6DETTCx6ZQbhx08rV4-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-attoparsec | ghc-attoparsec-0.14.4-17.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSattoparsec-0.14.4-7iaDcDI7bB43DR5vrtkbTE-attoparsec-internal-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-attoparsec | ghc-attoparsec-0.14.4-17.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSattoparsec-0.14.4-LSRiRRjhKavLXaozYdaTgM-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-base | ghc-base-4.20.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSbase-4.20.2.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-base | ghc-base-4.20.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSghc-internal-9.1003.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-base | ghc-base-4.20.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSghc-prim-0.12.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-base | ghc-base-4.20.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSinteger-gmp-1.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-base | ghc-base-4.20.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSrts-1.0.2-ghc9.10.3.so | c? | loadObj@@Base · stack address at 0x4a192 in %rsi, stat call at 0x4a19a (73,939 decoded instructions) | yes |
| ghc-base | ghc-base-4.20.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSrts-1.0.2_debug-ghc9.10.3.so | u | 361 stack-address or indexed-stack operations in 124,230 instructions, no verified qualifying object | yes |
| ghc-base | ghc-base-4.20.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSrts-1.0.2_thr-ghc9.10.3.so | c? | loadObj@@Base · stack address at 0x52922 in %rsi, stat call at 0x5292a (90,023 decoded instructions) | yes |
| ghc-base | ghc-base-4.20.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSrts-1.0.2_thr_debug-ghc9.10.3.so | u | 382 stack-address or indexed-stack operations in 146,560 instructions, no verified qualifying object | yes |
| ghc-base-orphans | ghc-base-orphans-0.9.4-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSbase-orphans-0.9.4-7BfHuMWFviR1vB5XQuLgjl-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-base-prof | ghc-base-prof-4.20.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/ghc-iserv-prof-ghc-9.10.3 | b | Haskell, GHC interpreter executable | scan/source |
| ghc-bifunctors | ghc-bifunctors-5.6.3-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSbifunctors-5.6.3-7WCfw339E5C8BKBzi3kQU4-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-binary | ghc-binary-0.8.9.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSbinary-0.8.9.3-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-bitvec | ghc-bitvec-1.1.5.0-8.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSbitvec-1.1.5.0-AhS0HXjz7497U87uwYveTR-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-blaze-builder | ghc-blaze-builder-0.4.4.1-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSblaze-builder-0.4.4.1-IETbtXv9ANeIFxIssaYex9-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-bytestring | ghc-bytestring-0.12.2.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSbytestring-0.12.2.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-case-insensitive | ghc-case-insensitive-1.2.1.0-26.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHScase-insensitive-1.2.1.0-9dTONcB2C6g1QOYuyl7pZW-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-character-ps | ghc-character-ps-0.1-13.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHScharacter-ps-0.1-IiWcZ0SqaFP8QcsIi2e2nh-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-colour | ghc-colour-2.3.6-20.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHScolour-2.3.6-D7eyWYOF7Vd5VKMTqpDCfA-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-comonad | ghc-comonad-5.0.10-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHScomonad-5.0.10-GF6Oe2kgyK8JOSIfVLwLHW-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/ghc-9.10.3 | b | Haskell, GHC executable and libHS dependency | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/ghc-iserv-dyn-ghc-9.10.3 | b | Haskell, GHC executable and libHS dependency | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/ghc-iserv-ghc-9.10.3 | b | Haskell, GHC interpreter executable | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/ghc-pkg-9.10.3 | b | Haskell, GHC executable and libHS dependency | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/ghc-toolchain-bin-ghc-9.10.3 | b | Haskell, GHC executable and libHS dependency | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/haddock-ghc-9.10.3 | b | Haskell, GHC executable and libHS dependency | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/hp2ps-ghc-9.10.3 | c? | .text · stack address at 0x4084ea in %rsi, strcpy call at 0x4084f0 (4,938 decoded instructions) | yes |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/hpc-ghc-9.10.3 | b | Haskell, GHC executable and libHS dependency | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/hsc2hs-ghc-9.10.3 | b | Haskell, GHC executable and libHS dependency | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/runghc-9.10.3 | b | Haskell, GHC executable and libHS dependency | scan/source |
| ghc-compiler | ghc-compiler-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/bin/unlit-ghc-9.10.3 | c? | .text · stack address at 0x4016ef in %rdi, fgets call at 0x4016fc (585 decoded instructions) | yes |
| ghc-conduit | ghc-conduit-1.3.6.1-5.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSconduit-1.3.6.1-BqsmuygXRmn8TWf1u0T7Ec-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-containers | ghc-containers-0.7-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHScontainers-0.7-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-contravariant | ghc-contravariant-1.5.6-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHScontravariant-1.5.6-HYDHBqbMES15617fCl7QV8-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-data-default | ghc-data-default-0.8.0.2-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSdata-default-0.8.0.2-227NDr7j64H9WeRS9NSDj6-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-data-fix | ghc-data-fix-0.3.4-10.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSdata-fix-0.3.4-8GoUHZFmR6H5LhHbeJ3zc4-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-deepseq | ghc-deepseq-1.5.0.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSdeepseq-1.5.0.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-directory | ghc-directory-1.3.8.5-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSdirectory-1.3.8.5-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-distributive | ghc-distributive-0.6.3-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSdistributive-0.6.3-DQPaf4vuKFi5nvKi6INTIZ-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-dlist | ghc-dlist-1.0-20.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSdlist-1.0-BmFr0f6M71fKPGRfwX2qVS-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-exceptions | ghc-exceptions-0.10.9-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSexceptions-0.10.9-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-filepath | ghc-filepath-1.5.4.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSfilepath-1.5.4.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-generically | ghc-generically-0.1.1-13.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSgenerically-0.1.1-BxjiBLMbYS7EsNDow4WNjK-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-ghc-bignum | ghc-ghc-bignum-1.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSghc-bignum-1.3-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-ghc-boot-th | ghc-ghc-boot-th-9.10.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSghc-boot-th-9.10.3-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-indexed-traversable | ghc-indexed-traversable-0.1.4-9.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSindexed-traversable-0.1.4-HhGzT2d63m8EdLxDIeBOXO-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-indexed-traversable-instances | ghc-indexed-traversable-instances-0.1.2-13.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSindexed-traversable-instances-0.1.2-HLowSnAudpOHKdZL2r1UAk-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-integer-conversion | ghc-integer-conversion-0.1.1-8.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSinteger-conversion-0.1.1-4vgEi5DCIueIOajUkdHDrx-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-integer-logarithms | ghc-integer-logarithms-1.0.5-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSinteger-logarithms-1.0.5-Kd0gsstMnV8L3VrUzzJ6td-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-mono-traversable | ghc-mono-traversable-1.0.21.0-5.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSmono-traversable-1.0.21.0-HoDsW57z0DpKphv1ZGKaGn-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-mtl | ghc-mtl-2.3.1-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSmtl-2.3.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-network | ghc-network-3.2.8.0-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSnetwork-3.2.8.0-EpoT6TF40y6Dph5NPnICp-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-network-uri | ghc-network-uri-2.6.4.2-16.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSnetwork-uri-2.6.4.2-9H6KChunBFhD1rjzeSOVM0-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-os-string | ghc-os-string-2.0.7-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSos-string-2.0.7-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-parsec | ghc-parsec-3.1.18.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSparsec-3.1.18.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-pretty | ghc-pretty-1.1.3.6-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSpretty-1.1.3.6-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-primitive | ghc-primitive-0.9.1.0-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSprimitive-0.9.1.0-CdaaD38w4qB6rrosjqTSfA-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-process | ghc-process-1.6.26.1-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSprocess-1.6.26.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-random | ghc-random-1.2.1.3-8.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSrandom-1.2.1.3-EAvZpIsCyhJF2FhxAE9Wl-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-resourcet | ghc-resourcet-1.3.0-8.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSresourcet-1.3.0-LVNM2Jq6hRtIpDgGgzUu4W-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-scientific | ghc-scientific-0.3.8.1-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSscientific-0.3.8.1-FV9hZrEidtHA4BBopkIRz-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-semialign | ghc-semialign-1.3.1-13.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSsemialign-1.3.1-A2dqjx9LwLhAnbXOFUKX-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-semigroupoids | ghc-semigroupoids-6.0.2-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSsemigroupoids-6.0.2-DCahbQIetib6vIZGx80rul-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-split | ghc-split-0.2.5-8.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSsplit-0.2.5-4FAAZ89dwa5MeHGWTCEHH-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-stm | ghc-stm-2.5.3.1-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSstm-2.5.3.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-streaming-commons | ghc-streaming-commons-0.2.3.1-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSstreaming-commons-0.2.3.1-937nSdV0jeL14PjSESJY6h-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-strict | ghc-strict-0.5.1-6.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSstrict-0.5.1-IdN0ln3lhLKsZStBB6i9f-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-tagged | ghc-tagged-0.8.9-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHStagged-0.8.9-EraSdp0lx7uJnqESyrqLTP-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-template-haskell | ghc-template-haskell-2.22.0.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHStemplate-haskell-2.22.0.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-text | ghc-text-2.1.3-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHStext-2.1.3-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-text-iso8601 | ghc-text-iso8601-0.1.1-13.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHStext-iso8601-0.1.1-JfOCngRDyKXGY0TIZtQTFi-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-text-short | ghc-text-short-0.1.6.1-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHStext-short-0.1.6.1-1WpJcP5tdSk9xL8sHGcIne-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-th-abstraction | ghc-th-abstraction-0.7.2.0-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSth-abstraction-0.7.2.0-HPv2KLw6EHiLyT9CKbQOH5-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-th-compat | ghc-th-compat-0.1.7-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSth-compat-0.1.7-G2CcjlEe1U5tMXwVbi6pm-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-these | ghc-these-1.2.1-9.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSthese-1.2.1-7mljAF64etU4CVCoqkqsT1-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-time | ghc-time-1.12.2-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHStime-1.12.2-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-time-compat | ghc-time-compat-1.9.8-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHStime-compat-1.9.8-LQIo4ycfZir38QXdtk3c7g-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-transformers | ghc-transformers-0.6.1.1-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHStransformers-0.6.1.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-transformers-compat | ghc-transformers-compat-0.7.2-16.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHStransformers-compat-0.7.2-Ae7ETlFaZlOK8cn61TY4Ft-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-typed-process | ghc-typed-process-0.2.13.0-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHStyped-process-0.2.13.0-InUONJTV4BNmEaOhogopZ-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-unix | ghc-unix-2.8.7.0-156.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSunix-2.8.7.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-unliftio-core | ghc-unliftio-core-0.2.1.0-13.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSunliftio-core-0.2.1.0-4w0XdrbbaozL3byKowXR47-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-unordered-containers | ghc-unordered-containers-0.2.20.1-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSunordered-containers-0.2.20.1-L6NxKsF2RqAJYXFlD8aPdL-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-utf8-string | ghc-utf8-string-1.0.2-21.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSutf8-string-1.0.2-4QgsVolsKRD9VpNbFUYpVs-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-uuid-types | ghc-uuid-types-1.0.6-7.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSuuid-types-1.0.6-77X2MM05jy93rcJZxjso3N-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-vector | ghc-vector-0.13.2.0-8.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSvector-0.13.2.0-BBCmvEpFjBb2sDASCTaWZ1-benchmarks-O2-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-vector | ghc-vector-0.13.2.0-8.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSvector-0.13.2.0-IcEG6qxpVPV6k6ubVJ8elJ-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-vector-algorithms | ghc-vector-algorithms-0.9.1.0-8.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSvector-algorithms-0.9.1.0-L7gcnGnC2YYEfteHimGqfj-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-vector-stream | ghc-vector-stream-0.1.0.1-8.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSvector-stream-0.1.0.1-L5IRJehMu456v60fOpKQRk-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-witherable | ghc-witherable-0.5-13.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSwitherable-0.5-KdHs6RMN985AdSpbFI4Yde-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc-zlib | ghc-zlib-0.7.1.1-2.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/libHSzlib-0.7.1.1-I99sa8AEdgn8eHGSLkw63W-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-array | ghc9.10-array-0.5.8.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSarray-0.5.8.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-base | ghc9.10-base-4.20.2.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSbase-4.20.2.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-base | ghc9.10-base-4.20.2.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSghc-internal-9.1003.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-base | ghc9.10-base-4.20.2.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSghc-prim-0.12.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-base | ghc9.10-base-4.20.2.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSinteger-gmp-1.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-base | ghc9.10-base-4.20.2.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSrts-1.0.2-ghc9.10.3.so | c? | loadObj@@Base · stack address at 0x4a192 in %rsi, stat call at 0x4a19a (73,939 decoded instructions) | yes |
| ghc9.10-base | ghc9.10-base-4.20.2.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSrts-1.0.2_debug-ghc9.10.3.so | u | 361 stack-address or indexed-stack operations in 124,230 instructions, no verified qualifying object | yes |
| ghc9.10-base | ghc9.10-base-4.20.2.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSrts-1.0.2_thr-ghc9.10.3.so | c? | loadObj@@Base · stack address at 0x52922 in %rsi, stat call at 0x5292a (90,023 decoded instructions) | yes |
| ghc9.10-base | ghc9.10-base-4.20.2.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSrts-1.0.2_thr_debug-ghc9.10.3.so | u | 382 stack-address or indexed-stack operations in 146,560 instructions, no verified qualifying object | yes |
| ghc9.10-binary | ghc9.10-binary-0.8.9.3-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSbinary-0.8.9.3-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-bytestring | ghc9.10-bytestring-0.12.2.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSbytestring-0.12.2.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-containers | ghc9.10-containers-0.7-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHScontainers-0.7-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-deepseq | ghc9.10-deepseq-1.5.0.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSdeepseq-1.5.0.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-directory | ghc9.10-directory-1.3.8.5-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSdirectory-1.3.8.5-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-exceptions | ghc9.10-exceptions-0.10.9-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSexceptions-0.10.9-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-filepath | ghc9.10-filepath-1.5.4.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSfilepath-1.5.4.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-ghc-bignum | ghc9.10-ghc-bignum-1.3-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSghc-bignum-1.3-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-ghc-boot-th | ghc9.10-ghc-boot-th-9.10.3-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSghc-boot-th-9.10.3-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-mtl | ghc9.10-mtl-2.3.1-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSmtl-2.3.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-os-string | ghc9.10-os-string-2.0.7-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSos-string-2.0.7-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-parsec | ghc9.10-parsec-3.1.18.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSparsec-3.1.18.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-pretty | ghc9.10-pretty-1.1.3.6-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSpretty-1.1.3.6-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-process | ghc9.10-process-1.6.26.1-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSprocess-1.6.26.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-stm | ghc9.10-stm-2.5.3.1-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSstm-2.5.3.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-template-haskell | ghc9.10-template-haskell-2.22.0.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHStemplate-haskell-2.22.0.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-text | ghc9.10-text-2.1.3-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHStext-2.1.3-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-time | ghc9.10-time-1.12.2-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHStime-1.12.2-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-transformers | ghc9.10-transformers-0.6.1.1-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHStransformers-0.6.1.1-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| ghc9.10-unix | ghc9.10-unix-2.8.7.0-15.fc45.x86_64.rpm | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSunix-2.8.7.0-inplace-ghc9.10.3.so | b | Haskell, GHC libHS soname/path | scan/source |
| glib2 | glib2-2.90.1-1.fc45.x86_64.rpm | usr/lib64/libgthread-2.0.so.0.9000.1 | a | no local stack address or indexed stack access in 73 decoded instructions | yes |
| glib2-devel | glib2-devel-2.90.1-1.fc45.x86_64.rpm | usr/bin/gobject-query | u | 1 stack-address or indexed-stack operations in 446 instructions, no verified qualifying object | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/lib64/ld-linux-x86-64.so.2 | c | DW_AT_producer records -fno-stack-protector in a compilation unit · Matching Fedora source RPM elf/Makefile:162–168 elides protection for all rtld routines | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/lib64/libanl.so.1 | a | no local stack address or indexed stack access in 48 decoded instructions | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/lib64/libdl.so.2 | a | no local stack address or indexed stack access in 48 decoded instructions | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/lib64/libmvec.so.1 | u | 555 stack-address or indexed-stack operations in 25,802 instructions, no verified qualifying object | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/lib64/libnss_dns.so.2 | a | no local stack address or indexed stack access in 45 decoded instructions | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/lib64/libnss_files.so.2 | a | no local stack address or indexed stack access in 45 decoded instructions | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/lib64/libpthread.so.0 | a | no local stack address or indexed stack access in 48 decoded instructions | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/lib64/librt.so.1 | a | no local stack address or indexed stack access in 133 decoded instructions | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/lib64/libutil.so.1 | a | no local stack address or indexed stack access in 48 decoded instructions | yes |
| glibc | glibc-2.44-2.fc45.x86_64.rpm | usr/libexec/getconf/XBS5_LP64_OFF64 | u | 1 stack-address or indexed-stack operations in 461 instructions, no verified qualifying object | yes |
| glibc-common | glibc-common-2.44-2.fc45.x86_64.rpm | usr/bin/getconf | u | 1 stack-address or indexed-stack operations in 461 instructions, no verified qualifying object | yes |
| gstreamer1 | gstreamer1-1.28.9-1.fc45.x86_64.rpm | usr/libexec/gstreamer-1.0/gst-completion-helper | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gstreamer1 | gstreamer1-1.28.9-1.fc45.x86_64.rpm | usr/libexec/gstreamer-1.0/gst-ptp-helper | u | 1,867 stack-address or indexed-stack operations in 73,849 instructions, no verified qualifying object | yes |
| gstreamer1-plugins-base | gstreamer1-plugins-base-1.28.9-1.fc45.x86_64.rpm | usr/lib64/gstreamer-1.0/libgstapp.so | a | no local stack address or indexed stack access in 96 decoded instructions | yes |
| gstreamer1-plugins-base | gstreamer1-plugins-base-1.28.9-1.fc45.x86_64.rpm | usr/lib64/gstreamer-1.0/libgstpbtypes.so | a | no local stack address or indexed stack access in 105 decoded instructions | yes |
| harfbuzz | harfbuzz-15.0.0-2.fc45.x86_64.rpm | usr/lib64/libharfbuzz-gobject.so.0.61500.0 | a | no local stack address or indexed stack access in 1,854 decoded instructions | yes |
| java-25-openjdk-headless | java-25-openjdk-headless-25.0.5.1.2-1.1.fc45.x86_64.rpm | usr/lib/jvm/java-25-openjdk/bin/alt-java | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| java-25-openjdk-headless | java-25-openjdk-headless-25.0.5.1.2-1.1.fc45.x86_64.rpm | usr/lib/jvm/java-25-openjdk/bin/java | a | no local stack address or indexed stack access in 174 decoded instructions | yes |
| java-25-openjdk-headless | java-25-openjdk-headless-25.0.5.1.2-1.1.fc45.x86_64.rpm | usr/lib/jvm/java-25-openjdk/bin/keytool | a | no local stack address or indexed stack access in 174 decoded instructions | yes |
| java-25-openjdk-headless | java-25-openjdk-headless-25.0.5.1.2-1.1.fc45.x86_64.rpm | usr/lib/jvm/java-25-openjdk/bin/rmiregistry | a | no local stack address or indexed stack access in 174 decoded instructions | yes |
| java-25-openjdk-headless | java-25-openjdk-headless-25.0.5.1.2-1.1.fc45.x86_64.rpm | usr/lib/jvm/java-25-openjdk/lib/libjsvml.so | u | 577 stack-address or indexed-stack operations in 50,923 instructions, no verified qualifying object | yes |
| java-25-openjdk-headless | java-25-openjdk-headless-25.0.5.1.2-1.1.fc45.x86_64.rpm | usr/lib/jvm/java-25-openjdk/lib/librmi.so | a | no local stack address or indexed stack access in 48 decoded instructions | yes |
| java-25-openjdk-headless | java-25-openjdk-headless-25.0.5.1.2-1.1.fc45.x86_64.rpm | usr/lib/jvm/java-25-openjdk/lib/libsyslookup.so | a | no local stack address or indexed stack access in 51 decoded instructions | yes |
| kf6-kconfig | kf6-kconfig-6.32.0-1.fc45.x86_64.rpm | usr/lib64/qt6/qml/org/kde/config/libKF6ConfigQmlplugin.so | a | no local stack address or indexed stack access in 258 decoded instructions | yes |
| kf6-ki18n | kf6-ki18n-6.32.0-1.fc45.x86_64.rpm | usr/lib64/qt6/qml/org/kde/ki18n/libKF6I18nQmlplugin.so | a | no local stack address or indexed stack access in 258 decoded instructions | yes |
| kf6-kiconthemes | kf6-kiconthemes-6.32.0-1.fc45.x86_64.rpm | usr/lib64/qt6/plugins/kiconthemes6/iconengines/KIconEnginePlugin.so | a | no local stack address or indexed stack access in 240 decoded instructions | yes |
| libgcc | libgcc-16.2.1-3.fc45.x86_64.rpm | lib64/libgcc_s-16-20261029.so.1 | c? | _Unwind_Backtrace@@GCC_3.3 · stack address at 0x27ab1 in %rdi, memset call at 0x27ad7 (34,905 decoded instructions) | yes |
| libgfortran | libgfortran-16.2.1-3.fc45.x86_64.rpm | usr/lib64/libgfortran.so.5.0.0 | b | Scanner language evidence: fortran | scan/source |
| libglvnd-glx | libglvnd-glx-1.7.0-10.fc45.x86_64.rpm | usr/lib64/libGL.so.1.7.0 | a | no local stack address or indexed stack access in 20,756 decoded instructions | yes |
| libglvnd-opengl | libglvnd-opengl-1.7.0-10.fc45.x86_64.rpm | usr/lib64/libOpenGL.so.0.0.0 | a | no local stack address or indexed stack access in 5,890 decoded instructions | yes |
| libgomp | libgomp-16.2.1-3.fc45.x86_64.rpm | usr/lib64/libgomp.so.1.0.0 | u | 29 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| libicu | libicu-78.3-9.fc45.x86_64.rpm | usr/lib64/libicudata.so.78.3 | a | no local stack address or indexed stack access in 45 decoded instructions | yes |
| libreoffice-core | libreoffice-core-26.8.3.1-6.fc45.x86_64.rpm | usr/lib64/libreoffice/program/libchart2apilo.so | a | no local stack address or indexed stack access in 60 decoded instructions | yes |
| libreoffice-core | libreoffice-core-26.8.3.1-6.fc45.x86_64.rpm | usr/lib64/libreoffice/program/libclewlo.so | a | no local stack address or indexed stack access in 577 decoded instructions | yes |
| libreoffice-core | libreoffice-core-26.8.3.1-6.fc45.x86_64.rpm | usr/lib64/libreoffice/program/soffice.bin | u | 1 stack-address or indexed-stack operations in 72 instructions, no verified qualifying object | yes |
| libreoffice-core | libreoffice-core-26.8.3.1-6.fc45.x86_64.rpm | usr/lib64/libreoffice/program/unopkg.bin | u | 1 stack-address or indexed-stack operations in 72 instructions, no verified qualifying object | yes |
| libreoffice-core | libreoffice-core-26.8.3.1-6.fc45.x86_64.rpm | usr/lib64/libreoffice/program/uri-encode | u | 1 stack-address or indexed-stack operations in 109 instructions, no verified qualifying object | yes |
| libstdc++ | libstdc%2B%2B-16.2.1-3.fc45.x86_64.rpm | usr/lib64/libstdc++.so.6.0.36 | c? | _ZSt10unexpectedv@@GLIBCXX_3.4 · stack address at 0x1343ad in %rdi, sprintf call at 0x1343c9 (349,821 decoded instructions) | yes |
| mariadb-connector-c | mariadb-connector-c-3.4.11-1.fc45.x86_64.rpm | usr/lib64/mariadb/plugin/mysql_clear_password.so | a | no local stack address or indexed stack access in 73 decoded instructions | yes |
| mariadb-connector-c | mariadb-connector-c-3.4.11-1.fc45.x86_64.rpm | usr/lib64/mariadb/plugin/zstd.so | a | no local stack address or indexed stack access in 181 decoded instructions | yes |
| ncurses-libs | ncurses-libs-6.6-3.fc45.x86_64.rpm | usr/lib64/libpanel.so.6.6 | a | no local stack address or indexed stack access in 1,614 decoded instructions | yes |
| ncurses-libs | ncurses-libs-6.6-3.fc45.x86_64.rpm | usr/lib64/libpanelw.so.6.6 | a | no local stack address or indexed stack access in 1,614 decoded instructions | yes |
| ocaml | ocaml-5.5.1-1.fc45.x86_64.rpm | usr/bin/ocamlyacc | u | 1 stack-address or indexed-stack operations in 12,019 instructions, no verified qualifying object | yes |
| perl-Encode | perl-Encode-3.24-527.fc45.x86_64.rpm | usr/lib64/perl5/vendor_perl/auto/Encode/Byte/Byte.so | a | no local stack address or indexed stack access in 408 decoded instructions | yes |
| perl-Encode | perl-Encode-3.24-527.fc45.x86_64.rpm | usr/lib64/perl5/vendor_perl/auto/Encode/CN/CN.so | a | no local stack address or indexed stack access in 234 decoded instructions | yes |
| perl-Encode | perl-Encode-3.24-527.fc45.x86_64.rpm | usr/lib64/perl5/vendor_perl/auto/Encode/EBCDIC/EBCDIC.so | a | no local stack address or indexed stack access in 234 decoded instructions | yes |
| perl-Encode | perl-Encode-3.24-527.fc45.x86_64.rpm | usr/lib64/perl5/vendor_perl/auto/Encode/JP/JP.so | a | no local stack address or indexed stack access in 237 decoded instructions | yes |
| perl-Encode | perl-Encode-3.24-527.fc45.x86_64.rpm | usr/lib64/perl5/vendor_perl/auto/Encode/KR/KR.so | a | no local stack address or indexed stack access in 231 decoded instructions | yes |
| perl-Encode | perl-Encode-3.24-527.fc45.x86_64.rpm | usr/lib64/perl5/vendor_perl/auto/Encode/Symbol/Symbol.so | a | no local stack address or indexed stack access in 234 decoded instructions | yes |
| perl-Encode | perl-Encode-3.24-527.fc45.x86_64.rpm | usr/lib64/perl5/vendor_perl/auto/Encode/TW/TW.so | a | no local stack address or indexed stack access in 228 decoded instructions | yes |
| perl-Fcntl | perl-Fcntl-1.20-527.fc45.x86_64.rpm | usr/lib64/perl5/auto/Fcntl/Fcntl.so | a | no local stack address or indexed stack access in 770 decoded instructions | yes |
| php-common | php-common-8.5.13-1.fc45.x86_64.rpm | usr/lib64/php/modules/ctype.so | a | no local stack address or indexed stack access in 756 decoded instructions | yes |
| pipewire-jack-audio-connection-kit-libs | pipewire-jack-audio-connection-kit-libs-1.6.12-1.fc45.x86_64.rpm | usr/lib64/pipewire-0.3/jack/libjacknet.so.0.3.1612 | a | no local stack address or indexed stack access in 132 decoded instructions | yes |
| python3 | python3-3.15.2-1.fc45.x86_64.rpm | usr/bin/python3.15 | u | 1 stack-address or indexed-stack operations in 62 instructions, no verified qualifying object | yes |
| python3-libs | python3-libs-3.15.2-1.fc45.x86_64.rpm | usr/lib64/libpython3.so | a | no local stack address or indexed stack access in 45 decoded instructions | yes |
| python3-libs | python3-libs-3.15.2-1.fc45.x86_64.rpm | usr/lib64/python3.15/lib-dynload/_curses_panel.cpython-315-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 1,030 decoded instructions | yes |
| python3-libs | python3-libs-3.15.2-1.fc45.x86_64.rpm | usr/lib64/python3.15/lib-dynload/_heapq.cpython-315-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 3,147 decoded instructions | yes |
| python3-libs | python3-libs-3.15.2-1.fc45.x86_64.rpm | usr/lib64/python3.15/lib-dynload/_statistics.cpython-315-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 322 decoded instructions | yes |
| python3-numpy | python3-numpy-2.5.5-1.fc45.x86_64.rpm | usr/lib64/python3.15/site-packages/numpy/_core/_operand_flag_tests.cpython-315-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 348 decoded instructions | yes |
| qt5-qtbase-gui | qt5-qtbase-gui-5.15.18-7.fc45.x86_64.rpm | usr/lib64/qt5/plugins/platforms/libqeglfs.so | a | no local stack address or indexed stack access in 216 decoded instructions | yes |
| qt5-qtbase-gui | qt5-qtbase-gui-5.15.18-7.fc45.x86_64.rpm | usr/lib64/qt5/plugins/platforms/libqxcb.so | a | no local stack address or indexed stack access in 244 decoded instructions | yes |
| qt5-qtdeclarative | qt5-qtdeclarative-5.15.18-4.fc45.x86_64.rpm | usr/lib64/qt5/qml/QtQml/libqmlplugin.so | a | no local stack address or indexed stack access in 231 decoded instructions | yes |
| qt5-qtdeclarative | qt5-qtdeclarative-5.15.18-4.fc45.x86_64.rpm | usr/lib64/qt5/qml/QtQml/Models.2/libmodelsplugin.so | a | no local stack address or indexed stack access in 225 decoded instructions | yes |
| qt5-qtdeclarative | qt5-qtdeclarative-5.15.18-4.fc45.x86_64.rpm | usr/lib64/qt5/qml/QtQml/WorkerScript.2/libworkerscriptplugin.so | a | no local stack address or indexed stack access in 225 decoded instructions | yes |
| qt5-qtdeclarative | qt5-qtdeclarative-5.15.18-4.fc45.x86_64.rpm | usr/lib64/qt5/qml/QtQuick/Particles.2/libparticlesplugin.so | a | no local stack address or indexed stack access in 231 decoded instructions | yes |
| qt5-qtdeclarative | qt5-qtdeclarative-5.15.18-4.fc45.x86_64.rpm | usr/lib64/qt5/qml/QtQuick/Shapes/libqmlshapesplugin.so | a | no local stack address or indexed stack access in 231 decoded instructions | yes |
| qt5-qtdeclarative | qt5-qtdeclarative-5.15.18-4.fc45.x86_64.rpm | usr/lib64/qt5/qml/QtQuick.2/libqtquick2plugin.so | a | no local stack address or indexed stack access in 286 decoded instructions | yes |
| qt6-qtbase | qt6-qtbase-6.11.2-4.fc45.x86_64.rpm | usr/lib64/qt6/plugins/networkinformation/libqglib.so | a | no local stack address or indexed stack access in 866 decoded instructions | yes |
| qt6-qtbase-gui | qt6-qtbase-gui-6.11.2-4.fc45.x86_64.rpm | usr/lib64/qt6/plugins/egldeviceintegrations/libqeglfs-kms-integration.so | a | no local stack address or indexed stack access in 234 decoded instructions | yes |
| qt6-qtbase-gui | qt6-qtbase-gui-6.11.2-4.fc45.x86_64.rpm | usr/lib64/qt6/plugins/platforms/libqeglfs.so | a | no local stack address or indexed stack access in 243 decoded instructions | yes |
| qt6-qtbase-gui | qt6-qtbase-gui-6.11.2-4.fc45.x86_64.rpm | usr/lib64/qt6/plugins/platforms/libqwayland.so | a | no local stack address or indexed stack access in 269 decoded instructions | yes |
| qt6-qtbase-gui | qt6-qtbase-gui-6.11.2-4.fc45.x86_64.rpm | usr/lib64/qt6/plugins/platforms/libqxcb.so | a | no local stack address or indexed stack access in 261 decoded instructions | yes |
| qt6-qtbase-gui | qt6-qtbase-gui-6.11.2-4.fc45.x86_64.rpm | usr/lib64/qt6/plugins/wayland-shell-integration/libwl-shell-plugin.so | a | no local stack address or indexed stack access in 234 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/Qt/labs/StyleKit/liblabsstylekitplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/Qt/labs/StyleKit/impl/liblabsstylekitimplplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/Qt/labs/animation/liblabsanimationplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/Qt/labs/folderlistmodel/libqmlfolderlistmodelplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/Qt/labs/platform/liblabsplatformplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/Qt/labs/qmlmodels/liblabsmodelsplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/Qt/labs/settings/libqmlsettingsplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/Qt/labs/synchronizer/liblabssynchronizerplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/Qt/labs/wavefrontmesh/libqmlwavefrontmeshplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtCore/libqtqmlcoreplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtNetwork/libqmlnetworkplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQml/libqmlplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQml/Models/libmodelsplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQml/WorkerScript/libworkerscriptplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQml/XmlListModel/libqmlxmllistmodelplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/libqtquick2plugin.so | a | no local stack address or indexed stack access in 260 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Basic/libqtquickcontrols2basicstyleplugin.so | a | no local stack address or indexed stack access in 294 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Basic/impl/libqtquickcontrols2basicstyleimplplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/FluentWinUI3/impl/libqtquickcontrols2fluentwinui3styleimplplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Fusion/libqtquickcontrols2fusionstyleplugin.so | a | no local stack address or indexed stack access in 294 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Fusion/impl/libqtquickcontrols2fusionstyleimplplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Imagine/libqtquickcontrols2imaginestyleplugin.so | a | no local stack address or indexed stack access in 294 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Imagine/impl/libqtquickcontrols2imaginestyleimplplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Material/libqtquickcontrols2materialstyleplugin.so | a | no local stack address or indexed stack access in 303 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Material/impl/libqtquickcontrols2materialstyleimplplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Universal/libqtquickcontrols2universalstyleplugin.so | a | no local stack address or indexed stack access in 303 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/Universal/impl/libqtquickcontrols2universalstyleimplplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Controls/impl/libqtquickcontrols2implplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Dialogs/libqtquickdialogsplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Dialogs/quickimpl/libqtquickdialogs2quickimplplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Effects/libeffectsplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Layouts/libqquicklayoutsplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/LocalStorage/libqmllocalstorageplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Particles/libparticlesplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Shapes/libqmlshapesplugin.so | a | no local stack address or indexed stack access in 260 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Shapes/DesignHelpers/libqtquickshapesdesignhelpersplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Templates/libqtquicktemplates2plugin.so | a | no local stack address or indexed stack access in 328 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/VectorImage/libqquickvectorimageplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/VectorImage/Helpers/libqquickvectorimagehelpersplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtQuick/Window/libquickwindowplugin.so | a | no local stack address or indexed stack access in 337 decoded instructions | yes |
| qt6-qtdeclarative | qt6-qtdeclarative-6.11.2-3.fc45.x86_64.rpm | usr/lib64/qt6/qml/QtTest/libquicktestplugin.so | a | no local stack address or indexed stack access in 256 decoded instructions | yes |
| root-core | root-core-6.40.04-7.fc45.x86_64.rpm | usr/lib64/root/libNew.so.6.40.04 | a | no local stack address or indexed stack access in 452 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/continuation.so | a | no local stack address or indexed stack access in 54 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/fcntl.so | a | no local stack address or indexed stack access in 163 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/digest/bubblebabble.so | u | 1 stack-address or indexed-stack operations in 282 instructions, no verified qualifying object | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/big5.so | a | no local stack address or indexed stack access in 273 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/cesu_8.so | a | no local stack address or indexed stack access in 442 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/cp949.so | a | no local stack address or indexed stack access in 188 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/emacs_mule.so | a | no local stack address or indexed stack access in 288 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/encdb.so | a | no local stack address or indexed stack access in 521 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/euc_jp.so | a | no local stack address or indexed stack access in 572 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/euc_kr.so | a | no local stack address or indexed stack access in 197 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/euc_tw.so | a | no local stack address or indexed stack access in 232 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/gb18030.so | a | no local stack address or indexed stack access in 505 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/gb2312.so | a | no local stack address or indexed stack access in 48 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/gbk.so | a | no local stack address or indexed stack access in 188 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_1.so | a | no local stack address or indexed stack access in 305 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_10.so | a | no local stack address or indexed stack access in 221 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_11.so | a | no local stack address or indexed stack access in 63 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_13.so | a | no local stack address or indexed stack access in 231 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_14.so | a | no local stack address or indexed stack access in 252 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_15.so | a | no local stack address or indexed stack access in 233 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_16.so | a | no local stack address or indexed stack access in 238 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_2.so | a | no local stack address or indexed stack access in 217 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_3.so | a | no local stack address or indexed stack access in 255 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_4.so | a | no local stack address or indexed stack access in 230 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_5.so | a | no local stack address or indexed stack access in 164 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_6.so | a | no local stack address or indexed stack access in 63 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_7.so | a | no local stack address or indexed stack access in 203 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_8.so | a | no local stack address or indexed stack access in 63 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/iso_8859_9.so | a | no local stack address or indexed stack access in 255 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/koi8_r.so | a | no local stack address or indexed stack access in 98 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/koi8_u.so | a | no local stack address or indexed stack access in 98 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/shift_jis.so | a | no local stack address or indexed stack access in 507 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/utf_16be.so | a | no local stack address or indexed stack access in 220 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/utf_16le.so | a | no local stack address or indexed stack access in 206 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/utf_32be.so | a | no local stack address or indexed stack access in 154 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/utf_32le.so | a | no local stack address or indexed stack access in 152 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/windows_1250.so | a | no local stack address or indexed stack access in 222 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/windows_1251.so | a | no local stack address or indexed stack access in 199 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/windows_1252.so | a | no local stack address or indexed stack access in 225 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/windows_1253.so | a | no local stack address or indexed stack access in 218 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/windows_1254.so | a | no local stack address or indexed stack access in 268 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/windows_1257.so | a | no local stack address or indexed stack access in 255 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/windows_31j.so | a | no local stack address or indexed stack access in 507 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/big5.so | a | no local stack address or indexed stack access in 70 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/cesu_8.so | a | no local stack address or indexed stack access in 126 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/chinese.so | a | no local stack address or indexed stack access in 58 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/ebcdic.so | a | no local stack address or indexed stack access in 54 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/emoji.so | a | no local stack address or indexed stack access in 74 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/emoji_iso2022_kddi.so | a | no local stack address or indexed stack access in 182 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/emoji_sjis_docomo.so | a | no local stack address or indexed stack access in 54 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/emoji_sjis_kddi.so | a | no local stack address or indexed stack access in 54 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/emoji_sjis_softbank.so | a | no local stack address or indexed stack access in 54 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/escape.so | a | no local stack address or indexed stack access in 88 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/gb18030.so | a | no local stack address or indexed stack access in 234 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/gbk.so | a | no local stack address or indexed stack access in 54 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/iso2022.so | a | no local stack address or indexed stack access in 556 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/japanese.so | a | no local stack address or indexed stack access in 120 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/japanese_euc.so | a | no local stack address or indexed stack access in 66 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/japanese_sjis.so | a | no local stack address or indexed stack access in 58 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/korean.so | a | no local stack address or indexed stack access in 58 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/single_byte.so | a | no local stack address or indexed stack access in 270 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/transdb.so | a | no local stack address or indexed stack access in 858 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/enc/trans/utf_16_32.so | a | no local stack address or indexed stack access in 873 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/io/wait.so | a | no local stack address or indexed stack access in 48 decoded instructions | yes |
| ruby-libs | ruby-libs-4.0.10-41.fc45.x86_64.rpm | usr/lib64/ruby/rbconfig/sizeof.so | a | no local stack address or indexed stack access in 1,275 decoded instructions | yes |
| rust | rust-1.100.0-1.fc45.x86_64.rpm | usr/bin/rustc | b | Scanner language evidence: rust | scan/source |
| rust | rust-1.100.0-1.fc45.x86_64.rpm | usr/bin/rustdoc | b | Scanner language evidence: rust | scan/source |
| rust | rust-1.100.0-1.fc45.x86_64.rpm | usr/libexec/rust-analyzer-proc-macro-srv | b | Scanner language evidence: rust | scan/source |
| systemd | systemd-262.2-1.fc45.x86_64.rpm | usr/lib/systemd/systemd-user-sessions | u | 1 stack-address or indexed-stack operations in 149 instructions, no verified qualifying object | yes |
| systemd | systemd-262.2-1.fc45.x86_64.rpm | usr/lib/systemd/system-generators/systemd-factory-reset-generator | u | 1 stack-address or indexed-stack operations in 177 instructions, no verified qualifying object | yes |
| tcl | tcl-9.0.4-1.fc45.x86_64.rpm | usr/bin/tclsh9.0 | u | 3 stack-address or indexed-stack operations in 97 instructions, no verified qualifying object | yes |
| texlive-kpathsea | texlive-kpathsea-svn77861-114.fc45.x86_64.rpm | usr/bin/kpseaccess | u | 1 stack-address or indexed-stack operations in 165 instructions, no verified qualifying object | yes |
| util-linux | util-linux-2.42.4-1.fc45.x86_64.rpm | usr/bin/exch | u | 1 stack-address or indexed-stack operations in 233 instructions, no verified qualifying object | yes |
| util-linux | util-linux-2.42.4-1.fc45.x86_64.rpm | usr/bin/findfs | u | 1 stack-address or indexed-stack operations in 314 instructions, no verified qualifying object | yes |
| util-linux | util-linux-2.42.4-1.fc45.x86_64.rpm | usr/bin/pivot_root | u | 1 stack-address or indexed-stack operations in 314 instructions, no verified qualifying object | yes |
| util-linux | util-linux-2.42.4-1.fc45.x86_64.rpm | usr/bin/rev | u | 1 stack-address or indexed-stack operations in 512 instructions, no verified qualifying object | yes |

</details>

<details>
<summary>PyPI · every audited missing-canary ELF</summary>

| Package | Pinned artifact | ELF path | Class | Evidence | Fresh byte check |
| --- | --- | --- | --- | --- | --- |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/analysis/encore/cutils.cpython-314-x86_64-linux-gnu.so | u | 42 stack-address or indexed-stack operations in 7,783 instructions, no verified qualifying object | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/analysis/encore/clustering/affinityprop.cpython-314-x86_64-linux-gnu.so | u | 95 stack-address or indexed-stack operations in 21,362 instructions, no verified qualifying object | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/analysis/encore/dimensionality_reduction/stochasticproxembed.cpython-314-x86_64-linux-gnu.so | u | 57 stack-address or indexed-stack operations in 11,702 instructions, no verified qualifying object | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/coordinates/timestep.cpython-314-x86_64-linux-gnu.so | u | 241 stack-address or indexed-stack operations in 37,666 instructions, no verified qualifying object | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/_augment.cpython-314-x86_64-linux-gnu.so | c? | _ZL30__pyx_memoryview_copy_contents18__Pyx_memviewsliceS_iii · stack address at 0x1b9d3 in %rdi, memset call at 0x1b9e4 (48,606 decoded instructions) | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/_cutil.cpython-314-x86_64-linux-gnu.so | c? | _ZL19__pyx_memview_sliceP20__pyx_memoryview_objP7_object · stack address at 0x21404 in %rdi, memcpy call at 0x21412 (58,285 decoded instructions) | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/_transformations.cpython-314-x86_64-linux-gnu.so | u | 167 stack-address or indexed-stack operations in 17,197 instructions, no verified qualifying object | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/c_distances.cpython-314-x86_64-linux-gnu.so | c? | __pyx_memview_slice · stack address at 0x2b484 in %rdi, memcpy call at 0x2b492 (69,421 decoded instructions) | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/c_distances_openmp.cpython-314-x86_64-linux-gnu.so | u | 302 stack-address or indexed-stack operations in 25,325 instructions, no verified qualifying object | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/nsgrid.cpython-314-x86_64-linux-gnu.so | c? | _ZL32__pyx_getprop___pyx_memoryview_TP7_objectPv · stack address at 0x1dbb4 in %rdi, memcpy call at 0x1dbbc (61,579 decoded instructions) | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/qcprot.cpython-314-x86_64-linux-gnu.so | c? | __pyx_memview_slice · stack address at 0x250e4 in %rdi, memcpy call at 0x250f2 (56,939 decoded instructions) | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/formats/cython_util.cpython-314-x86_64-linux-gnu.so | c? | __pyx_memoryview_copy_contents · stack address at 0x1b593 in %rdi, memset call at 0x1b5a4 (40,478 decoded instructions) | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/formats/libdcd.cpython-314-x86_64-linux-gnu.so | c? | __pyx_memview_slice · stack address at 0x25c04 in %rdi, memcpy call at 0x25c12 (69,178 decoded instructions) | yes |
| mdanalysis | mdanalysis-2.11.0-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | MDAnalysis/lib/formats/libmdaxdr.cpython-314-x86_64-linux-gnu.so | c? | __pyx_memview_slice · stack address at 0x277e4 in %rdi, memcpy call at 0x277f2 (80,565 decoded instructions) | yes |
| ndindex | ndindex-1.10.1-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | ndindex/_slice.cpython-314-x86_64-linux-gnu.so | u | 66 stack-address or indexed-stack operations in 9,963 instructions, no verified qualifying object | yes |
| ndindex | ndindex-1.10.1-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | ndindex/_tuple.cpython-314-x86_64-linux-gnu.so | u | 81 stack-address or indexed-stack operations in 15,296 instructions, no verified qualifying object | yes |
| mooncake-transfer-engine-cuda13 | mooncake_transfer_engine_cuda13-0.3.14-cp314-cp314-manylinux_2_28_x86_64.whl | mooncake/_fast_copy.cpython-314-x86_64-linux-gnu.so | u | 6 stack-address or indexed-stack operations in 699 instructions, no verified qualifying object | yes |
| mooncake-transfer-engine-cuda13 | mooncake_transfer_engine_cuda13-0.3.14-cp314-cp314-manylinux_2_28_x86_64.whl | mooncake/libasio.so | c? | _ZN4asio6detail26eventfd_select_interrupter5resetEv · stack address at 0x288ed in %rsi, read call at 0x288f0 (32,285 decoded instructions) | yes |
| mooncake-transfer-engine-cuda13 | mooncake_transfer_engine_cuda13-0.3.14-cp314-cp314-manylinux_2_28_x86_64.whl | mooncake/libmooncake_pg_device.so | u | 801 stack-address or indexed-stack operations in 9,418 instructions, no verified qualifying object | yes |
| mooncake-transfer-engine-cuda13 | mooncake_transfer_engine_cuda13-0.3.14-cp314-cp314-manylinux_2_28_x86_64.whl | mooncake/nvlink_allocator.so | u | 26 stack-address or indexed-stack operations in 887 instructions, no verified qualifying object | yes |
| confluent-kafka | confluent_kafka-4.4.0b2.dev2-cp313-cp313-manylinux_2_28_x86_64.whl | _confluentkafka.cpython-313-x86_64-linux-gnu.so | u | 3,282 stack-address or indexed-stack operations in 57,162 instructions, no verified qualifying object | yes |
| fastavro | fastavro-1.14.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | fastavro/_logical_readers.cpython-315-x86_64-linux-gnu.so | u | 197 stack-address or indexed-stack operations in 16,918 instructions, no verified qualifying object | yes |
| fastavro | fastavro-1.14.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | fastavro/_logical_writers.cpython-315-x86_64-linux-gnu.so | u | 181 stack-address or indexed-stack operations in 25,169 instructions, no verified qualifying object | yes |
| fastavro | fastavro-1.14.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | fastavro/_read.cpython-315-x86_64-linux-gnu.so | u | 729 stack-address or indexed-stack operations in 68,878 instructions, no verified qualifying object | yes |
| fastavro | fastavro-1.14.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | fastavro/_schema.cpython-315-x86_64-linux-gnu.so | u | 342 stack-address or indexed-stack operations in 50,409 instructions, no verified qualifying object | yes |
| fastavro | fastavro-1.14.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | fastavro/_validation.cpython-315-x86_64-linux-gnu.so | u | 124 stack-address or indexed-stack operations in 20,009 instructions, no verified qualifying object | yes |
| fastavro | fastavro-1.14.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | fastavro/_write.cpython-315-x86_64-linux-gnu.so | c? | __pyx_memoryview_copy_contents · stack address at 0x2a644 in %rdi, memset call at 0x2a654 (81,531 decoded instructions) | yes |
| zxing-cpp | zxing_cpp-3.2.2-cp315-cp315t-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl | zxingcpp/zxingcpp.cpython-315t-x86_64-linux-gnu.so | c? | _ZNSt11__copy_moveILb0ELb1ESt26random_access_iterator_tagE8__copy_mIKN5ZXing13BarcodeFormatES4_EEPT0_PT_S9_S7_@@Base · stack address at 0x47623 in %rsi, memcpy call at 0x4762a (296,843 decoded instructions) | yes |
| uamqp | uamqp-1.6.11-cp313-cp313-manylinux_2_17_x86_64.manylinux2014_x86_64.whl | uamqp/c_uamqp.cpython-313-x86_64-linux-gnu.so | c? | initiate_socket_connection · stack address at 0x2e6ed2 in %rdi, memcpy call at 0x2e6ed7 (500,001 decoded instructions) | yes |
| python-fcl | python_fcl-0.7.0.11-cp314-cp314-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl | fcl/fcl.cpython-314-x86_64-linux-gnu.so | c? | _ZL30__pyx_memoryview_copy_contents18__Pyx_memviewsliceS_iii · stack address at 0x3f911 in %rdi, memset call at 0x3f927 (92,884 decoded instructions) | yes |
| tree-sitter-toml | tree_sitter_toml-0.7.0-cp39-abi3-manylinux_2_5_x86_64.manylinux1_x86_64.manylinux_2_17_x86_64.manylinux2014_x86_64.whl | tree_sitter_toml/_binding.abi3.so | a | no local stack address or indexed stack access in 2,413 decoded instructions | yes |
| selectolax | selectolax-1.0.2-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl | selectolax/lexbor.cpython-315-x86_64-linux-gnu.so | u | 1,332 stack-address or indexed-stack operations in 221,850 instructions, no verified qualifying object | yes |

</details>

<details>
<summary>conda-forge · every audited missing-canary ELF</summary>

| Package | Pinned artifact | ELF path | Class | Evidence | Fresh byte check |
| --- | --- | --- | --- | --- | --- |
| krb5 | krb5-1.22.3-hb05ad87_1.conda | bin/kpasswd | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| krb5 | krb5-1.22.3-hb05ad87_1.conda | bin/kvno | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| krb5 | krb5-1.22.3-hb05ad87_1.conda | bin/sclient | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| krb5 | krb5-1.22.3-hb05ad87_1.conda | bin/sim_client | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| krb5 | krb5-1.22.3-hb05ad87_1.conda | sbin/sim_server | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| krb5 | krb5-1.22.3-hb05ad87_1.conda | sbin/sserver | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| libbrotlienc | libbrotlienc-1.2.1-h018ffa1_1.conda | lib/libbrotlienc.so.1.2.1 | u | 199 stack-address or indexed-stack operations in 96,579 instructions, no verified qualifying object | yes |
| libadios2 | libadios2-2.13.0-nompi_hfb4c3b8_1.conda | lib/libadios2_perfstubs.so.2.13.0 | a | no local stack address or indexed stack access in 633 decoded instructions | yes |
| dbus | dbus-1.16.2-he8c428d_2.conda | bin/dbus-uuidgen | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| xlwings | xlwings-0.37.17-py313h2887f01_0.conda | lib/python3.13/site-packages/xlwings/xlwingslib.cpython-313-x86_64-linux-gnu.so | b | Scanner language evidence: rust | scan/source |
| watchfiles | watchfiles-1.3.0-ha65546b_2.conda | site-packages/watchfiles/_rust_notify.abi3.so | b | Scanner language evidence: rust | scan/source |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | bin/msgattrib | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | bin/msgcat | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | bin/msgcomm | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | bin/msgconv | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | bin/msgen | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | bin/msgexec | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | bin/msgpre | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | bin/msguniq | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | bin/recode-sr-latin | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gettext-tools | gettext-tools-1.0-h3f4dcc1_1.conda | libexec/gettext/hostname | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| py-lief | py-lief-1.0.0-py315h37aa397_7.conda | lib/python3.15/site-packages/lief/_lief.so | c? | PyInit__lief@@Base-0x16330 · stack address at 0x6cf37 in %rsi, memcpy call at 0x6cf3a (500,001 decoded instructions) | yes |
| openmpi | openmpi-5.0.11-hae23742_4.conda | lib/libmpi_usempi_ignore_tkr.so.40.40.1 | b | Scanner language evidence: fortran | scan/source |
| libnl | libnl-3.11.0-hb03c661_1.conda | bin/nl-link-enslave | a | no local stack address or indexed stack access in 166 decoded instructions | yes |
| libnl | libnl-3.11.0-hb03c661_1.conda | bin/nl-link-name2ifindex | a | no local stack address or indexed stack access in 134 decoded instructions | yes |
| libnl | libnl-3.11.0-hb03c661_1.conda | bin/nl-link-release | a | no local stack address or indexed stack access in 152 decoded instructions | yes |
| libnl | libnl-3.11.0-hb03c661_1.conda | bin/nl-monitor | u | 1 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |

</details>

<details>
<summary>Homebrew · every audited missing-canary ELF</summary>

| Package | Pinned artifact | ELF path | Class | Evidence | Fresh byte check |
| --- | --- | --- | --- | --- | --- |
| libx11 | libx11-1.8.14.x86_64_linux.bottle.tar.gz | libx11/1.8.14/lib/libX11-xcb.so.1.0.0 | a | no local stack address or indexed stack access in 55 decoded instructions | yes |
| mono | mono-6.14.1.x86_64_linux.bottle.4.tar.gz | mono/6.14.1/bin/mono-hang-watchdog | a | no local stack address or indexed stack access in 115 decoded instructions | yes |
| mono | mono-6.14.1.x86_64_linux.bottle.4.tar.gz | mono/6.14.1/lib/mono/4.5/Microsoft.CodeAnalysis.CSharp.dll.so | b | Mono AOT image, mono_aot_file_info in .dynstr | yes |
| mono | mono-6.14.1.x86_64_linux.bottle.4.tar.gz | mono/6.14.1/lib/mono/4.5/Microsoft.CodeAnalysis.dll.so | b | Mono AOT image, mono_aot_file_info in .dynstr | yes |
| mono | mono-6.14.1.x86_64_linux.bottle.4.tar.gz | mono/6.14.1/lib/mono/4.5/System.Collections.Immutable.dll.so | b | Mono AOT image, mono_aot_file_info in .dynstr | yes |
| mono | mono-6.14.1.x86_64_linux.bottle.4.tar.gz | mono/6.14.1/lib/mono/4.5/System.Reflection.Metadata.dll.so | b | Mono AOT image, mono_aot_file_info in .dynstr | yes |
| mono | mono-6.14.1.x86_64_linux.bottle.4.tar.gz | mono/6.14.1/lib/mono/4.5/csc.exe.so | b | Mono AOT image, mono_aot_file_info in .dynstr | yes |
| mono | mono-6.14.1.x86_64_linux.bottle.4.tar.gz | mono/6.14.1/lib/mono/4.5/mcs.exe.so | b | Mono AOT image, mono_aot_file_info in .dynstr | yes |
| mono | mono-6.14.1.x86_64_linux.bottle.4.tar.gz | mono/6.14.1/lib/mono/4.5/mscorlib.dll.so | b | Mono AOT image, mono_aot_file_info in .dynstr | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/bin/mlir-translate | a | no local stack address or indexed stack access in 99 decoded instructions | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libRemarks.so.23.1 | a | no local stack address or indexed stack access in 49 decoded instructions | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libarcher.so | u | 41 stack-address or indexed-stack operations in 4,214 instructions, no verified qualifying object | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libc++.so.1.0 | c? | _ZNSt3__136_Floating_to_chars_general_precisionB9nqe230107IfEENS_15to_chars_resultEPcS2_T_i · stack address at 0x5193d in %rsi, memcpy call at 0x51948 (133,930 decoded instructions) | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libc++abi.so.1.0 | c? | _ZNK12_GLOBAL__N_116itanium_demangle16FloatLiteralImplIfE9printLeftERNS0_12OutputBufferE · stack address at 0x26789 in %rdi, snprintf call at 0x26793 (38,698 decoded instructions) | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libmlir_arm_runner_utils.so.23.1 | a | no local stack address or indexed stack access in 109 decoded instructions | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libmlir_arm_sme_abi_stubs.so.23.1 | a | no local stack address or indexed stack access in 74 decoded instructions | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libmlir_float16_utils.so.23.1 | a | no local stack address or indexed stack access in 228 decoded instructions | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libomp.so | c? | __kmp_expand_file_name · stack address at 0x6b3ae in %rdi, gethostname call at 0x6b3b3 (175,984 decoded instructions) | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libompd.so | u | 554 stack-address or indexed-stack operations in 9,553 instructions, no verified qualifying object | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/libunwind.so.1.0 | u | 150 stack-address or indexed-stack operations in 6,383 instructions, no verified qualifying object | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.asan-x86_64.so | u | 8,646 stack-address or indexed-stack operations in 240,638 instructions, no verified qualifying object | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.dyndd-x86_64.so | u | 427 stack-address or indexed-stack operations in 42,272 instructions, no verified qualifying object | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.hwasan-x86_64.so | u | 972 stack-address or indexed-stack operations in 81,451 instructions, no verified qualifying object | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.hwasan_aliases-x86_64.so | u | 972 stack-address or indexed-stack operations in 83,968 instructions, no verified qualifying object | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.memprof-x86_64.so | u | 832 stack-address or indexed-stack operations in 99,176 instructions, no verified qualifying object | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.nsan-x86_64.so | c? | _Z7checkFTIfdEiT_T0_N6__nsan10CheckTypeTEm · stack address at 0x35695 in %rdi, snprintf call at 0x356a3 (58,722 decoded instructions) | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.scudo_standalone-x86_64.so | c? | _ZN12_GLOBAL__N_114sigSegvHandlerEiP9siginfo_tPv · stack address at 0x3a08 in %rdi, snprintf call at 0x3a19 (16,698 decoded instructions) | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.tsan-x86_64.so | u | 1600 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.ubsan_minimal-x86_64.so | u | 9 stack-address or indexed-stack operations in 737 instructions, no verified qualifying object | yes |
| llvm | llvm-23.1.7_1.x86_64_linux.bottle.tar.gz | llvm/23.1.7_1/lib/clang/23/lib/linux/libclang_rt.ubsan_standalone-x86_64.so | u | 608 stack-address or indexed-stack operations in 46,154 instructions, no verified qualifying object | yes |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/Cryptodome/Cipher/_ARC4.abi3-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 193 decoded instructions | yes |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/Cryptodome/Cipher/_pkcs1_decode.abi3-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 577 decoded instructions | yes |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/Cryptodome/Cipher/_raw_aes.abi3-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 2,272 decoded instructions | yes |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/Cryptodome/Cipher/_raw_cfb.abi3-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 331 decoded instructions | yes |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/Cryptodome/Cipher/_raw_ecb.abi3-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 98 decoded instructions | yes |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/Cryptodome/Protocol/_scrypt.abi3-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 257 decoded instructions | yes |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/Cryptodome/Util/_strxor.abi3-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 71 decoded instructions | yes |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/cbor2/_cbor2.cpython-315-x86_64-linux-gnu.so | b | Scanner language evidence: rust | scan/source |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/markupsafe/_speedups.cpython-315-x86_64-linux-gnu.so | a | no local stack address or indexed stack access in 551 decoded instructions | yes |
| esphome | esphome-2026.11.2.x86_64_linux.bottle.tar.gz | esphome/2026.11.2/libexec/lib/python3.15/site-packages/resvg_py/resvg_py.abi3t-x86_64-linux-gnu.so | b | Scanner language evidence: rust | scan/source |
| go-task | go-task-3.55.0.x86_64_linux.bottle.tar.gz | go-task/3.55.0/bin/task | b | Scanner language evidence: go | scan/source |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/continuation.so | a | no local stack address or indexed stack access in 53 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/fcntl.so | a | no local stack address or indexed stack access in 159 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/digest/bubblebabble.so | u | 1 stack-address or indexed-stack operations in 277 instructions, no verified qualifying object | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/big5.so | a | no local stack address or indexed stack access in 248 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/cesu_8.so | a | no local stack address or indexed stack access in 435 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/cp949.so | a | no local stack address or indexed stack access in 169 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/emacs_mule.so | a | no local stack address or indexed stack access in 292 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/encdb.so | a | no local stack address or indexed stack access in 580 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/euc_jp.so | a | no local stack address or indexed stack access in 563 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/euc_kr.so | a | no local stack address or indexed stack access in 164 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/euc_tw.so | a | no local stack address or indexed stack access in 200 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/gb18030.so | a | no local stack address or indexed stack access in 559 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/gb2312.so | a | no local stack address or indexed stack access in 48 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/gbk.so | a | no local stack address or indexed stack access in 169 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_1.so | a | no local stack address or indexed stack access in 313 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_10.so | a | no local stack address or indexed stack access in 235 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_11.so | a | no local stack address or indexed stack access in 63 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_13.so | a | no local stack address or indexed stack access in 244 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_14.so | a | no local stack address or indexed stack access in 258 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_15.so | a | no local stack address or indexed stack access in 257 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_16.so | a | no local stack address or indexed stack access in 264 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_2.so | a | no local stack address or indexed stack access in 235 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_3.so | a | no local stack address or indexed stack access in 271 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_4.so | a | no local stack address or indexed stack access in 247 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_5.so | a | no local stack address or indexed stack access in 167 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_6.so | a | no local stack address or indexed stack access in 63 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_7.so | a | no local stack address or indexed stack access in 195 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_8.so | a | no local stack address or indexed stack access in 63 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/iso_8859_9.so | a | no local stack address or indexed stack access in 265 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/koi8_r.so | a | no local stack address or indexed stack access in 96 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/koi8_u.so | a | no local stack address or indexed stack access in 96 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/shift_jis.so | a | no local stack address or indexed stack access in 489 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/utf_16be.so | a | no local stack address or indexed stack access in 218 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/utf_16le.so | a | no local stack address or indexed stack access in 205 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/utf_32be.so | a | no local stack address or indexed stack access in 159 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/utf_32le.so | a | no local stack address or indexed stack access in 158 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/windows_1250.so | a | no local stack address or indexed stack access in 241 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/windows_1251.so | a | no local stack address or indexed stack access in 199 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/windows_1252.so | a | no local stack address or indexed stack access in 245 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/windows_1253.so | a | no local stack address or indexed stack access in 212 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/windows_1254.so | a | no local stack address or indexed stack access in 286 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/windows_1257.so | a | no local stack address or indexed stack access in 271 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/windows_31j.so | a | no local stack address or indexed stack access in 489 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/big5.so | a | no local stack address or indexed stack access in 69 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/cesu_8.so | a | no local stack address or indexed stack access in 130 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/chinese.so | a | no local stack address or indexed stack access in 57 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/ebcdic.so | a | no local stack address or indexed stack access in 53 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/emoji.so | a | no local stack address or indexed stack access in 73 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/emoji_iso2022_kddi.so | a | no local stack address or indexed stack access in 177 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/emoji_sjis_docomo.so | a | no local stack address or indexed stack access in 53 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/emoji_sjis_kddi.so | a | no local stack address or indexed stack access in 53 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/emoji_sjis_softbank.so | a | no local stack address or indexed stack access in 53 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/escape.so | a | no local stack address or indexed stack access in 87 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/gb18030.so | a | no local stack address or indexed stack access in 244 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/gbk.so | a | no local stack address or indexed stack access in 53 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/iso2022.so | a | no local stack address or indexed stack access in 550 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/japanese.so | a | no local stack address or indexed stack access in 115 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/japanese_euc.so | a | no local stack address or indexed stack access in 65 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/japanese_sjis.so | a | no local stack address or indexed stack access in 57 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/korean.so | a | no local stack address or indexed stack access in 57 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/single_byte.so | a | no local stack address or indexed stack access in 269 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/transdb.so | a | no local stack address or indexed stack access in 988 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/enc/trans/utf_16_32.so | a | no local stack address or indexed stack access in 877 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/io/wait.so | a | no local stack address or indexed stack access in 48 decoded instructions | yes |
| ruby | ruby-4.0.10.x86_64_linux.bottle.tar.gz | ruby/4.0.10/lib/ruby/4.0.0/x86_64-linux/rbconfig/sizeof.so | a | no local stack address or indexed stack access in 1,288 decoded instructions | yes |
| uutils-findutils | uutils-findutils-0.11.0.x86_64_linux.bottle.tar.gz | uutils-findutils/0.11.0/libexec/uubin/find | b | Scanner language evidence: rust | scan/source |
| uutils-findutils | uutils-findutils-0.11.0.x86_64_linux.bottle.tar.gz | uutils-findutils/0.11.0/libexec/uubin/locate | b | Scanner language evidence: rust | scan/source |
| uutils-findutils | uutils-findutils-0.11.0.x86_64_linux.bottle.tar.gz | uutils-findutils/0.11.0/libexec/uubin/testing-commandline | b | Scanner language evidence: rust | scan/source |
| uutils-findutils | uutils-findutils-0.11.0.x86_64_linux.bottle.tar.gz | uutils-findutils/0.11.0/libexec/uubin/updatedb | b | Scanner language evidence: rust | scan/source |
| uutils-findutils | uutils-findutils-0.11.0.x86_64_linux.bottle.tar.gz | uutils-findutils/0.11.0/libexec/uubin/xargs | b | Scanner language evidence: rust | scan/source |
| asc | asc-7.17.0.x86_64_linux.bottle.tar.gz | asc/7.17.0/bin/asc | b | Scanner language evidence: go | scan/source |
| dartaotruntime | dartaotruntime-3.14.3.x86_64_linux.bottle.tar.gz | dartaotruntime/3.14.3/bin/dartaotruntime | c? | Dart_DetectNullSafety@@Base · stack address at 0x254cec in %rdi, getcwd call at 0x254cf8 (500,001 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/c++-14 | c? | _obstack_begin@@Base-0xa7d80 · stack address at 0x4064d2 in %rdi, sprintf call at 0x4064e0 (202,287 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/cpp-14 | c? | _obstack_begin@@Base-0xa7440 · stack address at 0x4064be in %rdi, sprintf call at 0x4064cc (201,783 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/gcc-14 | c? | _obstack_begin@@Base-0xa7100 · stack address at 0x4064be in %rdi, sprintf call at 0x4064cc (201,586 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/gcc-ar-14 | c? | .text · stack address at 0x402b7d in %rdi, strcpy call at 0x402b80 (3,972 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/gcc-nm-14 | c? | .text · stack address at 0x402b3d in %rdi, strcpy call at 0x402b40 (3,958 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/gcc-ranlib-14 | c? | .text · stack address at 0x402b3d in %rdi, strcpy call at 0x402b40 (3,958 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/gcov-14 | c? | _obstack_begin@@Base-0x7ff60 · stack address at 0x404b05 in %rdi, sprintf call at 0x404b13 (164,120 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/gcov-dump-14 | c? | _obstack_begin@@Base-0x70d60 · stack address at 0x4049df in %rdi, sprintf call at 0x4049ed (145,345 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/gcov-tool-14 | c? | _obstack_begin@@Base-0x75120 · stack address at 0x404b7d in %rdi, sprintf call at 0x404b8b (149,546 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/gfortran-14 | c? | _obstack_begin@@Base-0xa7980 · stack address at 0x4064be in %rdi, sprintf call at 0x4064cc (202,070 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/gm2-14 | c? | _obstack_begin@@Base-0xa8b00 · stack address at 0x4064be in %rdi, sprintf call at 0x4064cc (203,111 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/bin/lto-dump-14 | c? | _Z11fancy_abortPKciS0_@@Base · stack address at 0x72c808 in %rdi, sprintf call at 0x72c816 (500,001 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libasan.so.8.0.0 | c? | __sanitizer_get_estimated_allocated_size@@Base-0x2be0 · stack address at 0x40690 in %rdi, sprintf call at 0x4069e (271,933 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libatomic.so.1.2.0 | c? | __atomic_load@@LIBATOMIC_1.0 · stack address at 0x3284 in %rsi, memcpy call at 0x328e (3,419 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libcc1.so.0.0.0 | c? | gcc_cp_fe_context@@Base · stack address at 0xff33 in %rsi, read call at 0xff38 (19,908 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libgcc_s.so.1 | c | DW_AT_producer records -fno-stack-protector in a compilation unit | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libgfortran.so.5.0.0 | b | Scanner language evidence: fortran | scan/source |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libgomp.so.1.0.0 | u | 29 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libhwasan.so.0.0.0 | c? | __hwasan_init@@Base-0x550 · stack address at 0x18102 in %rdi, sprintf call at 0x18110 (100,924 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libitm.so.1.0.0 | u | 55 stack-address or indexed-stack operations in 11,223 instructions, no verified qualifying object | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/liblsan.so.0.0.0 | c? | __lsan_ignore_object@@Base-0xc80 · stack address at 0xa124 in %rdi, sprintf call at 0xa132 (79,988 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libm2cor.so.19.0.0 | u | 19 stack-address or indexed-stack operations in 2,821 instructions, no verified qualifying object | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libm2iso.so.19.0.0 | c? | m2iso_wrapclock_timezone@@Base · stack address at 0x2ff35 in %rsi, localtime_r call at 0x2ff44 (26,332 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libm2log.so.19.0.0 | c? | m2log_TimeDate_GetTime@@Base · stack address at 0xcb7d in %rdi, memcpy call at 0xcb8a (6,044 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libm2min.so.19.0.0 | a | no local stack address or indexed stack access in 80 decoded instructions | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libm2pim.so.19.0.0 | c? | m2pim_M2_M2Dependent_init@@Base · stack address at 0x16329 in %rdi, strncpy call at 0x16336 (24,677 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libquadmath.so.0.0.0 | u | 215 stack-address or indexed-stack operations in 37,687 instructions, no verified qualifying object | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libstdc++.so.6.0.33 | c? | _ZSt10unexpectedv@@GLIBCXX_3.4 · stack address at 0xadc2e in %rdi, sprintf call at 0xadc3c (298,452 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libtsan.so.2.0.0 | u | 1510 FS:0x28 references in disassembly, symbol absence alone is inconclusive | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/libubsan.so.1.0.0 | c? | __ubsan_default_options@@Base-0x1b80 · stack address at 0x8dd0 in %rdi, sprintf call at 0x8dde (72,161 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/gcc/x86_64-pc-linux-gnu/14/plugin/libcc1plugin.so.0.0.0 | c? | plugin_init@@Base · stack address at 0x7d63 in %rsi, read call at 0x7d68 (6,655 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/gcc/x86_64-pc-linux-gnu/14/plugin/libcp1plugin.so.0.0.0 | c? | plugin_init@@Base · stack address at 0x163c3 in %rsi, read call at 0x163c8 (16,344 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/lib/gcc/14/gcc/x86_64-pc-linux-gnu/14/plugin/m2rte.so | u | 2 stack-address or indexed-stack operations in 278 instructions, no verified qualifying object | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/cc1 | c? | _Z11fancy_abortPKciS0_@@Base · stack address at 0x74129c in %rdi, sprintf call at 0x7412aa (500,001 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/cc1gm2 | c? | _Z11fancy_abortPKciS0_@@Base · stack address at 0x7577c8 in %rdi, sprintf call at 0x7577d6 (500,001 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/cc1obj | c? | _Z11fancy_abortPKciS0_@@Base · stack address at 0x74521e in %rdi, sprintf call at 0x74522c (500,001 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/cc1objplus | c? | _Z11fancy_abortPKciS0_@@Base · stack address at 0x775ad7 in %rdi, sprintf call at 0x775ae5 (500,001 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/cc1plus | c? | _Z11fancy_abortPKciS0_@@Base · stack address at 0x771ae3 in %rdi, sprintf call at 0x771af1 (500,001 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/collect2 | c? | _obstack_begin@@Base-0x73fa0 · stack address at 0x404b2d in %rdi, sprintf call at 0x404b3b (155,968 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/f951 | c? | _Z11fancy_abortPKciS0_@@Base · stack address at 0x75a4ac in %rdi, sprintf call at 0x75a4ba (500,001 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/g++-mapper-server | c? | .text · stack address at 0x5e8c in %rdi, memmove call at 0x5e8f (40,301 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/liblto_plugin.so | c? | onload@@Base · stack address at 0x686b in %rsi, stat call at 0x6873 (12,968 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/lto-wrapper | c? | _obstack_begin@@Base-0x8f8a0 · stack address at 0x4060ff in %rdi, sprintf call at 0x40610d (184,916 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/lto1 | c? | _Z11fancy_abortPKciS0_@@Base · stack address at 0x72c858 in %rdi, sprintf call at 0x72c866 (500,001 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/install-tools/fixincl | c? | .text · stack address at 0x1171f in %rsi, stat call at 0x11725 (10,002 decoded instructions) | yes |
| gcc@14 | gcc@14-14.4.0.x86_64_linux.bottle.tar.gz | gcc@14/14.4.0/libexec/gcc/x86_64-pc-linux-gnu/14/plugin/gengtype | c? | _obstack_begin@@Base-0x1c980 · stack address at 0x40c9b8 in %rsi, strcpy call at 0x40c9d4 (29,135 decoded instructions) | yes |

</details>

## Fresh-download audit

<!-- compare-readelf 2da8d3b649afe55c3c01970bf8c6d585b4dd51287e12081c54eed49672be7f8e -->

GNU readelf matched all seven scanner fields for 26/26 (100.00%) inspected ELF files and agreed with the scan rollups for 15/15 (100.00%) selected packages. Used `readelf -W -h -l -d -s -n -V` after verifying each archive and member SHA-256. Each ecosystem contributed five random projects from an alphabetically sorted pool using `random.Random(20261211)`. Eligible projects had all contributing archives at or below 40 MB each. Every distinct headline file for each project was checked. Boolean cells show files carrying the marker. FORTIFY and RELRO show the weakest applicable status.

| Ecosystem | Package | Version | Files | Direct glibc evidence | Canary | FORTIFY | RELRO | BIND_NOW | NX | IBT | SHSTK | Disagreements |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Maven Central | org.jocl:jocl | 2.0.6 | 1 | 1/1 (100.00%) | 1/1 (100.00%) | unfortified | partial | 0/1 (0.00%) | 1/1 (100.00%) | 1/1 (100.00%) | 1/1 (100.00%) | None |
| Maven Central | net.jpountz.lz4:lz4 | 1.3 | 1 | 1/1 (100.00%) | 0/1 (0.00%) | unfortified | none | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| Maven Central | io.github.java-native:jssc | 2.10.4 | 1 | 1/1 (100.00%) | 0/1 (0.00%) | unfortified | partial | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| Maven Central | org.bytedeco:dnnl | 3.13-1.5.14 | 3 | 3/3 (100.00%) | 3/3 (100.00%) | partial | partial | 1/3 (33.33%) | 3/3 (100.00%) | 2/3 (66.67%) | 2/3 (66.67%) | None |
| Maven Central | org.zeromq:jzmq | 3.1.0 | 1 | 1/1 (100.00%) | 1/1 (100.00%) | unfortified | partial | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| conda-forge | libopenvino-onnx-frontend | 2026.5.0 | 1 | 1/1 (100.00%) | 1/1 (100.00%) | partial | full | 1/1 (100.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| conda-forge | pymongo | 4.20.2 | 2 | 2/2 (100.00%) | 2/2 (100.00%) | partial | full | 2/2 (100.00%) | 2/2 (100.00%) | 0/2 (0.00%) | 0/2 (0.00%) | None |
| conda-forge | libpciaccess | 0.19 | 1 | 1/1 (100.00%) | 1/1 (100.00%) | partial | full | 1/1 (100.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| conda-forge | esmf | 8.9.1 | 9 | 9/9 (100.00%) | 0/9 (0.00%) | unfortified | partial | 8/9 (88.89%) | 9/9 (100.00%) | 0/9 (0.00%) | 0/9 (0.00%) | None |
| conda-forge | terraform | 1.17.2 | 1 | 1/1 (100.00%) | 0/1 (0.00%) | not_applicable | partial | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| Debian | libgl1-mesa-dri | 22.3.6-1+deb12u2 | 1 | 1/1 (100.00%) | 1/1 (100.00%) | partial | partial | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| Debian | libxau6 | 1:1.0.9-1 | 1 | 1/1 (100.00%) | 1/1 (100.00%) | partial | partial | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| Debian | libgd3 | 2.3.3-9+deb12u1 | 1 | 1/1 (100.00%) | 1/1 (100.00%) | partial | full | 1/1 (100.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| Debian | libxxf86vm1 | 1:1.1.4-1+b2 | 1 | 1/1 (100.00%) | 1/1 (100.00%) | not_applicable | partial | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |
| Debian | libgomp1 | 12.2.0-14+deb12u1 | 1 | 1/1 (100.00%) | 0/1 (0.00%) | unfortified | partial | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | None |

Drawn from 5/189 (2.65%) eligible Maven Central projects, 5/932 (0.54%) eligible conda-forge projects, 5/299 (1.67%) eligible Debian projects.
