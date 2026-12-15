# Native package hardening census

Run from `pipeline/` with the project Python 3.12 environment.

```sh
TMPDIR=../data/tmp nice -n 10 .venv/bin/python -I aggregate.py
TMPDIR=../data/tmp nice -n 10 .venv/bin/python -I charts.py
```

[Ecosystem coverage](charts/coverage-by-ecosystem.svg) ·
[Compiler coverage](charts/coverage-by-compiler.svg) ·
[Download rank deciles](charts/coverage-by-download-rank.svg)

## Headline populations and filters

PyPI uses the selected manylinux x86-64 wheel for each project. A binary's own path and dependencies
can identify a musl or non-Linux target. A dual manylinux/musllinux wheel tag by itself only
expresses compatibility. npm uses x86-64 glibc Linux
executables and shared objects from the recorded platform, prebuild or install-release mechanisms.
glibc evidence is a glibc dependency or an explicit GNU/glibc target label. For prebuildify,
the member must be under a Linux x64 prebuild path. The x86-64 ELF marker alone says nothing
about libc, so unresolved cases have their own row in the population inventory. Both ecosystems
use loadable ELF images (ET_DYN and ET_EXEC) for protection rates.

Packages are ranked manifest projects. npm merges all selected artifacts for a ranked parent
and applies the parent's weekly download count once per rate. Platform packages recorded only
as related names do not add download weight. PyPI uses the manifest's
download snapshot. Download rates divide the downloads of matching projects by the downloads
of eligible projects. These counts are package popularity proxies and cover all platforms in
their source rankings. PyPI and npm download counts use different collection windows.

The first-party view includes project extensions and other project payloads. The bundled view
uses PyPI files under any `*.libs/` directory and npm companion shared libraries, nested
dependencies and identified third-party distributions. The npm project-library exceptions in
`aggregate.py` preserve libraries that are the platform package's delivered project code.
The bundled-library detections corroborate filenames and library identities. Embedded library
hits in a first-party binary do not reclassify the file. Other npm tarballs have their own
population. Ownership is inferred from packaging layout and known payloads.

Canary and FORTIFY rates use packages with at least one C/C++ binary in the stated view.
Mixed binaries with Rust, Go or Zig evidence are excluded from these two measures because
runtime imports can supply the markers. The FORTIFY rollup takes the worst applicable
binary status, from unfortified through partial to fortified. A package is not applicable
when none of its C/C++ binaries has checked or candidate imports. RELRO reports the
weakest binary status in a package. BIND_NOW, NX and CET require every binary in the
view to carry the marker. These linker measures use all languages. Canary and FORTIFY
measure visible symbol and import evidence. A missing marker can also reflect inlining, stripping
or a build with no functions that needed a guard. The scanner includes a few FORTIFY candidates
without direct glibc checked wrappers. [Scanner semantics](scanner.md)

### PyPI

Headline ELF present in **1,192/1,200 (99.33%)** scanned projects. Each view's linker denominator requires at least one binary in that view.

#### First-party binaries

| Protection and filter | Packages | Downloads |
| --- | --- | --- |
| Canary missing in any C/C++ binary | 706/855 (82.57%) | 25,316,643,972/26,925,792,200 (94.02%) |
| Canary missing in all C/C++ binaries | 623/855 (72.87%) | 23,814,908,184/26,925,792,200 (88.45%) |
| FORTIFY · fortified | 0/855 (0.00%) | 0/26,925,792,200 (0.00%) |
| FORTIFY · partial | 45/855 (5.26%) | 664,018,276/26,925,792,200 (2.47%) |
| FORTIFY · unfortified | 722/855 (84.44%) | 24,516,172,014/26,925,792,200 (91.05%) |
| FORTIFY · not applicable | 88/855 (10.29%) | 1,745,601,910/26,925,792,200 (6.48%) |
| RELRO · full | 336/1,190 (28.24%) | 8,475,602,812/35,222,154,052 (24.06%) |
| RELRO · partial | 835/1,190 (70.17%) | 26,701,788,087/35,222,154,052 (75.81%) |
| RELRO · none | 19/1,190 (1.60%) | 44,763,153/35,222,154,052 (0.13%) |
| BIND_NOW · all | 337/1,190 (28.32%) | 8,476,308,865/35,222,154,052 (24.07%) |
| NX · all | 1,190/1,190 (100.00%) | 35,222,154,052/35,222,154,052 (100.00%) |
| CET IBT · all | 17/1,190 (1.43%) | 29,598,222/35,222,154,052 (0.08%) |
| CET SHSTK · all | 17/1,190 (1.43%) | 29,598,222/35,222,154,052 (0.08%) |

#### Bundled libraries

| Protection and filter | Packages | Downloads |
| --- | --- | --- |
| Canary missing in any C/C++ binary | 83/98 (84.69%) | 2,036,233,579/2,094,344,948 (97.23%) |
| Canary missing in all C/C++ binaries | 51/98 (52.04%) | 1,247,355,912/2,094,344,948 (59.56%) |
| FORTIFY · fortified | 0/98 (0.00%) | 0/2,094,344,948 (0.00%) |
| FORTIFY · partial | 4/98 (4.08%) | 29,917,771/2,094,344,948 (1.43%) |
| FORTIFY · unfortified | 93/98 (94.90%) | 1,895,977,685/2,094,344,948 (90.53%) |
| FORTIFY · not applicable | 1/98 (1.02%) | 168,449,492/2,094,344,948 (8.04%) |
| RELRO · full | 53/157 (33.76%) | 442,446,384/4,119,007,405 (10.74%) |
| RELRO · partial | 102/157 (64.97%) | 3,674,938,072/4,119,007,405 (89.22%) |
| RELRO · none | 2/157 (1.27%) | 1,622,949/4,119,007,405 (0.04%) |
| BIND_NOW · all | 53/157 (33.76%) | 442,446,384/4,119,007,405 (10.74%) |
| NX · all | 157/157 (100.00%) | 4,119,007,405/4,119,007,405 (100.00%) |
| CET IBT · all | 48/157 (30.57%) | 390,316,275/4,119,007,405 (9.48%) |
| CET SHSTK · all | 48/157 (30.57%) | 390,316,275/4,119,007,405 (9.48%) |

### npm

Headline ELF present in **183/637 (28.73%)** scanned projects. Each view's linker denominator requires at least one binary in that view.

#### First-party binaries

| Protection and filter | Packages | Downloads |
| --- | --- | --- |
| Canary missing in any C/C++ binary | 27/75 (36.00%) | 134,143,037/520,692,073 (25.76%) |
| Canary missing in all C/C++ binaries | 26/75 (34.67%) | 133,038,770/520,692,073 (25.55%) |
| FORTIFY · fortified | 0/75 (0.00%) | 0/520,692,073 (0.00%) |
| FORTIFY · partial | 12/75 (16.00%) | 52,900,311/520,692,073 (10.16%) |
| FORTIFY · unfortified | 57/75 (76.00%) | 395,472,056/520,692,073 (75.95%) |
| FORTIFY · not applicable | 6/75 (8.00%) | 72,319,706/520,692,073 (13.89%) |
| RELRO · full | 103/179 (57.54%) | 1,781,718,649/2,310,602,067 (77.11%) |
| RELRO · partial | 70/179 (39.11%) | 505,307,622/2,310,602,067 (21.87%) |
| RELRO · none | 6/179 (3.35%) | 23,575,796/2,310,602,067 (1.02%) |
| BIND_NOW · all | 105/179 (58.66%) | 1,784,280,597/2,310,602,067 (77.22%) |
| NX · all | 178/179 (99.44%) | 2,295,348,006/2,310,602,067 (99.34%) |
| CET IBT · all | 35/179 (19.55%) | 96,808,509/2,310,602,067 (4.19%) |
| CET SHSTK · all | 36/179 (20.11%) | 98,112,553/2,310,602,067 (4.25%) |

#### Bundled libraries

| Protection and filter | Packages | Downloads |
| --- | --- | --- |
| Canary missing in any C/C++ binary | 5/9 (55.56%) | 50,042,812/56,227,526 (89.00%) |
| Canary missing in all C/C++ binaries | 2/9 (22.22%) | 17,320,892/56,227,526 (30.81%) |
| FORTIFY · fortified | 0/9 (0.00%) | 0/56,227,526 (0.00%) |
| FORTIFY · partial | 0/9 (0.00%) | 0/56,227,526 (0.00%) |
| FORTIFY · unfortified | 9/9 (100.00%) | 56,227,526/56,227,526 (100.00%) |
| FORTIFY · not applicable | 0/9 (0.00%) | 0/56,227,526 (0.00%) |
| RELRO · full | 2/11 (18.18%) | 32,463,612/240,259,327 (13.51%) |
| RELRO · partial | 9/11 (81.82%) | 207,795,715/240,259,327 (86.49%) |
| RELRO · none | 0/11 (0.00%) | 0/240,259,327 (0.00%) |
| BIND_NOW · all | 2/11 (18.18%) | 32,463,612/240,259,327 (13.51%) |
| NX · all | 10/11 (90.91%) | 237,128,805/240,259,327 (98.70%) |
| CET IBT · all | 1/11 (9.09%) | 352,519/240,259,327 (0.15%) |
| CET SHSTK · all | 2/11 (18.18%) | 1,321,663/240,259,327 (0.55%) |

## PyPI final releases only

PEP 440 prereleases include development, alpha, beta and release-candidate versions. This sensitivity check removes those projects without substituting another wheel.

Prerelease selections account for 68/1,200 (5.67%) PyPI manifest wheels.

### First-party binaries

| Protection and filter | Final-release packages | Final-release downloads | Package change | Download change |
| --- | --- | --- | --- | --- |
| Canary missing in any C/C++ binary | 673/810 (83.09%) | 22,070,822,870/23,645,075,613 (93.34%) | +0.51 pp | -0.68 pp |
| Canary missing in all C/C++ binaries | 599/810 (73.95%) | 20,644,080,326/23,645,075,613 (87.31%) | +1.09 pp | -1.14 pp |
| FORTIFY · fortified | 0/810 (0.00%) | 0/23,645,075,613 (0.00%) | +0.00 pp | +0.00 pp |
| FORTIFY · partial | 44/810 (5.43%) | 656,470,612/23,645,075,613 (2.78%) | +0.17 pp | +0.31 pp |
| FORTIFY · unfortified | 679/810 (83.83%) | 21,243,339,034/23,645,075,613 (89.84%) | -0.62 pp | -1.21 pp |
| FORTIFY · not applicable | 87/810 (10.74%) | 1,745,265,967/23,645,075,613 (7.38%) | +0.45 pp | +0.90 pp |
| RELRO · full | 310/1,122 (27.63%) | 7,953,365,304/31,439,348,853 (25.30%) | -0.61 pp | +1.23 pp |
| RELRO · partial | 793/1,122 (70.68%) | 23,441,220,396/31,439,348,853 (74.56%) | +0.51 pp | -1.25 pp |
| RELRO · none | 19/1,122 (1.69%) | 44,763,153/31,439,348,853 (0.14%) | +0.10 pp | +0.02 pp |
| BIND_NOW · all | 311/1,122 (27.72%) | 7,954,071,357/31,439,348,853 (25.30%) | -0.60 pp | +1.23 pp |
| NX · all | 1,122/1,122 (100.00%) | 31,439,348,853/31,439,348,853 (100.00%) | +0.00 pp | +0.00 pp |
| CET IBT · all | 15/1,122 (1.34%) | 20,666,803/31,439,348,853 (0.07%) | -0.09 pp | -0.02 pp |
| CET SHSTK · all | 15/1,122 (1.34%) | 20,666,803/31,439,348,853 (0.07%) | -0.09 pp | -0.02 pp |

The largest change by package count is in “Canary missing in all C/C++ binaries” (+1.09 pp). The largest change by downloads is in “RELRO · partial” (-1.25 pp). A majority of C/C++ projects have at least one missing canary marker in both samples.

### Bundled libraries

| Protection and filter | Final-release packages | Final-release downloads | Package change | Download change |
| --- | --- | --- | --- | --- |
| Canary missing in any C/C++ binary | 78/93 (83.87%) | 2,023,808,339/2,081,919,708 (97.21%) | -0.82 pp | -0.02 pp |
| Canary missing in all C/C++ binaries | 47/93 (50.54%) | 1,244,247,830/2,081,919,708 (59.76%) | -1.50 pp | +0.21 pp |
| FORTIFY · fortified | 0/93 (0.00%) | 0/2,081,919,708 (0.00%) | +0.00 pp | +0.00 pp |
| FORTIFY · partial | 4/93 (4.30%) | 29,917,771/2,081,919,708 (1.44%) | +0.22 pp | +0.01 pp |
| FORTIFY · unfortified | 88/93 (94.62%) | 1,883,552,445/2,081,919,708 (90.47%) | -0.27 pp | -0.06 pp |
| FORTIFY · not applicable | 1/93 (1.08%) | 168,449,492/2,081,919,708 (8.09%) | +0.05 pp | +0.05 pp |
| RELRO · full | 49/147 (33.33%) | 389,543,076/2,901,515,400 (13.43%) | -0.42 pp | +2.68 pp |
| RELRO · partial | 96/147 (65.31%) | 2,510,349,375/2,901,515,400 (86.52%) | +0.34 pp | -2.70 pp |
| RELRO · none | 2/147 (1.36%) | 1,622,949/2,901,515,400 (0.06%) | +0.09 pp | +0.02 pp |
| BIND_NOW · all | 49/147 (33.33%) | 389,543,076/2,901,515,400 (13.43%) | -0.42 pp | +2.68 pp |
| NX · all | 147/147 (100.00%) | 2,901,515,400/2,901,515,400 (100.00%) | +0.00 pp | +0.00 pp |
| CET IBT · all | 45/147 (30.61%) | 384,110,627/2,901,515,400 (13.24%) | +0.04 pp | +3.76 pp |
| CET SHSTK · all | 45/147 (30.61%) | 384,110,627/2,901,515,400 (13.24%) | +0.04 pp | +3.76 pp |

The largest change by package count is in “Canary missing in all C/C++ binaries” (-1.50 pp). The largest change by downloads is in “CET IBT · all” (+3.76 pp). A majority of C/C++ projects have at least one missing canary marker in both samples.

## Compiler signatures and packaging tools

Compiler groups use first-party headline C/C++ binaries. Gap columns show shares of the affected binaries for that protection. An affected binary lacks a canary marker, has partial or unfortified FORTIFY evidence, or lacks full RELRO. Groups assign one label per binary. Exact comments can overlap because a linked image can retain several producer strings. Red Hat GCC 5–7, 9 and 10 suggest CentOS devtoolset, including manylinux2014-era builds. Red Hat GCC 12 and newer suggest gcc-toolset, as used by AlmaLinux manylinux images. Stock Red Hat GCC and ambiguous GCC 11 signatures are shown separately. A producer string and wheel compatibility tag can suggest a toolchain, and the experiments independently measure its defaults. Neither identifies the build environment uniquely. [Toolchain defaults](defaults.md)

### PyPI

| Compiler group | All C/C++ | Any listed gap | No canary | FORTIFY gap | Full RELRO gap |
| --- | --- | --- | --- | --- | --- |
| Alpine GCC | 5/7,534 (0.07%) | 5/7,452 (0.07%) | 5/6,071 (0.08%) | 0/5,767 (0.00%) | 5/6,580 (0.08%) |
| Clang | 267/7,534 (3.54%) | 267/7,452 (3.58%) | 63/6,071 (1.04%) | 205/5,767 (3.55%) | 266/6,580 (4.04%) |
| Multiple compiler families | 481/7,534 (6.38%) | 480/7,452 (6.44%) | 311/6,071 (5.12%) | 216/5,767 (3.75%) | 373/6,580 (5.67%) |
| No recognized compiler | 53/7,534 (0.70%) | 53/7,452 (0.71%) | 22/6,071 (0.36%) | 48/5,767 (0.83%) | 31/6,580 (0.47%) |
| Other GCC | 82/7,534 (1.09%) | 82/7,452 (1.10%) | 49/6,071 (0.81%) | 63/5,767 (1.09%) | 26/6,580 (0.40%) |
| Other Red Hat GCC | 1,149/7,534 (15.25%) | 1,069/7,452 (14.35%) | 645/6,071 (10.62%) | 816/5,767 (14.15%) | 508/6,580 (7.72%) |
| Other Red Hat GCC + Red Hat devtoolset signature | 90/7,534 (1.19%) | 90/7,452 (1.21%) | 60/6,071 (0.99%) | 90/5,767 (1.56%) | 86/6,580 (1.31%) |
| Other Red Hat GCC + Red Hat devtoolset signature + Red Hat gcc-toolset signature | 1/7,534 (0.01%) | 1/7,452 (0.01%) | 1/6,071 (0.02%) | 1/5,767 (0.02%) | 1/6,580 (0.02%) |
| Other Red Hat GCC + Red Hat gcc-toolset signature | 493/7,534 (6.54%) | 493/7,452 (6.62%) | 395/6,071 (6.51%) | 482/5,767 (8.36%) | 468/6,580 (7.11%) |
| Red Hat devtoolset signature | 1,211/7,534 (16.07%) | 1,210/7,452 (16.24%) | 1,133/6,071 (18.66%) | 900/5,767 (15.61%) | 1,204/6,580 (18.30%) |
| Red Hat gcc-toolset signature | 3,106/7,534 (41.23%) | 3,106/7,452 (41.68%) | 2,957/6,071 (48.71%) | 2,391/5,767 (41.46%) | 3,035/6,580 (46.12%) |
| Ubuntu/Debian GCC | 584/7,534 (7.75%) | 584/7,452 (7.84%) | 418/6,071 (6.89%) | 543/5,767 (9.42%) | 565/6,580 (8.59%) |
| crosstool-NG GCC | 12/7,534 (0.16%) | 12/7,452 (0.16%) | 12/6,071 (0.20%) | 12/5,767 (0.21%) | 12/6,580 (0.18%) |

These signature shares include binaries with multiple compiler families. A binary can appear in more than one row.

| Signature present | Any listed gap | No canary | FORTIFY gap | Full RELRO gap |
| --- | --- | --- | --- | --- |
| Red Hat devtoolset or gcc-toolset | 5,218/7,452 (70.02%) | 4,844/6,071 (79.79%) | 3,920/5,767 (67.97%) | 5,105/6,580 (77.58%) |
| Ubuntu or Debian GCC | 638/7,452 (8.56%) | 424/6,071 (6.98%) | 596/5,767 (10.33%) | 595/6,580 (9.04%) |
| Clang | 631/7,452 (8.47%) | 361/6,071 (5.95%) | 307/5,767 (5.32%) | 581/6,580 (8.83%) |

<details>
<summary>Exact compiler comments on affected C/C++ binaries</summary>

| Producer comment | Binaries with any gap | Within this comment |
| --- | --- | --- |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11) | 2,924/7,452 (39.24%) | 2,924/2,924 (100.00%) |
| GCC: (GNU) 10.2.1 20210130 (Red Hat 10.2.1-11) | 1,044/7,452 (14.01%) | 1,044/1,045 (99.90%) |
| GCC: (GNU) 11.5.0 20240719 (Red Hat 11.5.0-5) | 652/7,452 (8.75%) | 652/732 (89.07%) |
| GCC: (Debian 14.2.0-19) 14.2.0 | 412/7,452 (5.53%) | 412/412 (100.00%) |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-7) | 376/7,452 (5.05%) | 376/376 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-29) | 352/7,452 (4.72%) | 352/352 (100.00%) |
| GCC: (GNU) 15.2.1 20260123 (Red Hat 15.2.1-7) | 286/7,452 (3.84%) | 286/286 (100.00%) |
| GCC: (GNU) 5.3.1 20160406 (Red Hat 5.3.1-6) | 243/7,452 (3.26%) | 243/243 (100.00%) |
| clang version 21.1.8 ( 21.1.8-1.module_el8.10.0+4172+b6b13d75) | 240/7,452 (3.22%) | 240/240 (100.00%) |
| Linker: LLD 18.1.8 | 212/7,452 (2.84%) | 212/212 (100.00%) |
| clang version 18.1.8 | 210/7,452 (2.82%) | 210/210 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-28.0.1) | 150/7,452 (2.01%) | 150/150 (100.00%) |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-10) | 135/7,452 (1.81%) | 135/135 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-28) | 124/7,452 (1.66%) | 124/124 (100.00%) |
| GCC: (GNU) 11.5.0 20240719 (Red Hat 11.5.0-14) | 90/7,452 (1.21%) | 90/90 (100.00%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-44) | 90/7,452 (1.21%) | 90/90 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-18) | 83/7,452 (1.11%) | 83/83 (100.00%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.2) 11.4.0 | 80/7,452 (1.07%) | 80/80 (100.00%) |
| GCC: (GNU) 13.3.1 20240611 (Red Hat 13.3.1-2) | 77/7,452 (1.03%) | 77/77 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-20) | 69/7,452 (0.93%) | 69/69 (100.00%) |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-13) | 63/7,452 (0.85%) | 63/63 (100.00%) |
| Linker: LLD 22.1.8 (https://github.com/llvm/llvm-project ca7933e47d3a3451d81e72ac174dcb5aa28b59d1) | 59/7,452 (0.79%) | 59/59 (100.00%) |
| clang version 22.1.8 (https://github.com/llvm/llvm-project ca7933e47d3a3451d81e72ac174dcb5aa28b59d1) | 59/7,452 (0.79%) | 59/59 (100.00%) |
| GCC: (GNU) 14.2.0 | 49/7,452 (0.66%) | 49/49 (100.00%) |
| clang version 22.1.8 ( 22.1.8-2.module_el8.10.0+4359+f07421b9) | 46/7,452 (0.62%) | 46/46 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-30) | 44/7,452 (0.59%) | 44/44 (100.00%) |
| GCC: (Ubuntu 6.5.0-2ubuntu1~16.04) 6.5.0 20181026 | 41/7,452 (0.55%) | 41/41 (100.00%) |
| Linker: LLD 21.1.8 | 41/7,452 (0.55%) | 41/41 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-21) | 38/7,452 (0.51%) | 38/38 (100.00%) |
| GCC: (GNU) 11.5.0 20240719 (Red Hat 11.5.0-16) | 35/7,452 (0.47%) | 35/35 (100.00%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2024.2.0 (2024.2.0.20240602) | 32/7,452 (0.43%) | 32/32 (100.00%) |
| GCC: (GNU) 8.4.1 20200928 (Red Hat 8.4.1-1) | 29/7,452 (0.39%) | 29/29 (100.00%) |
| GCC: (GNU) 11.2.1 20220127 (Red Hat 11.2.1-9) | 26/7,452 (0.35%) | 26/26 (100.00%) |
| GCC: (GNU) 14.2.1 20240801 (Red Hat 14.2.1-1) | 25/7,452 (0.34%) | 25/25 (100.00%) |
| GCC: (GNU) 7.5.0 | 23/7,452 (0.31%) | 23/23 (100.00%) |
| GCC: (GNU) 8.5.0 | 23/7,452 (0.31%) | 23/24 (95.83%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2026.2.0 (2026.2.0.20260910) | 22/7,452 (0.30%) | 22/22 (100.00%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2026.2.1 (2026.2.1.20261118) | 21/7,452 (0.28%) | 21/22 (95.45%) |
| Linker: LLD 23.1.1 | 21/7,452 (0.28%) | 21/22 (95.45%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-22) | 18/7,452 (0.24%) | 18/18 (100.00%) |
| GCC: (GNU) 8.3.1 20190311 (Red Hat 8.3.1-3) | 16/7,452 (0.21%) | 16/16 (100.00%) |
| GCC: (GNU) 9.2.1 20191120 (Red Hat 9.2.1-2) | 16/7,452 (0.21%) | 16/16 (100.00%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0 | 16/7,452 (0.21%) | 16/16 (100.00%) |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-9) | 15/7,452 (0.20%) | 15/15 (100.00%) |
| GCC: (GNU) 4.1.2 20070115 (SUSE Linux) | 15/7,452 (0.20%) | 15/15 (100.00%) |
| GCC: (Ubuntu 5.4.0-6ubuntu1~16.04.12) 5.4.0 20160609 | 15/7,452 (0.20%) | 15/15 (100.00%) |
| Linker: LLD 16.0.6 | 14/7,452 (0.19%) | 14/14 (100.00%) |
| clang version 16.0.6 | 14/7,452 (0.19%) | 14/14 (100.00%) |
| GCC: (GNU) 4.4.7 20120313 (Red Hat 4.4.7-23) | 12/7,452 (0.16%) | 12/12 (100.00%) |
| GCC: (crosstool-NG 1.26.0.108_7460d94) 14.2.0 | 12/7,452 (0.16%) | 12/12 (100.00%) |
| GCC: (Debian 10.2.1-6) 10.2.1 20210110 | 10/7,452 (0.13%) | 10/10 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-26) | 10/7,452 (0.13%) | 10/10 (100.00%) |
| clang version 3.9.1 (tags/RELEASE_391/final) | 10/7,452 (0.13%) | 10/10 (100.00%) |
| GCC: (GNU) 10.3.0 | 9/7,452 (0.12%) | 9/9 (100.00%) |
| GCC: (GNU) 12.2.1 20221121 (Red Hat 12.2.1-7) | 9/7,452 (0.12%) | 9/9 (100.00%) |
| GCC: (GNU) 4.7.3 | 9/7,452 (0.12%) | 9/9 (100.00%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-36) | 9/7,452 (0.12%) | 9/9 (100.00%) |
| GCC: (GNU) 9.3.1 20200408 | 9/7,452 (0.12%) | 9/9 (100.00%) |
| GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | 9/7,452 (0.12%) | 9/9 (100.00%) |
| GCC: (Ubuntu 12.3.0-1ubuntu1~22.04) 12.3.0 | 8/7,452 (0.11%) | 8/8 (100.00%) |
| GCC: (Ubuntu/Linaro 4.7.3-1ubuntu1) 4.7.3 | 8/7,452 (0.11%) | 8/8 (100.00%) |
| clang version 22.1.0 | 8/7,452 (0.11%) | 8/8 (100.00%) |
| GCC: (GNU) 4.9.4 | 7/7,452 (0.09%) | 7/7 (100.00%) |
| GCC: (GNU) 9.3.0 | 7/7,452 (0.09%) | 7/7 (100.00%) |
| GCC: (Alpine 14.2.0) 14.2.0 | 6/7,452 (0.08%) | 6/6 (100.00%) |
| GCC: (Ubuntu 7.5.0-3ubuntu1~18.04) 7.5.0 | 6/7,452 (0.08%) | 6/6 (100.00%) |
| GCC: (Ubuntu 9.3.0-17ubuntu1~20.04) 9.3.0 | 6/7,452 (0.08%) | 6/6 (100.00%) |
| GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.3) 9.4.0 | 6/7,452 (0.08%) | 6/6 (100.00%) |
| Linker: Ubuntu LLD 21.1.8 | 6/7,452 (0.08%) | 6/6 (100.00%) |
| Ubuntu clang version 21.1.8 (++20251221032922+2078da43e25a-1~exp1~20251221153059.70) | 6/7,452 (0.08%) | 6/6 (100.00%) |
| clang version 20.1.8 ( 20.1.8-2.module_el8.10.0+4062+b20d4441) | 6/7,452 (0.08%) | 6/6 (100.00%) |
| GCC: (GNU) 10.3.1 20210422 (Red Hat 10.3.1-1) | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (GNU) 4.1.1 (altstack) | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (GNU) 4.8.2 20140120 (Red Hat 4.8.2-15) | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-4) | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (GNU) 6.3.1 20170216 (Red Hat 6.3.1-3) | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (GNU) 7.3.0 | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (GNU) 7.3.0 (altstack)  | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-31) | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (crosstool-NG 1.27.0.94_fbd7de5) 15.2.0 | 5/7,452 (0.07%) | 5/5 (100.00%) |
| clang version 3.6.2 (tags/RELEASE_362/final) | 5/7,452 (0.07%) | 5/5 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-24) | 4/7,452 (0.05%) | 4/4 (100.00%) |
| GCC: (Ubuntu 10.5.0-1ubuntu1~20.04) 10.5.0 | 4/7,452 (0.05%) | 4/4 (100.00%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0 | 4/7,452 (0.05%) | 4/4 (100.00%) |
| GCC: (Ubuntu 11.5.0-1ubuntu1~24.04) 11.5.0 | 4/7,452 (0.05%) | 4/4 (100.00%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2025.1.1 (2025.1.1.20250418) | 4/7,452 (0.05%) | 4/4 (100.00%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2026.2.0 (2026.2.0.20260915) | 4/7,452 (0.05%) | 4/4 (100.00%) |
| Linker: LLD 20.1.8 (https://github.com/llvm/llvm-project 87f0227cb60147a26a1eeb4fb06e3b505e9c7261) | 4/7,452 (0.05%) | 4/4 (100.00%) |
| clang version 20.1.8 (https://github.com/llvm/llvm-project 87f0227cb60147a26a1eeb4fb06e3b505e9c7261) | 4/7,452 (0.05%) | 4/4 (100.00%) |
| GCC: (GNU) 4.1.2 20080704 (Red Hat 4.1.2-55) | 3/7,452 (0.04%) | 3/3 (100.00%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-16) | 3/7,452 (0.04%) | 3/3 (100.00%) |
| GCC: (Ubuntu 13.3.0-6ubuntu2~24.04) 13.3.0 | 3/7,452 (0.04%) | 3/3 (100.00%) |
| GCC: (Ubuntu 4.8.4-2ubuntu1~14.04.4) 4.8.4 | 3/7,452 (0.04%) | 3/3 (100.00%) |
| GCC: (Ubuntu 7.5.0-6ubuntu2) 7.5.0 | 3/7,452 (0.04%) | 3/3 (100.00%) |
| Intel Corporation | 3/7,452 (0.04%) | 3/3 (100.00%) |
| AMD clang version 22.0.0git (https://github.com/RadeonOpenCompute/llvm-project roc-7.2.4 26084 f58b06dce1f9c15707c5f808fd002e18c2accf7e) | 2/7,452 (0.03%) | 2/2 (100.00%) |
| GCC: (GNU) 11.5.0 20240719 (Red Hat 11.5.0-17) | 2/7,452 (0.03%) | 2/2 (100.00%) |
| GCC: (GNU) 4.3.4 [gcc-4_3-branch revision 152973] | 2/7,452 (0.03%) | 2/2 (100.00%) |
| GCC: (GNU) 4.4.7 20120313 (Red Hat 4.4.7-18) | 2/7,452 (0.03%) | 2/2 (100.00%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-39) | 2/7,452 (0.03%) | 2/2 (100.00%) |
| GCC: (GNU) 8.1.0 | 2/7,452 (0.03%) | 2/2 (100.00%) |
| GCC: (Ubuntu 7.4.0-1ubuntu1~18.04.1) 7.4.0 | 2/7,452 (0.03%) | 2/2 (100.00%) |
| Linker: AMD LLD 22.0.0 (/longer_pathname_so_that_rpms_can_support_packaging_the_debug_info_for_all_os_profiles/src/llvm-project/llvm f58b06dce1f9c15707c5f808fd002e18c2accf7e) | 2/7,452 (0.03%) | 2/2 (100.00%) |
| Linker: LLD 17.0.1 | 2/7,452 (0.03%) | 2/2 (100.00%) |
| Linker: LLD 21.1.0 | 2/7,452 (0.03%) | 2/2 (100.00%) |
| Linker: LLD 22.1.8 | 2/7,452 (0.03%) | 2/2 (100.00%) |
| Linker: LLD 23.0.0 (https://chromium.googlesource.com/a/external/github.com/llvm/llvm-project 5bd8dadb899d257b82db84e782a0982a2c838b70) | 2/7,452 (0.03%) | 2/2 (100.00%) |
| Linker: LLD 24.0.0 (https://chromium.googlesource.com/a/external/github.com/llvm/llvm-project e063be79adf127cce301fe5948273102a33012b6) | 2/7,452 (0.03%) | 2/2 (100.00%) |
| Linker: hyper.salesforce.com LLD 23.1.1 | 2/7,452 (0.03%) | 2/2 (100.00%) |
| clang version 18.1.8 (https://github.com/llvm/llvm-project.git 3b5b5c1ec4a3095ab096dd780e84d7ab81f3d7ff) | 2/7,452 (0.03%) | 2/2 (100.00%) |
| clang version 23.0.0git (https://chromium.googlesource.com/a/external/github.com/llvm/llvm-project 5bd8dadb899d257b82db84e782a0982a2c838b70) | 2/7,452 (0.03%) | 2/2 (100.00%) |
| hyper.salesforce.com clang version 23.1.0 | 2/7,452 (0.03%) | 2/2 (100.00%) |
| hyper.salesforce.com clang version 23.1.1 | 2/7,452 (0.03%) | 2/2 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/ittnotify/ittnotify_static.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o ittnotify_static.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/safeclib/ignore_handler_s.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o ignore_handler_s.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/safeclib/mem_primitives_lib.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o mem_primitives_lib.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/safeclib/memcpy_s.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o memcpy_s.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/safeclib/safe_mem_constraint.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o safe_mem_constraint.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/safeclib/safe_str_constraint.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o safe_str_constraint.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/safeclib/snprintf_support.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o snprintf_support.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/safeclib/strcpy_s.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o strcpy_s.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/safeclib/strncpy_s.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o strncpy_s.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/safeclib/strnlen_s.c : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Werror -x c++ -std=c++11 -o strnlen_s.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_affinity.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_affinity.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_alloc.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_alloc.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_atomic.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_atomic.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_barrier.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_barrier.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_cancel.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_cancel.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_crew.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -qopenmp -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_crew.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_csupport.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_csupport.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_debug.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_debug.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_debugger.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_debugger.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_dispatch.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_dispatch.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_environment.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_environment.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_error.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_error.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_ftn_cdecl.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_ftn_cdecl.o | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_ftn_extra.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_ftn_extra.o | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_global.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_global.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_gsupport.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_gsupport.o | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_i18n.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_i18n.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_io.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_io.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_itt.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_itt.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_lock.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_lock.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_runtime.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_runtime.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_sched.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_sched.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_settings.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_settings.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_str.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_str.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_taskdeps.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_taskdeps.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_tasking.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_tasking.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_taskq.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_taskq.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_threadprivate.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_threadprivate.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_utility.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_utility.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_version.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_version.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/kmp_wait_release.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o kmp_wait_release.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/ompd-specific.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o ompd-specific.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/ompt-general.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o ompt-general.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/thirdparty/tbb/omp_dynamic_link.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o omp_dynamic_link.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -?comment:Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811  : ../../src/z_Linux_util.cpp : -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/safeclib/ -I ../../src/thirdparty -I ../../src/thirdparty/tbb/ -I ../../src/thirdparty/hwloc/lin/include -D INTEL_PRIVATE -D NOT_FOR_RELEASE=0 -D USE_CREW -D USE_DEBUGGER -D USE_ITT_BUILD -D NDEBUG -D__TBB_DYNAMIC_LOAD_ENABLED -D__TBB_WEAK_SYMBOLS_PRESENT=0 -D KMP_ARCH_STR="Intel(R) 64" -D _GNU_SOURCE -D _REENTRANT -D KMP_USE_HWLOC=1 -D KMP_USE_ASSERT -D BUILD_I8 -D KMP_LIBRARY_FILE="libiomp5.so" -D KMP_VERSION_MAJOR=5 -D CACHE_LINE=64 -D KMP_ADJUST_BLOCKTIME=1 -D BUILD_PARALLEL_ORDERED -D KMP_ASM_INTRINS -D KMP_USE_INTERNODE_ALIGNMENT=0 -D KMP_USE_VERSION_SYMBOLS -D USE_LOAD_BALANCE -D USE_CBLKDATA -D KMP_DYNAMIC_LIB=1 -D KMP_GOMP_COMPAT -D KMP_NESTED_HOT_TEAMS -D KMP_USE_ADAPTIVE_LOCKS=1 -D KMP_DEBUG_ADAPTIVE_LOCKS=0 -D KMP_STATS_ENABLED=0 -D OMP_50_ENABLED=1 -D OMP_45_ENABLED=1 -D OMP_40_ENABLED=1 -D USE_ITT_NOTIFY=1 -D INTEL_ITTNOTIFY_PREFIX=__kmp_itt_ -D KMP_TDATA_GTID -D OMPT_SUPPORT=1 -D OMPT_OPTIONAL=1 -D _KMP_BUILD_TIME="2019-01-13 17:17:57 UTC" -c -fPIC -O2 -fstack-protector -D_FORTIFY_SOURCE=1 -Qoption,cpp,--extended_float_types -g -sox -fno-exceptions -fno-rtti -Wsign-compare -Wunused-variable -Wunused-function -Wreturn-type -Wformat -Wformat-security -Wic-pointer -Wuninitialized -Wreorder -Wdeprecated -Wcomment -Wpointer-arith -Woverflow -Wcast-qual -Werror -std=c++11 -o z_Linux_util.o  | 1/7,452 (0.01%) | 1/1 (100.00%) |
| -I ./ -I ../../src/ -I ../../src/i18n/ -I ../../src/include/50/ -I ../../src/thirdparty/ittnotify/ -I ../../src/thirdparty/saf | 1/7,452 (0.01%) | 1/1 (100.00%) |
| AMD clang version 19.0.0git (https://github.com/RadeonOpenCompute/llvm-project roc-6.4.4 25224 d366fa84f3fdcbd4b10847ebd5db572ae12a34fb) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| AMD clang version 20.0.0git (https://github.com/RadeonOpenCompute/llvm-project roc-7.0.2 25385 0dda3adf56766e0aac0d03173ced3759e1ffecbc) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| AMD clang version 20.0.0git (https://github.com/RadeonOpenCompute/llvm-project roc-7.1.1 25444 27682a16360e33e37c4f3cc6adf9a620733f8fe1) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| AMD clang version 22.0.0git (https://github.com/RadeonOpenCompute/llvm-project roc-7.2.1 26084 f58b06dce1f9c15707c5f808fd002e18c2accf7e) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| AMD clang version 23.0.0git (https://github.com/ROCm/llvm-project.git 46fcb339fb61119b337f973c7ca9e710a319fdd0+PATCHED:440716f8b87be9d8e20ed910e10e5b6d14d57cf6) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| AMD clang version 23.0.0git (https://github.com/ROCm/llvm-project.git 8f497e0992fb7513f7f78a6f6b6f1056c375e961) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Alpine clang version 21.1.2 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Android (13174946, +pgo, +bolt, +lto, +mlgo, based on r547379) clang version 20.0.0 (https://android.googlesource.com/toolchain/llvm-project b718bcaf8c198c82f3021447d943401e3ab5bd54) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| DynASM 1.3.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| DynASM 1.5.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: ('SAP release 11.3.0-sap9') 11.3.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (Alpine 13.2.1_git20240309) 13.2.1 20240309 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (Alpine 15.2.0) 15.2.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (Debian 6.3.0-18+deb9u1) 6.3.0 20170516 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (Debian 7.3.0-5) 7.3.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (Debian 7.5.0-3) 7.5.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 11.4.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 11.5.0 20240719 (Red Hat 11.5.0-11) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 13.2.1 20231205 (Red Hat 13.2.1-6) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-12) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.0.4 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.1.0 (SUSE Linux) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.4.6 20110731 (Red Hat 4.4.6-3) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.4.7 20120313 (Red Hat 4.4.7-17) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.4.7 20120313 (Red Hat 4.4.7-9) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.8.3 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.8.5 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.9.2 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 6.5.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 7.3.1 20180712 (Red Hat 7.3.1-17) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-4) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (SAP release 20170307, based on SUSE gcc6-6.2.1+r239768-2.4) 6.2.1 20160826 [gcc-6-branch revision 239773] | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (SUSE Linux) 4.8.5 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (Ubuntu 4.8.4-2ubuntu1~14.04.3) 4.8.4 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (Ubuntu 5.3.1-14ubuntu2) 5.3.1 20160413 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.1) 9.4.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (conda-forge gcc 13.3.0-1) 13.3.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GCC: (conda-forge gcc 15.3.0-7) 15.3.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GHC 9.10.3 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| GHC 9.8.2 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Intel(R) C++ Intel(R) 64 Compiler for applications running on Intel(R) 64, Version 16.0.4.258 Build 20160811 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2022.2.0 (2022.2.0.20220820) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2025.1.0 (2025.1.0.20250305) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2026.0.0 (2026.0.0.20260331) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2026.1.0 (2026.1.0.20260611) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Intel(r) Implicit SPMD Program Compiler (Intel(r) ISPC), 1.30.0 (build  @ 20250425, LLVM 22.1.7) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| LLVM version 22.1.7 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Linker: LLD 12.0.0 (https://github.com/llvm/llvm-project/ 5e476061deb82ed4e6d440445f8830e1c7bccaa6) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Linker: LLD 20.0.0 (/mnt/disks/build-disk/src/android/llvm-r547379-release/out/llvm-project/llvm b718bcaf8c198c82f3021447d943401e3ab5bd54) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Linker: LLD 20.1.8 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Linker: LLD 21.1.2 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Linker: LLD google3-trunk | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Linker: Ubuntu LLD 24.0.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| Ubuntu clang version 24.0.0 (++20261207031535+9832ff8df78f-1~exp1~20261207151654.3481) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 12.0.1 (/usr/local/src/llvm/llvm-12.0/clang fed41342a82f5a3a9201819a82bf7a48313e296b) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 14.0.0 (https://github.com/llvm/llvm-project.git 329fda39c507e8740978d10458451dcdb21563be) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 17.0.6 (https://github.com/llvm/llvm-project 6009708b4367171ccdbf4b5905cb6a803753fe18) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 18.0.0git (https://github.com/llvm/llvm-project 337597e3783fdf51a66b35b5902ff5d8c9edb9d0) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 19.1.7 (RESF 19.1.7-2.module+el8.10.0+1965+112b558b) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 20.1.8 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 21.1.0 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 21.1.8 (https://github.com/llvm/llvm-project.git 2078da43e25a4623cab2d0d60decddf709aaea28) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 22.1.8 | 1/7,452 (0.01%) | 1/1 (100.00%) |
| clang version 24.0.0git (https://chromium.googlesource.com/a/external/github.com/llvm/llvm-project e063be79adf127cce301fe5948273102a33012b6) | 1/7,452 (0.01%) | 1/1 (100.00%) |
| google3 clang version 9999.0.0 (80d7de963aa627fedec45b1cf7d7e483ba850fe6) | 1/7,452 (0.01%) | 1/1 (100.00%) |

</details>

The packaging groups use first-party packages. Each gap cell shows package count then downloads, within its row. Wheel Generator identifies the writer recorded in WHEEL and can differ from the build backend. npm labels describe artifact delivery.

| Wheel Generator | First-party packages | Any C/C++ canary gap | Applicable FORTIFY gap | Any full RELRO gap |
| --- | --- | --- | --- | --- |
| setuptools | 633/1,190 (53.19%) | 503/590 (85.25%) · 19,283,322,629/20,337,467,957 (94.82%) | 513/513 (100.00%) · 18,640,165,129/18,640,165,129 (100.00%) | 585/633 (92.42%) · 20,098,510,479/21,243,772,289 (94.61%) |
| maturin | 264/1,190 (22.18%) | 0/1 (0.00%) · 0/1,074,801 (0.00%) | 1/1 (100.00%) · 1,074,801/1,074,801 (100.00%) | 2/264 (0.76%) · 709,927/7,201,794,812 (<0.01%) |
| scikit-build-core | 90/1,190 (7.56%) | 64/88 (72.73%) · 1,160,792,929/1,299,265,894 (89.34%) | 86/86 (100.00%) · 1,288,487,102/1,288,487,102 (100.00%) | 87/90 (96.67%) · 1,282,803,680/1,301,164,689 (98.59%) |
| bdist_wheel | 60/1,190 (5.04%) | 34/58 (58.62%) · 88,826,604/154,348,919 (57.55%) | 55/55 (100.00%) · 153,419,538/153,419,538 (100.00%) | 53/60 (88.33%) · 149,234,326/170,062,454 (87.75%) |
| hatchling | 50/1,190 (4.20%) | 29/35 (82.86%) · 755,175,487/814,296,997 (92.74%) | 32/32 (100.00%) · 781,677,051/781,677,051 (100.00%) | 40/50 (80.00%) · 892,709,571/974,411,045 (91.62%) |
| meson | 30/1,190 (2.52%) | 28/29 (96.55%) · 2,904,904,263/3,110,150,101 (93.40%) | 28/28 (100.00%) · 3,109,825,778/3,109,825,778 (100.00%) | 29/30 (96.67%) · 3,110,150,101/3,115,184,082 (99.84%) |
| cmeel | 13/1,190 (1.09%) | 13/13 (100.00%) · 12,868,946/12,868,946 (100.00%) | 13/13 (100.00%) · 12,868,946/12,868,946 (100.00%) | 13/13 (100.00%) · 12,868,946/12,868,946 (100.00%) |
| poetry-core | 11/1,190 (0.92%) | 11/11 (100.00%) · 23,161,173/23,161,173 (100.00%) | 10/10 (100.00%) · 22,282,723/22,282,723 (100.00%) | 11/11 (100.00%) · 23,161,173/23,161,173 (100.00%) |
| skbuild | 10/1,190 (0.84%) | 7/10 (70.00%) · 50,751,453/127,354,082 (39.85%) | 10/10 (100.00%) · 127,354,082/127,354,082 (100.00%) | 10/10 (100.00%) · 127,354,082/127,354,082 (100.00%) |
| pdm-backend | 3/1,190 (0.25%) | 3/3 (100.00%) · 5,719,725/5,719,725 (100.00%) | 3/3 (100.00%) · 5,719,725/5,719,725 (100.00%) | 3/3 (100.00%) · 5,719,725/5,719,725 (100.00%) |
| bazel-wheelmaker | 2/1,190 (0.17%) | 1/1 (100.00%) · 787,934,693/787,934,693 (100.00%) | 1/1 (100.00%) · 787,934,693/787,934,693 (100.00%) | 1/2 (50.00%) · 787,934,693/788,238,557 (99.96%) |
| distlib | 2/1,190 (0.17%) | 2/2 (100.00%) · 35,648,300/35,648,300 (100.00%) | 2/2 (100.00%) · 35,648,300/35,648,300 (100.00%) | 2/2 (100.00%) · 35,648,300/35,648,300 (100.00%) |
| pipcl | 2/1,190 (0.17%) | 2/2 (100.00%) · 190,364,419/190,364,419 (100.00%) | 2/2 (100.00%) · 190,364,419/190,364,419 (100.00%) | 2/2 (100.00%) · 190,364,419/190,364,419 (100.00%) |
| pyqt-qt-wheel | 2/1,190 (0.17%) | 2/2 (100.00%) · 3,755,836/3,755,836 (100.00%) | 2/2 (100.00%) · 3,755,836/3,755,836 (100.00%) | 2/2 (100.00%) · 3,755,836/3,755,836 (100.00%) |
| pyqtbuild | 2/1,190 (0.17%) | 2/2 (100.00%) · 3,814,824/3,814,824 (100.00%) | 2/2 (100.00%) · 3,814,824/3,814,824 (100.00%) | 2/2 (100.00%) · 3,814,824/3,814,824 (100.00%) |
| uv | 2/1,190 (0.17%) | 1/1 (100.00%) · 889,247/889,247 (100.00%) | 1/1 (100.00%) · 889,247/889,247 (100.00%) | 1/2 (50.00%) · 1,056,950/1,946,197 (54.31%) |
| Unknown | 1/1,190 (0.08%) | 1/1 (100.00%) · 4,426,238/4,426,238 (100.00%) | 1/1 (100.00%) · 4,426,238/4,426,238 (100.00%) | 1/1 (100.00%) · 4,426,238/4,426,238 (100.00%) |
| act | 1/1,190 (0.08%) | 1/1 (100.00%) · 269,155/269,155 (100.00%) | 1/1 (100.00%) · 269,155/269,155 (100.00%) | 1/1 (100.00%) · 269,155/269,155 (100.00%) |
| austin-dist | 1/1,190 (0.08%) | 0/1 (0.00%) · 0/1,149,262 (0.00%) | 1/1 (100.00%) · 1,149,262/1,149,262 (100.00%) | 0/1 (0.00%) · 0/1,149,262 (0.00%) |
| databricks-cli | 1/1,190 (0.08%) | 0/0 (—) · 0/0 (—) | 0/0 (—) · 0/0 (—) | 1/1 (100.00%) · 1,263,961/1,263,961 (100.00%) |
| enola | 1/1,190 (0.08%) | 0/0 (—) · 0/0 (—) | 0/0 (—) · 0/0 (—) | 1/1 (100.00%) · 255,882/255,882 (100.00%) |
| flit | 1/1,190 (0.08%) | 0/0 (—) · 0/0 (—) | 0/0 (—) · 0/0 (—) | 1/1 (100.00%) · 1,231,447/1,231,447 (100.00%) |
| getsentry/toolkit | 1/1,190 (0.08%) | 0/1 (0.00%) · 0/265,916 (0.00%) | 1/1 (100.00%) · 265,916/265,916 (100.00%) | 0/1 (0.00%) · 0/265,916 (0.00%) |
| gmsh_wheel | 1/1,190 (0.08%) | 1/1 (100.00%) · 1,249,861/1,249,861 (100.00%) | 1/1 (100.00%) · 1,249,861/1,249,861 (100.00%) | 1/1 (100.00%) · 1,249,861/1,249,861 (100.00%) |
| go-to-wheel | 1/1,190 (0.08%) | 0/0 (—) · 0/0 (—) | 0/0 (—) · 0/0 (—) | 1/1 (100.00%) · 440,234/440,234 (100.00%) |
| logfire-cli | 1/1,190 (0.08%) | 0/0 (—) · 0/0 (—) | 0/0 (—) · 0/0 (—) | 0/1 (0.00%) · 0/723,236 (0.00%) |
| pairmux-build | 1/1,190 (0.08%) | 0/0 (—) · 0/0 (—) | 0/0 (—) · 0/0 (—) | 1/1 (100.00%) · 1,034,652/1,034,652 (100.00%) |
| pyscn-create-wheel | 1/1,190 (0.08%) | 0/0 (—) · 0/0 (—) | 0/0 (—) · 0/0 (—) | 1/1 (100.00%) · 266,924/266,924 (100.00%) |
| sqlite-dist | 1/1,190 (0.08%) | 0/1 (0.00%) · 0/7,547,664 (0.00%) | 1/1 (100.00%) · 7,547,664/7,547,664 (100.00%) | 1/1 (100.00%) · 7,547,664/7,547,664 (100.00%) |
| ziglang | 1/1,190 (0.08%) | 1/1 (100.00%) · 2,768,190/2,768,190 (100.00%) | 0/0 (—) · 0/0 (—) | 1/1 (100.00%) · 2,768,190/2,768,190 (100.00%) |

Rust, Go and Zig coverage is binary-level and includes any matching scanner language evidence. Language rows can overlap.

| Headline view | Language | Binaries in view | Full RELRO | Partial RELRO | BIND_NOW | NX | IBT | SHSTK |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| first party | rust | 352/8,080 (4.36%) | 342/352 (97.16%) | 9/352 (2.56%) | 343/352 (97.44%) | 352/352 (100.00%) | 0/352 (0.00%) | 0/352 (0.00%) |
| first party | go | 19/8,080 (0.24%) | 0/19 (0.00%) | 9/19 (47.37%) | 0/19 (0.00%) | 19/19 (100.00%) | 0/19 (0.00%) | 0/19 (0.00%) |
| first party | zig | 12/8,080 (0.15%) | 9/12 (75.00%) | 3/12 (25.00%) | 9/12 (75.00%) | 12/12 (100.00%) | 0/12 (0.00%) | 0/12 (0.00%) |
| bundled | rust | 6/1,648 (0.36%) | 5/6 (83.33%) | 1/6 (16.67%) | 5/6 (83.33%) | 6/6 (100.00%) | 0/6 (0.00%) | 0/6 (0.00%) |
| bundled | go | 1/1,648 (0.06%) | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) |
| bundled | zig | 0/1,648 (0.00%) | 0/0 (—) | 0/0 (—) | 0/0 (—) | 0/0 (—) | 0/0 (—) | 0/0 (—) |

### npm

| Compiler group | All C/C++ | Any listed gap | No canary | FORTIFY gap | Full RELRO gap |
| --- | --- | --- | --- | --- | --- |
| Clang | 1/99 (1.01%) | 1/99 (1.01%) | 1/33 (3.03%) | 1/87 (1.15%) | 0/91 (0.00%) |
| Multiple compiler families | 12/99 (12.12%) | 12/99 (12.12%) | 6/33 (18.18%) | 11/87 (12.64%) | 8/91 (8.79%) |
| Other Red Hat GCC | 5/99 (5.05%) | 5/99 (5.05%) | 4/33 (12.12%) | 5/87 (5.75%) | 5/91 (5.49%) |
| Other Red Hat GCC + Red Hat devtoolset signature | 1/99 (1.01%) | 1/99 (1.01%) | 0/33 (0.00%) | 1/87 (1.15%) | 1/91 (1.10%) |
| Other Red Hat GCC + Red Hat gcc-toolset signature | 5/99 (5.05%) | 5/99 (5.05%) | 2/33 (6.06%) | 5/87 (5.75%) | 3/91 (3.30%) |
| Red Hat devtoolset signature | 4/99 (4.04%) | 4/99 (4.04%) | 3/33 (9.09%) | 4/87 (4.60%) | 4/91 (4.40%) |
| Red Hat gcc-toolset signature | 18/99 (18.18%) | 18/99 (18.18%) | 6/33 (18.18%) | 16/87 (18.39%) | 18/91 (19.78%) |
| Ubuntu/Debian GCC | 53/99 (53.54%) | 53/99 (53.54%) | 11/33 (33.33%) | 44/87 (50.57%) | 52/91 (57.14%) |

These signature shares include binaries with multiple compiler families. A binary can appear in more than one row.

| Signature present | Any listed gap | No canary | FORTIFY gap | Full RELRO gap |
| --- | --- | --- | --- | --- |
| Red Hat devtoolset or gcc-toolset | 28/99 (28.28%) | 11/33 (33.33%) | 26/87 (29.89%) | 26/91 (28.57%) |
| Ubuntu or Debian GCC | 64/99 (64.65%) | 17/33 (51.52%) | 54/87 (62.07%) | 59/91 (64.84%) |
| Clang | 12/99 (12.12%) | 7/33 (21.21%) | 11/87 (12.64%) | 8/91 (8.79%) |

<details>
<summary>Exact compiler comments on affected C/C++ binaries</summary>

| Producer comment | Binaries with any gap | Within this comment |
| --- | --- | --- |
| GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | 13/99 (13.13%) | 13/13 (100.00%) |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11) | 11/99 (11.11%) | 11/11 (100.00%) |
| GCC: (GNU) 12.1.1 20220628 (Red Hat 12.1.1-3) | 9/99 (9.09%) | 9/9 (100.00%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0 | 9/99 (9.09%) | 9/9 (100.00%) |
| GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | 8/99 (8.08%) | 8/8 (100.00%) |
| GCC: (Debian 12.2.0-14+deb12u1) 12.2.0 | 7/99 (7.07%) | 7/7 (100.00%) |
| GCC: (Ubuntu 13.3.0-6ubuntu2~24.04) 13.3.0 | 6/99 (6.06%) | 6/6 (100.00%) |
| GCC: (GNU) 11.2.1 20220127 (Red Hat 11.2.1-9) | 5/99 (5.05%) | 5/5 (100.00%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0 | 5/99 (5.05%) | 5/5 (100.00%) |
| GCC: (Debian 10.2.1-6) 10.2.1 20210110 | 3/99 (3.03%) | 3/3 (100.00%) |
| GCC: (GNU) 7.3.1 20180303 (Red Hat 7.3.1-5) | 3/99 (3.03%) | 3/3 (100.00%) |
| GCC: (Debian 14.2.0-19) 14.2.0 | 2/99 (2.02%) | 2/2 (100.00%) |
| GCC: (GNU) 10.2.1 20210130 (Red Hat 10.2.1-11) | 2/99 (2.02%) | 2/2 (100.00%) |
| GCC: (GNU) 12.2.1 20221121 (Red Hat 12.2.1-7) | 2/99 (2.02%) | 2/2 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-30) | 2/99 (2.02%) | 2/2 (100.00%) |
| GCC: (Ubuntu 12.3.0-1ubuntu1~22.04.3) 12.3.0 | 2/99 (2.02%) | 2/2 (100.00%) |
| GCC: (Ubuntu 14.2.0-4ubuntu2~24.04.1) 14.2.0 | 2/99 (2.02%) | 2/2 (100.00%) |
| Linker: LLD 23.1.5 (https://github.com/llvm/llvm-project.git 392dfff97d29b59d77e5cac6d4b6ef2585fe7117) | 2/99 (2.02%) | 2/2 (100.00%) |
| clang version 23.1.5 (https://github.com/llvm/llvm-project.git 392dfff97d29b59d77e5cac6d4b6ef2585fe7117) | 2/99 (2.02%) | 2/2 (100.00%) |
| Debian clang version 21.1.5 (++20251023083244+45afac62e373-1~exp1~20251023083401.50) | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (Debian 8.3.0-6) 8.3.0 | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (GNU) 11.5.0 20240719 (Red Hat 11.5.0-14) | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (GNU) 13.3.1 20240611 (Red Hat 13.3.1-2) | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (GNU) 14.2.0 | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-16) | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-44) | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-28) | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-29) | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-4) | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (Ubuntu 10.3.0-1ubuntu1~20.04) 10.3.0 | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (Ubuntu 10.5.0-1ubuntu1~22.04.3) 10.5.0 | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (Ubuntu 15.2.0-16ubuntu1) 15.2.0 | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (Ubuntu 5.4.0-6ubuntu1~16.04.11) 5.4.0 20160609 | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (Ubuntu 5.4.0-6ubuntu1~16.04.12) 5.4.0 20160609 | 1/99 (1.01%) | 1/1 (100.00%) |
| GCC: (Ubuntu 7.5.0-3ubuntu1~18.04) 7.5.0 | 1/99 (1.01%) | 1/1 (100.00%) |
| Linker: LLD 18.1.8 | 1/99 (1.01%) | 1/1 (100.00%) |
| Linker: LLD 20.1.8 | 1/99 (1.01%) | 1/1 (100.00%) |
| Linker: LLD 22.1.8 | 1/99 (1.01%) | 1/1 (100.00%) |
| Linker: LLD 24.0.0 (https://chromium.googlesource.com/a/external/github.com/llvm/llvm-project 7ba4f04e19704e79edaa8659836769fe7981c5ee) | 1/99 (1.01%) | 1/1 (100.00%) |
| Linker: Ubuntu LLD 18.1.3 | 1/99 (1.01%) | 1/1 (100.00%) |
| Ubuntu clang version 11.0.0-2~ubuntu20.04.1 | 1/99 (1.01%) | 1/1 (100.00%) |
| Ubuntu clang version 18.1.3 (1ubuntu1) | 1/99 (1.01%) | 1/1 (100.00%) |
| clang version 18.1.8 | 1/99 (1.01%) | 1/1 (100.00%) |
| clang version 20.1.8 | 1/99 (1.01%) | 1/1 (100.00%) |
| clang version 21.0.0 (https://github.com/swiftlang/llvm-project.git 4e6cdf5caf79efbe1fab78387437ad6372c4b8df) | 1/99 (1.01%) | 1/1 (100.00%) |
| clang version 21.0.0 (https://github.com/swiftlang/llvm-project.git 903b9faaae5c43ecc9b7e33f8db9c94c7429374a) | 1/99 (1.01%) | 1/1 (100.00%) |
| clang version 22.1.8 | 1/99 (1.01%) | 1/1 (100.00%) |
| clang version 24.0.0git (https://chromium.googlesource.com/a/external/github.com/llvm/llvm-project 7ba4f04e19704e79edaa8659836769fe7981c5ee) | 1/99 (1.01%) | 1/1 (100.00%) |
| clang version 7.0.0 (tags/RELEASE_700/final) | 1/99 (1.01%) | 1/1 (100.00%) |

</details>

The packaging groups use first-party packages. Each gap cell shows package count then downloads, within its row. Wheel Generator identifies the writer recorded in WHEEL and can differ from the build backend. npm labels describe artifact delivery.

| npm mechanism | First-party packages | Any C/C++ canary gap | Applicable FORTIFY gap | Any full RELRO gap |
| --- | --- | --- | --- | --- |
| platform_package | 131/179 (73.18%) | 10/27 (37.04%) · 81,893,694/364,475,251 (22.47%) | 25/25 (100.00%) · 309,238,230/309,238,230 (100.00%) | 28/131 (21.37%) · 372,666,596/2,154,385,245 (17.30%) |
| prebuildify | 39/179 (21.79%) | 9/39 (23.08%) · 19,977,123/121,012,573 (16.51%) | 35/35 (100.00%) · 103,929,888/103,929,888 (100.00%) | 39/39 (100.00%) · 121,012,573/121,012,573 (100.00%) |
| prebuild-install | 6/179 (3.35%) | 5/6 (83.33%) · 22,763,897/25,695,926 (88.59%) | 6/6 (100.00%) · 25,695,926/25,695,926 (100.00%) | 6/6 (100.00%) · 25,695,926/25,695,926 (100.00%) |
| other_install_release | 2/179 (1.12%) | 2/2 (100.00%) · 7,663,073/7,663,073 (100.00%) | 2/2 (100.00%) · 7,663,073/7,663,073 (100.00%) | 2/2 (100.00%) · 7,663,073/7,663,073 (100.00%) |
| @mapbox/node-pre-gyp | 1/179 (0.56%) | 1/1 (100.00%) · 1,845,250/1,845,250 (100.00%) | 1/1 (100.00%) · 1,845,250/1,845,250 (100.00%) | 1/1 (100.00%) · 1,845,250/1,845,250 (100.00%) |

Rust, Go and Zig coverage is binary-level and includes any matching scanner language evidence. Language rows can overlap.

| Headline view | Language | Binaries in view | Full RELRO | Partial RELRO | BIND_NOW | NX | IBT | SHSTK |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| first party | rust | 115/217 (53.00%) | 107/115 (93.04%) | 0/115 (0.00%) | 109/115 (94.78%) | 114/115 (99.13%) | 2/115 (1.74%) | 2/115 (1.74%) |
| first party | go | 1/217 (0.46%) | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) |
| first party | zig | 5/217 (2.30%) | 5/5 (100.00%) | 0/5 (0.00%) | 5/5 (100.00%) | 5/5 (100.00%) | 0/5 (0.00%) | 0/5 (0.00%) |
| bundled | rust | 8/232 (3.45%) | 6/8 (75.00%) | 2/8 (25.00%) | 6/8 (75.00%) | 5/8 (62.50%) | 0/8 (0.00%) | 0/8 (0.00%) |
| bundled | go | 0/232 (0.00%) | 0/0 (—) | 0/0 (—) | 0/0 (—) | 0/0 (—) | 0/0 (—) | 0/0 (—) |
| bundled | zig | 0/232 (0.00%) | 0/0 (—) | 0/0 (—) | 0/0 (—) | 0/0 (—) | 0/0 (—) | 0/0 (—) |

## Other ELF populations

The inventory denominator is all successfully parsed ELF records in that ecosystem, including relocatable files. Architectures appear before any libc classification, so the musl row describes x86-64 only. The npm tarball mechanism subtotal spans all ELF architectures and overlaps the inventory rows.

| ELF population | PyPI binaries | npm binaries |
| --- | --- | --- |
| Headline | 9,728/9,803 (99.23%) | 449/1,458 (30.80%) |
| EM_386 | 1/9,803 (0.01%) | 36/1,458 (2.47%) |
| EM_AARCH64 | 4/9,803 (0.04%) | 368/1,458 (25.24%) |
| EM_AMDGPU | 1/9,803 (0.01%) | 0/1,458 (0.00%) |
| EM_ARM | 0/9,803 (0.00%) | 88/1,458 (6.04%) |
| EM_LOONGARCH | 0/9,803 (0.00%) | 7/1,458 (0.48%) |
| EM_MIPS | 0/9,803 (0.00%) | 3/1,458 (0.21%) |
| EM_PPC64 | 0/9,803 (0.00%) | 18/1,458 (1.23%) |
| EM_RISCV | 0/9,803 (0.00%) | 27/1,458 (1.85%) |
| EM_S390 | 0/9,803 (0.00%) | 16/1,458 (1.10%) |
| x86-64 · musl | 0/9,803 (0.00%) | 160/1,458 (10.97%) |
| Relocatable or other non-loadable ELF | 69/9,803 (0.70%) | 13/1,458 (0.89%) |
| Other npm tarballs · x86-64 glibc | 0/9,803 (0.00%) | 107/1,458 (7.34%) |
| x86-64 · other OS | 0/9,803 (0.00%) | 49/1,458 (3.36%) |
| x86-64 glibc · outside prebuild path | 0/9,803 (0.00%) | 7/1,458 (0.48%) |
| x86-64 · libc unresolved | 0/9,803 (0.00%) | 110/1,458 (7.54%) |
| Other npm tarballs · all parsed ELF | — | 789/1,458 (54.12%) |

Other bundled ELF accounts for 431/649 (66.41%) scanned npm artifacts. The rates below cover the hosted executables and shared objects in those artifacts. For these unfiltered ELF populations CET uses x86 only.

| Protection and filter | Packages | Downloads |
| --- | --- | --- |
| Canary missing in any C/C++ binary | 43/81 (53.09%) | 288,759,908/551,597,006 (52.35%) |
| Canary missing in all C/C++ binaries | 26/81 (32.10%) | 55,099,247/551,597,006 (9.99%) |
| FORTIFY · fortified | 0/81 (0.00%) | 0/551,597,006 (0.00%) |
| FORTIFY · partial | 6/81 (7.41%) | 14,092,844/551,597,006 (2.55%) |
| FORTIFY · unfortified | 69/81 (85.19%) | 456,800,001/551,597,006 (82.81%) |
| FORTIFY · not applicable | 6/81 (7.41%) | 80,704,161/551,597,006 (14.63%) |
| RELRO · full | 273/431 (63.34%) | 1,779,329,158/2,581,037,029 (68.94%) |
| RELRO · partial | 71/431 (16.47%) | 482,574,066/2,581,037,029 (18.70%) |
| RELRO · none | 87/431 (20.19%) | 319,133,805/2,581,037,029 (12.36%) |
| BIND_NOW · all | 273/431 (63.34%) | 1,779,329,158/2,581,037,029 (68.94%) |
| NX · all | 415/431 (96.29%) | 2,513,825,188/2,581,037,029 (97.40%) |
| CET IBT · all | 3/190 (1.58%) | 19,853,652/1,753,848,560 (1.13%) |
| CET SHSTK · all | 3/190 (1.58%) | 19,853,652/1,753,848,560 (1.13%) |

### Protection markers outside the headline

Each denominator is loadable ELF files in its ecosystem and population. Canary uses C/C++ files, FORTIFY uses applicable C/C++ files, and CET uses x86 files.

| Ecosystem | ELF population | Canary | Fortified | Full RELRO | BIND_NOW | NX | IBT | SHSTK |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| npm | EM_386 | 17/26 (65.38%) | 1/13 (7.69%) | 18/36 (50.00%) | 18/36 (50.00%) | 35/36 (97.22%) | 0/36 (0.00%) | 0/36 (0.00%) |
| npm | EM_AARCH64 | 119/192 (61.98%) | 1/177 (0.56%) | 183/368 (49.73%) | 183/368 (49.73%) | 362/368 (98.37%) | 0/0 (—) | 0/0 (—) |
| npm | EM_ARM | 21/42 (50.00%) | 0/39 (0.00%) | 57/88 (64.77%) | 57/88 (64.77%) | 88/88 (100.00%) | 0/0 (—) | 0/0 (—) |
| npm | EM_LOONGARCH | 0/0 (—) | 0/0 (—) | 5/7 (71.43%) | 5/7 (71.43%) | 7/7 (100.00%) | 0/0 (—) | 0/0 (—) |
| npm | EM_MIPS | 0/0 (—) | 0/0 (—) | 0/3 (0.00%) | 0/3 (0.00%) | 3/3 (100.00%) | 0/0 (—) | 0/0 (—) |
| npm | EM_PPC64 | 1/2 (50.00%) | 0/2 (0.00%) | 12/18 (66.67%) | 12/18 (66.67%) | 18/18 (100.00%) | 0/0 (—) | 0/0 (—) |
| npm | EM_RISCV | 0/2 (0.00%) | 0/2 (0.00%) | 18/27 (66.67%) | 18/27 (66.67%) | 27/27 (100.00%) | 0/0 (—) | 0/0 (—) |
| npm | EM_S390 | 0/1 (0.00%) | 0/1 (0.00%) | 10/16 (62.50%) | 10/16 (62.50%) | 16/16 (100.00%) | 0/0 (—) | 0/0 (—) |
| npm | x86-64 · musl | 68/82 (82.93%) | 0/77 (0.00%) | 141/160 (88.12%) | 141/160 (88.12%) | 160/160 (100.00%) | 0/160 (0.00%) | 0/160 (0.00%) |
| npm | Other npm tarballs · x86-64 glibc | 46/78 (58.97%) | 0/66 (0.00%) | 40/107 (37.38%) | 40/107 (37.38%) | 107/107 (100.00%) | 25/107 (23.36%) | 25/107 (23.36%) |
| npm | x86-64 · other OS | 14/17 (82.35%) | 1/14 (7.14%) | 32/49 (65.31%) | 32/49 (65.31%) | 39/49 (79.59%) | 0/49 (0.00%) | 0/49 (0.00%) |
| npm | x86-64 glibc · outside prebuild path | 7/7 (100.00%) | 0/7 (0.00%) | 0/7 (0.00%) | 0/7 (0.00%) | 7/7 (100.00%) | 6/7 (85.71%) | 6/7 (85.71%) |
| npm | x86-64 · libc unresolved | 3/42 (7.14%) | 0/3 (0.00%) | 18/110 (16.36%) | 18/110 (16.36%) | 110/110 (100.00%) | 4/110 (3.64%) | 4/110 (3.64%) |
| pypi | EM_386 | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) | 0/1 (0.00%) | 1/1 (100.00%) | 0/1 (0.00%) | 0/1 (0.00%) |
| pypi | EM_AARCH64 | 0/4 (0.00%) | 0/0 (—) | 0/4 (0.00%) | 0/4 (0.00%) | 4/4 (100.00%) | 0/0 (—) | 0/0 (—) |
| pypi | EM_AMDGPU | 0/0 (—) | 0/0 (—) | 0/1 (0.00%) | 0/1 (0.00%) | 1/1 (100.00%) | 0/0 (—) | 0/0 (—) |

## Windows and macOS binary slice

Denominators are successfully parsed files of each format and ecosystem. These are incidental members of the sampled artifacts. PE includes managed and nonstandard machine IDs, so aggregate PE rates describe image flags across the scanner's full PE slice. Mach-O canary requires a marker in all slices and FORTIFY shows any checked import. arm64e is measured only among arm64 slices, including those inside universal files.

### Windows PE

| Marker | PyPI | npm |
| --- | --- | --- |
| /GS cookie | 18/402 (4.48%) | 261/285 (91.58%) |
| CFG | 18/402 (4.48%) | 250/285 (87.72%) |
| DYNAMIC_BASE | 402/402 (100.00%) | 283/285 (99.30%) |
| HIGH_ENTROPY_VA | 390/402 (97.01%) | 242/285 (84.91%) |
| NX_COMPAT | 402/402 (100.00%) | 285/285 (100.00%) |
| CET-compat | 0/402 (0.00%) | 10/285 (3.51%) |

### macOS Mach-O

| Marker | PyPI | npm |
| --- | --- | --- |
| Canary | 10/10 (100.00%) | 224/331 (67.67%) |
| FORTIFY import | 6/10 (60.00%) | 74/331 (22.36%) |
| arm64e | 0/2 (0.00%) | 0/185 (0.00%) |

## Most-downloaded packages with both gaps in the same binary

A package qualifies if a first-party headline C/C++ binary has neither a canary marker nor any checked FORTIFY import and has at least one candidate FORTIFY import. Sort uses the native registry's published download count. The two registry windows differ, so the combined ordering is descriptive.

- PyPI has 607/767 (79.14%) qualifying projects among those with applicable first-party C/C++ FORTIFY imports.
- npm has 24/69 (34.78%) qualifying projects among those with applicable first-party C/C++ FORTIFY imports.

| Ecosystem | Rank | Project | Version | Downloads | Affected/eligible binaries | Wheel Generator or npm mechanism |
| --- | --- | --- | --- | --- | --- | --- |
| pypi | 7 | charset-normalizer | 3.5.3 | 1,527,784,869 | 2/2 (100.00%) | setuptools (84.2.1) |
| pypi | 10 | pyyaml | 6.0.4 | 1,324,717,329 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 12 | cffi | 2.1.1 | 1,273,720,277 | 1/1 (100.00%) | setuptools (83.0.0) |
| pypi | 18 | numpy | 2.6.0rc1 | 1,152,163,457 | 16/16 (100.00%) | meson |
| pypi | 30 | markupsafe | 3.0.4 | 844,835,786 | 1/1 (100.00%) | setuptools (84.0.0) |
| pypi | 33 | protobuf | 8.38.0rc1 | 787,934,693 | 1/1 (100.00%) | bazel-wheelmaker 1.0 |
| pypi | 40 | pandas | 3.1.2 | 714,859,920 | 45/45 (100.00%) | meson |
| pypi | 41 | pillow | 13.0.0 | 714,619,152 | 5/5 (100.00%) | setuptools (84.0.0) |
| pypi | 59 | multidict | 7.2.1 | 574,869,389 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 61 | yarl | 1.25.1 | 562,947,119 | 1/1 (100.00%) | setuptools (84.0.0) |
| pypi | 62 | aiohttp | 3.14.5 | 560,918,969 | 3/3 (100.00%) | setuptools (84.0.0) |
| pypi | 65 | propcache | 0.5.4 | 548,635,556 | 1/1 (100.00%) | setuptools (84.0.0) |
| pypi | 67 | frozenlist | 1.8.0 | 522,254,263 | 1/1 (100.00%) | setuptools (80.9.0) |
| pypi | 79 | wrapt | 2.6.0.dev1 | 470,999,393 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 82 | lxml | 7.0.0b1 | 437,957,203 | 7/7 (100.00%) | setuptools (84.0.0) |
| pypi | 85 | sqlalchemy | 2.1.10 | 429,137,760 | 5/5 (100.00%) | setuptools (84.2.1) |
| pypi | 86 | scipy | 1.18.1 | 427,814,466 | 97/97 (100.00%) | meson |
| pypi | 89 | pyarrow | 26.0.1 | 415,344,057 | 33/38 (86.84%) | scikit-build-core 1.1.1 |
| pypi | 90 | greenlet | 3.5.6 | 412,634,806 | 1/1 (100.00%) | setuptools (84.0.0) |
| pypi | 91 | regex | 2026.12.10 | 409,671,632 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 93 | psutil | 7.2.2 | 404,620,242 | 1/1 (100.00%) | setuptools (80.10.1) |
| pypi | 119 | wcwidth | 0.9.6 | 298,042,273 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 124 | uvloop | 0.24.0 | 292,668,995 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 129 | httptools | 0.9.0 | 282,252,082 | 1/1 (100.00%) | setuptools (82.0.1) |
| pypi | 130 | fonttools | 4.69.1 | 276,851,112 | 2/2 (100.00%) | setuptools (84.2.1) |
| pypi | 136 | tomli | 2.5.0 | 256,037,660 | 1/1 (100.00%) | setuptools (84.0.0) |
| pypi | 146 | msgpack | 1.2.4 | 234,833,285 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 148 | psycopg2-binary | 2.9.13 | 234,117,762 | 1/1 (100.00%) | setuptools (84.0.0) |
| pypi | 157 | psycopg-binary | 3.3.10 | 225,801,099 | 2/2 (100.00%) | setuptools (84.1.0) |
| pypi | 158 | scikit-learn | 1.10.0 | 225,320,105 | 67/67 (100.00%) | meson |
| pypi | 171 | mypy | 2.4.1 | 203,866,367 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 177 | zstandard | 0.26.0 | 193,684,489 | 2/2 (100.00%) | setuptools (84.2.1) |
| pypi | 178 | kiwisolver | 1.5.1 | 193,601,025 | 1/1 (100.00%) | setuptools (84.0.0) |
| pypi | 181 | pymupdf | 2.2 | 188,113,291 | 5/6 (83.33%) | pipcl |
| pypi | 184 | contourpy | 1.4.0 | 185,766,672 | 1/1 (100.00%) | meson |
| pypi | 198 | librt | 0.17.0 | 171,537,491 | 5/5 (100.00%) | setuptools (84.2.1) |
| pypi | 206 | chardet | 7.7.0 | 162,162,142 | 2/2 (100.00%) | hatchling 1.32.4 |
| pypi | 212 | xxhash | 4.1.0 | 159,059,337 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 228 | asyncpg | 0.32.0 | 149,864,487 | 3/3 (100.00%) | setuptools (84.0.0) |
| pypi | 242 | rapidfuzz | 3.14.7 | 141,832,528 | 7/8 (87.50%) | scikit-build-core 1.1.2 |
| pypi | 271 | brotli | 1.2.1 | 122,228,063 | 1/1 (100.00%) | setuptools (84.2.1) |
| pypi | 274 | pyzmq | 27.3.0 | 120,713,701 | 1/1 (100.00%) | scikit-build-core 1.1.2 |
| pypi | 288 | black | 26.12.0 | 109,985,700 | 1/1 (100.00%) | hatchling 1.33.0 |
| pypi | 293 | snowflake-connector-python | 5.3.0 | 107,436,544 | 6/6 (100.00%) | hatchling 1.33.0 |
| pypi | 308 | debugpy | 1.8.22 | 97,434,161 | 2/3 (66.67%) | setuptools (84.0.0) |
| pypi | 309 | cython | 3.3.2 | 96,777,392 | 19/19 (100.00%) | setuptools (82.0.1) |
| pypi | 317 | duckdb | 2.1.0.dev2611161157 | 93,527,878 | 1/1 (100.00%) | scikit-build-core 1.1.2 |
| pypi | 319 | isort | 10.0.0b3 | 93,084,734 | 1/1 (100.00%) | hatchling 1.33.0 |
| pypi | 335 | pycryptodome | 4.7.0 | 85,710,441 | 34/34 (100.00%) | setuptools (84.2.1) |
| pypi | 336 | argon2-cffi-bindings | 26.2.0 | 85,655,094 | 1/1 (100.00%) | scikit-build-core 1.1.2 |

## Root causes

One agent label per affected package, joined to the scan by ecosystem and project, with the
version and artifact verified. The PyPI top 200 are the most-downloaded PyPI gap packages.
Shard `s11` is the random sample of 25 from the remaining PyPI gap packages. The npm cohort
is the full set of 75 npm gap packages. Package and download shares use the entire labeled
cohort shown, including missing tool labels. Tool counts and change mappings use the primary
`tool` field in the submitted label. The combined PyPI row set describes both labeled strata
together. Its selection weights differ from those of the full PyPI gap population.

### PyPI · all labeled

| root_cause | Packages | Downloads |
| --- | --- | --- |
| `toolchain_default` | 161/225 (71.56%) | 20,223,413,839/25,834,115,495 (78.28%) |
| `project_override` | 28/225 (12.44%) | 4,522,867,155/25,834,115,495 (17.51%) |
| `vendored_build` | 14/225 (6.22%) | 464,959,896/25,834,115,495 (1.80%) |
| `other` | 22/225 (9.78%) | 622,874,605/25,834,115,495 (2.41%) |

| tool | Packages | Downloads |
| --- | --- | --- |
| `manylinux_image` | 127/225 (56.44%) | 18,998,424,517/25,834,115,495 (73.54%) |
| No tool label | 44/225 (19.56%) | 1,264,937,064/25,834,115,495 (4.90%) |
| `scikit_build_core_cmake` | 21/225 (9.33%) | 1,124,011,279/25,834,115,495 (4.35%) |
| `cmake_custom` | 12/225 (5.33%) | 337,213,734/25,834,115,495 (1.31%) |
| `meson_python` | 11/225 (4.89%) | 3,087,252,215/25,834,115,495 (11.95%) |
| `other_tool` | 6/225 (2.67%) | 183,742,427/25,834,115,495 (0.71%) |
| `bazel` | 4/225 (1.78%) | 838,534,259/25,834,115,495 (3.25%) |

### PyPI top 200

| root_cause | Packages | Downloads |
| --- | --- | --- |
| `toolchain_default` | 145/200 (72.50%) | 20,204,542,086/25,798,581,869 (78.32%) |
| `project_override` | 23/200 (11.50%) | 4,511,418,271/25,798,581,869 (17.49%) |
| `vendored_build` | 12/200 (6.00%) | 460,720,492/25,798,581,869 (1.79%) |
| `other` | 20/200 (10.00%) | 621,901,020/25,798,581,869 (2.41%) |

| tool | Packages | Downloads |
| --- | --- | --- |
| `manylinux_image` | 117/200 (58.50%) | 18,986,741,474/25,798,581,869 (73.60%) |
| No tool label | 35/200 (17.50%) | 1,248,275,191/25,798,581,869 (4.84%) |
| `scikit_build_core_cmake` | 18/200 (9.00%) | 1,122,742,881/25,798,581,869 (4.35%) |
| `meson_python` | 11/200 (5.50%) | 3,087,252,215/25,798,581,869 (11.97%) |
| `cmake_custom` | 10/200 (5.00%) | 331,611,180/25,798,581,869 (1.29%) |
| `other_tool` | 5/200 (2.50%) | 183,424,669/25,798,581,869 (0.71%) |
| `bazel` | 4/200 (2.00%) | 838,534,259/25,798,581,869 (3.25%) |

### PyPI random tail

| root_cause | Packages | Downloads |
| --- | --- | --- |
| `toolchain_default` | 16/25 (64.00%) | 18,871,753/35,533,626 (53.11%) |
| `project_override` | 5/25 (20.00%) | 11,448,884/35,533,626 (32.22%) |
| `vendored_build` | 2/25 (8.00%) | 4,239,404/35,533,626 (11.93%) |
| `other` | 2/25 (8.00%) | 973,585/35,533,626 (2.74%) |

| tool | Packages | Downloads |
| --- | --- | --- |
| `manylinux_image` | 10/25 (40.00%) | 11,683,043/35,533,626 (32.88%) |
| No tool label | 9/25 (36.00%) | 16,661,873/35,533,626 (46.89%) |
| `scikit_build_core_cmake` | 3/25 (12.00%) | 1,268,398/35,533,626 (3.57%) |
| `cmake_custom` | 2/25 (8.00%) | 5,602,554/35,533,626 (15.77%) |
| `other_tool` | 1/25 (4.00%) | 317,758/35,533,626 (0.89%) |

### npm

| root_cause | Packages | Downloads |
| --- | --- | --- |
| `toolchain_default` | 55/75 (73.33%) | 451,308,730/520,692,073 (86.67%) |
| `project_override` | 5/75 (6.67%) | 15,738,172/520,692,073 (3.02%) |
| `vendored_build` | 9/75 (12.00%) | 34,584,943/520,692,073 (6.64%) |
| `other` | 6/75 (8.00%) | 19,060,228/520,692,073 (3.66%) |

| tool | Packages | Downloads |
| --- | --- | --- |
| `node_gyp` | 43/75 (57.33%) | 429,628,397/520,692,073 (82.51%) |
| No tool label | 15/75 (20.00%) | 50,959,216/520,692,073 (9.79%) |
| `other_tool` | 6/75 (8.00%) | 20,059,548/520,692,073 (3.85%) |
| `cmake_custom` | 5/75 (6.67%) | 10,297,640/520,692,073 (1.98%) |
| `prebuildify_cross` | 5/75 (6.67%) | 7,902,022/520,692,073 (1.52%) |
| `node_pre_gyp` | 1/75 (1.33%) | 1,845,250/520,692,073 (0.35%) |

Toolchain defaults account for 16/25 (64.00%) in the tail versus 145/200 (72.50%) in the top cohort. Project overrides account for 5/25 (20.00%) in the tail versus 23/200 (11.50%) in the top cohort. `manylinux_image` labels account for 10/25 (40.00%) in the tail versus 117/200 (58.50%) in the top cohort. The 25-project tail leaves substantial uncertainty about how large those differences are.

### Share of labeled gap packages reached by toolchain changes

Each change requires `fixable_by_toolchain = yes`. These figures count packages whose labeled
build would receive the change. They estimate potential fixes before rebuilds verify closure
of the observed gaps. The stages are cumulative unions. Download totals use the registry
windows described above.

- **A** · Manylinux/cibuildwheel opt-in exporting `CFLAGS`, `CXXFLAGS` and `LDFLAGS`. Tool values are `manylinux_image`, `meson_python`, `scikit_build_core_cmake`, `cmake_custom`. `cmake_custom` also requires labeled cibuildwheel use for a manylinux image.
- **B** · node-gyp opt-in. Tool values are `node_gyp`, `prebuildify_cross`, `node_pre_gyp`.
- **C** · maturin/cc-rs `LDFLAGS` fix. Tool values are `maturin_cc`, `setuptools_rust`.

| Ecosystem or cohort | Changes | Gap packages reached | Downloads reached |
| --- | --- | --- | --- |
| PyPI · all labeled | A | 149/225 (66.22%) | 20,031,549,969/25,834,115,495 (77.54%) |
| PyPI · all labeled | A+B | 149/225 (66.22%) | 20,031,549,969/25,834,115,495 (77.54%) |
| PyPI · all labeled | A+B+C | 149/225 (66.22%) | 20,031,549,969/25,834,115,495 (77.54%) |
| npm | A | 0/75 (0.00%) | 0/520,692,073 (0.00%) |
| npm | A+B | 49/75 (65.33%) | 439,375,669/520,692,073 (84.38%) |
| npm | A+B+C | 49/75 (65.33%) | 439,375,669/520,692,073 (84.38%) |
| PyPI top 200 | A | 136/200 (68.00%) | 20,018,598,528/25,798,581,869 (77.60%) |
| PyPI top 200 | A+B | 136/200 (68.00%) | 20,018,598,528/25,798,581,869 (77.60%) |
| PyPI top 200 | A+B+C | 136/200 (68.00%) | 20,018,598,528/25,798,581,869 (77.60%) |
| PyPI random tail | A | 13/25 (52.00%) | 12,951,441/35,533,626 (36.45%) |
| PyPI random tail | A+B | 13/25 (52.00%) | 12,951,441/35,533,626 (36.45%) |
| PyPI random tail | A+B+C | 13/25 (52.00%) | 12,951,441/35,533,626 (36.45%) |

Neither tool mapped to C appears in the 300 primary tool labels.

[Share of gap per build tool](charts/gap-share-by-build-tool.svg) · [Fixed by N changes](charts/fixed-by-toolchain-changes.svg)

### Scan-only classifier for change A

The positive reference label is a manylinux-image or equivalent build with `fixable_by_toolchain = yes`,
using the change A mapping above. A prediction requires a PyPI C/C++ gap package with no npm
mechanism, a Wheel Generator in the allowlist below, and a Red Hat devtoolset or gcc-toolset
signature in at least one affected binary's compiler comments. If an affected binary contributes
another recognized family, only other Red Hat GCC is allowed. Ubuntu/Debian GCC, Clang and other
recognized producers therefore rule out a positive prediction. An unrecognized comment supplies
no compiler evidence. The rule uses scan and manifest fields.

Wheel Generator allowlist · `bdist_wheel`, `hatchling`, `meson`, `meson-python`, `scikit-build-core`, `setuptools`, `skbuild`.

I compared rule variants on the top 200 before evaluating the random tail. The all-label metrics include that development cohort. npm contributes no positive labels for A. Precision divides true positives by predicted positives. Recall divides true positives by labeled positives.

| Evaluation cohort | Labels | TP | FP | FN | TN | Precision | Recall |
| --- | --- | --- | --- | --- | --- | --- | --- |
| All agent labels | 300 | 142 | 37 | 7 | 114 | 142/179 (79.33%) | 142/149 (95.30%) |
| PyPI · all labeled | 225 | 142 | 37 | 7 | 39 | 142/179 (79.33%) | 142/149 (95.30%) |
| PyPI top 200 | 200 | 131 | 30 | 5 | 34 | 131/161 (81.37%) | 131/136 (96.32%) |
| PyPI random tail | 25 | 11 | 7 | 2 | 5 | 11/18 (61.11%) | 11/13 (84.62%) |
| npm | 75 | 0 | 0 | 0 | 75 | 0/0 (—) | 0/0 (—) |

The estimates below are raw positive prediction shares over all gap packages in `attrib_input.jsonl`, including packages with agent labels. Download estimates stay within each ecosystem.

| Population | Predicted fixable by A | Download-weighted prediction share |
| --- | --- | --- |
| PyPI | 661/855 (77.31%) | 24,151,928,633/26,925,792,200 (89.70%) |
| npm | 0/75 (0.00%) | 0/520,692,073 (0.00%) |
| All gap packages | 661/930 (71.08%) | Different registry download windows |

Measured precision was 142/179 (79.33%) across all labels and 11/18 (61.11%) in the held-out random tail. The extrapolation can include false positives and miss eligible packages. It can also misclassify CFLAGS overrides and prebuilt objects that retain a manylinux compiler signature.

## Validation

Artifact counts use exact manifest identities. Completed artifacts come from the fetcher completion markers, corroborated by scanner rows or wheel metadata. An artifact can complete with zero native records. Fetch errors count only unresolved artifact failures. Per-file parse errors are counted separately.

| Ecosystem | Manifest artifacts | Completed | With binary records | Fetch errors | Unaccounted | Completed without marker | Orphan records | Orphan markers | Stale errors |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pypi | 1200 | 1,200/1,200 (100.00%) | 1,192/1,200 (99.33%) | 0/1,200 (0.00%) | 0/1,200 (0.00%) | 0 | 0 | 0 | 0 |
| npm | 650 | 649/650 (99.85%) | 649/650 (99.85%) | 1/650 (0.15%) | 0/650 (0.00%) | 0 | 0 | 0 | 0 |

Fetch error for `kerberos` · HTTPStatus: HTTP 504 https://github.com/mongodb-js/kerberos/releases/download/v7.1.0/kerberos-v7.1.0-napi-v9-linux-x64.tar.gz.

- pypi has 3/10,218 (0.03%) parse errors among matched, deduplicated binary records. Duplicate rows beyond one per identity/path account for 0/10,218 (0.00%) rows, with 0 conflicting paths. When a path repeats, the last record wins.
- npm has 0/2,074 (0.00%) parse errors among matched, deduplicated binary records. Duplicate rows beyond one per identity/path account for 0/2,074 (0.00%) rows, with 0 conflicting paths. When a path repeats, the last record wins.

<!-- fresh-download audit 23bd94065dc3cea44f94545b6892c61f5f02e7d002f111f348b20e29bcb643fd -->

### Fresh-download readelf spot check

Five projects per ecosystem were sampled without replacement from the first-party headline
population using Python's `random.Random(20261210)` and lexicographic name order. Within each
ecosystem the strata were two C/C++ projects without bundled headline libraries, one C/C++
project with bundled headline libraries and two projects without eligible C/C++ binaries.
The strata exercise both ownership views and the applicability rules.

I redownloaded the selected five wheels from `files.pythonhosted.org` and six tarballs from
`registry.npmjs.org`, checked manifest hashes and extracted only for inspection. I checked
`readelf --wide -h -l`, `--wide -d`, `--wide -s`, `--wide -n` and `--wide -p.comment`
against the fresh files. `GNU_RELRO` and the NOW flags determine RELRO. `GNU_STACK`
permissions determine NX. GNU x86 property notes determine CET. Canary symbols and checked
and plain dynamic imports determine the canary and FORTIFY markers. The scanner's symbol
name lists and language rules define applicability. The downloaded code was only parsed.

The 63/63 inspected x86-64 ELF files (100%) agreed with the binary records for all seven
protection measurements. Hand-computed first-party and bundled rollups agreed with
`packages.jsonl` for 10/10 projects (100%). Canary is shown as marked/eligible C/C++ binaries.
Other flag columns describe whether all inspected binaries in the view have the marker.

| Ecosystem | Project | Version | View | ELF files | Canary | FORTIFY | RELRO | NOW | NX | IBT | SHSTK |
| --- | --- | --- | --- | ---: | --- | --- | --- | --- | --- | --- | --- |
| pypi | spacy | 4.0.0.dev3 | First-party | 47 | 10/47 | unfortified | partial | no | yes | no | no |
| pypi | murmurhash | 1.0.16 | First-party | 1 | 0/1 | not applicable | partial | no | yes | no | no |
| pypi | scs | 3.3.2 | First-party | 4 | 1/4 | unfortified | partial | no | yes | no | no |
| pypi | scs | 3.3.2 | Bundled | 3 | — | — | full | yes | yes | yes | yes |
| pypi | regress | 2026.9.1 | First-party | 1 | — | — | full | yes | yes | no | no |
| pypi | logbook | 1.10.1 | First-party | 1 | — | — | full | yes | yes | no | no |
| npm | @parcel/watcher | 2.6.0 | First-party | 1 | 1/1 | unfortified | partial | no | yes | no | no |
| npm | tree-sitter-c | 0.24.1 | First-party | 1 | 1/1 | unfortified | partial | no | yes | yes | yes |
| npm | sharp | 0.35.6 | First-party | 1 | 1/1 | unfortified | partial | no | yes | no | no |
| npm | sharp | 0.35.6 | Bundled | 1 | — | — | partial | no | yes | no | no |
| npm | @nomicfoundation/edr | 0.27.2 | First-party | 1 | — | — | full | yes | yes | no | no |
| npm | @firecrawl/anydoc | 0.2.5 | First-party | 1 | — | — | full | yes | yes | no | no |
