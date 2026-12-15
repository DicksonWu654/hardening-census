# Alpine v3.25 native hardening census

Alpine `main` and `community` APKINDEX files feed a popularity proxy. Each distinct package name contributes at most one vote per direct dependency provider. The proxy matches names, command and shared-object capabilities, counts all matching providers, and ignores version constraints. Alpine’s build infrastructure runs abuild and publishes binary APKs to the stable mirrors for apk clients.

Popularity snapshot date 2026-12-11. [Source 1](https://dl-cdn.alpinelinux.org/alpine/v3.25/main/x86_64/APKINDEX.tar.gz) · [Source 2](https://dl-cdn.alpinelinux.org/alpine/v3.25/community/x86_64/APKINDEX.tar.gz)

The sample includes 300/300 requested packages, with 6,528 native files. 0/358 (0.0%) ranked artifact attempts before the cutoff remain unresolved. The candidate cutoff reached source rank 359. The 200 MB compressed-size cutoff applies before scanning. The sample requires a loadable ELF. 58/358 (16.2%) inspected candidates had no qualifying native content. Artifact links and integrity hashes are in the manifest.

## Native file inventory

| Population | Files |
| --- | --- |
| x86-64 Linux musl | 6,141/6,528 (94.1%) |
| x86-64 Linux musl (package target) | 374/6,528 (5.7%) |
| ELF REL EM_X86_64 | 12/6,528 (0.2%) |
| x86-64 static or freestanding | 1/6,528 (0.0%) |

The headline covers x86-64 Linux glibc loadable ELF. The optional musl population uses the same measurements. An interpreter, needed library, SONAME or GLIBC symbol-version requirement supplies direct libc evidence. When those markers are inconclusive for shared objects, the repository target supplies the inference, shown separately in the inventory. Statically linked executables without a resolvable libc have their own inventory row. Package rows give every sampled package with a binary in the population one vote. Each binary’s package weight is counted once. Boolean protection requires the marker in every eligible binary in that package. Mixed packages use the weakest applicable FORTIFY category and weakest RELRO category. The “any checked import” row gives a package credit for a marker in any of its binaries. FORTIFY is inferred from checked and ordinary imports and on musl reflects the linked ABI. NX means a present non-executable GNU_STACK. CET counts GNU ELF property notes.

Alpine uses musl. The FORTIFY columns measure visible checked imports. Inline checks can leave ordinary imports and no checked wrapper, so these columns establish the observed import pattern. [Scanner semantics](../scanner.md)

## x86-64 Linux glibc

0/300 (0.0%) sampled packages and 0/6,528 (0.0%) native files.

| Protection | Binaries | Packages | Popularity weight |
| --- | --- | --- | --- |
| Canary | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| BIND_NOW | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| NX | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| CET IBT | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| CET SHSTK | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| FORTIFY unfortified | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| FORTIFY partial | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| FORTIFY fortified | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| FORTIFY not applicable | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| FORTIFY any checked import | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| RELRO none | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| RELRO partial | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |
| RELRO full | 0/0 (n/a) | 0/0 (n/a) | 0/0 (n/a) |

## x86-64 Linux musl

300/300 (100.0%) sampled packages and 6,515/6,528 (99.8%) native files.

| Protection | Binaries | Packages | Popularity weight |
| --- | --- | --- | --- |
| Canary | 5,998/6,515 (92.1%) | 248/300 (82.7%) | 35,103/51,567 (68.1%) |
| BIND_NOW | 6,515/6,515 (100.0%) | 300/300 (100.0%) | 51,567/51,567 (100.0%) |
| NX | 6,515/6,515 (100.0%) | 300/300 (100.0%) | 51,567/51,567 (100.0%) |
| CET IBT | 0/6,515 (0.0%) | 0/300 (0.0%) | 0/51,567 (0.0%) |
| CET SHSTK | 0/6,515 (0.0%) | 0/300 (0.0%) | 0/51,567 (0.0%) |
| FORTIFY unfortified | 1,272/6,515 (19.5%) | 282/300 (94.0%) | 40,893/51,567 (79.3%) |
| FORTIFY partial | 0/6,515 (0.0%) | 0/300 (0.0%) | 0/51,567 (0.0%) |
| FORTIFY fortified | 0/6,515 (0.0%) | 0/300 (0.0%) | 0/51,567 (0.0%) |
| FORTIFY not applicable | 5,243/6,515 (80.5%) | 18/300 (6.0%) | 10,674/51,567 (20.7%) |
| FORTIFY any checked import | 0/6,515 (0.0%) | 0/300 (0.0%) | 0/51,567 (0.0%) |
| RELRO none | 0/6,515 (0.0%) | 0/300 (0.0%) | 0/51,567 (0.0%) |
| RELRO partial | 0/6,515 (0.0%) | 0/300 (0.0%) | 0/51,567 (0.0%) |
| RELRO full | 6,515/6,515 (100.0%) | 300/300 (100.0%) | 51,567/51,567 (100.0%) |

| Language (scanner evidence) | Binaries |
| --- | --- |
| c_cpp | 5,861/6,515 (90.0%) |
| unknown | 652/6,515 (10.0%) |
| rust | 2/6,515 (0.0%) |

| Compiler families from `.comment` | Binaries |
| --- | --- |
| Alpine GCC | 5,463/6,515 (83.9%) |
| Absent | 1,050/6,515 (16.1%) |
| Alpine GCC + rustc | 2/6,515 (0.0%) |

<details>
<summary>Exact .comment strings</summary>

| String | Binaries |
| --- | --- |
| GCC: (Alpine 15.2.0) 15.2.0 | 5,465/6,515 (83.9%) |
| rustc version 1.99.0 (b940084d7 2026-09-28) (Alpine Linux Rust 1.99.0-r2) | 1/6,515 (0.0%) |
| rustc version 1.100.0 (0ef1bc386 2026-11-09) (Alpine Linux Rust 1.100.0-r0) | 1/6,515 (0.0%) |

</details>

## Fresh readelf checks

10/10 (100.0%) completed checks agree on every marker. 10/10 requested checks are recorded. The selected packages are spread evenly through the ranked sample after limiting fresh downloads to packages at most 40 MB. The smallest loadable binary in each package is checked.

| Package | File | Canary | FORTIFY | RELRO | NOW | NX | IBT | SHSTK | Discrepancies |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| musl | lib/ld-musl-x86_64.so.1 | True | not_applicable | full | True | True | False | False | — |
| libfdt | usr/lib/libfdt.so.1.7.2 | True | unfortified | full | True | True | False | False | — |
| libadwaita | usr/lib/libadwaita-1.so.0 | True | unfortified | full | True | True | False | False | — |
| libwebp | usr/lib/libwebp.so.7.2.0 | True | unfortified | full | True | True | False | False | — |
| libxfixes | usr/lib/libXfixes.so.3.1.0 | True | unfortified | full | True | True | False | False | — |
| logrotate | usr/sbin/logrotate | True | unfortified | full | True | True | False | False | — |
| mkfontscale | usr/bin/mkfontscale | True | unfortified | full | True | True | False | False | — |
| cups-libs | usr/lib/libcupsimage.so.2 | False | unfortified | full | True | True | False | False | — |
| abseil-cpp-synchronization | usr/lib/libabsl_synchronization.so.2608.0.0 | True | unfortified | full | True | True | False | False | — |
| jack | usr/lib/jack/profiler.so | True | unfortified | full | True | True | False | False | — |

