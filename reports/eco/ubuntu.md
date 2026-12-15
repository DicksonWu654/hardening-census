# Ubuntu 24.04 native hardening census

Ubuntu Popcon `by_inst` is from the Internet Archive capture on 2022-06-27. The live endpoint and later captures returned `Thanks!`. The historical ranking predates Ubuntu 24.04 and reflects participating older Ubuntu installations. It is intersected with the current Noble release, updates and security indexes. Ubuntu’s Launchpad build farm publishes the binary `.deb` files that APT retrieves.

Popularity snapshot date 2022-06-27. [Source 1](https://web.archive.org/web/20220627175121id_/http://popcon.ubuntu.com/by_inst)

The sample includes 300/300 requested packages, with 1,622 native files. 0/324 (0.0%) ranked artifact attempts before the cutoff remain unresolved. The candidate cutoff reached source rank 604. The 200 MB compressed-size cutoff applies before scanning. The sample requires a loadable ELF. 24/324 (7.4%) inspected candidates had no qualifying native content. Artifact links and integrity hashes are in the manifest.

## Native file inventory

| Population | Files |
| --- | --- |
| x86-64 Linux glibc | 1,569/1,622 (96.7%) |
| x86-64 Linux glibc (package target) | 42/1,622 (2.6%) |
| ELF REL EM_X86_64 | 9/1,622 (0.6%) |
| x86-64 static or freestanding | 2/1,622 (0.1%) |

The headline covers x86-64 Linux glibc loadable ELF. The optional musl population uses the same measurements. An interpreter, needed library, SONAME or GLIBC symbol-version requirement supplies direct libc evidence. When those markers are inconclusive for shared objects, the repository target supplies the inference, shown separately in the inventory. Statically linked executables without a resolvable libc have their own inventory row. Package rows give every sampled package with a binary in the population one vote. Each binary’s package weight is counted once. Boolean protection requires the marker in every eligible binary in that package. Mixed packages use the weakest applicable FORTIFY category and weakest RELRO category. The “any checked import” row gives a package credit for a marker in any of its binaries. FORTIFY is inferred from checked and ordinary imports and on musl reflects the linked ABI. NX means a present non-executable GNU_STACK. CET counts GNU ELF property notes.

## x86-64 Linux glibc

299/300 (99.7%) sampled packages and 1,611/1,622 (99.3%) native files.

| Protection | Binaries | Packages | Popularity weight |
| --- | --- | --- | --- |
| Canary | 1,434/1,611 (89.0%) | 260/299 (87.0%) | 692,668,349/795,683,418 (87.1%) |
| BIND_NOW | 1,464/1,611 (90.9%) | 219/299 (73.2%) | 583,804,837/795,683,418 (73.4%) |
| NX | 1,611/1,611 (100.0%) | 299/299 (100.0%) | 795,683,418/795,683,418 (100.0%) |
| CET IBT | 1,571/1,611 (97.5%) | 293/299 (98.0%) | 779,598,111/795,683,418 (98.0%) |
| CET SHSTK | 1,571/1,611 (97.5%) | 293/299 (98.0%) | 779,598,111/795,683,418 (98.0%) |
| FORTIFY unfortified | 87/1,611 (5.4%) | 44/299 (14.7%) | 114,247,580/795,683,418 (14.4%) |
| FORTIFY partial | 812/1,611 (50.4%) | 221/299 (73.9%) | 592,473,691/795,683,418 (74.5%) |
| FORTIFY fortified | 279/1,611 (17.3%) | 11/299 (3.7%) | 29,226,876/795,683,418 (3.7%) |
| FORTIFY not applicable | 433/1,611 (26.9%) | 23/299 (7.7%) | 59,735,271/795,683,418 (7.5%) |
| FORTIFY any checked import | 1,091/1,611 (67.7%) | 255/299 (85.3%) | 682,015,921/795,683,418 (85.7%) |
| RELRO none | 33/1,611 (2.0%) | 1/299 (0.3%) | 2,791,300/795,683,418 (0.4%) |
| RELRO partial | 114/1,611 (7.1%) | 79/299 (26.4%) | 209,087,281/795,683,418 (26.3%) |
| RELRO full | 1,464/1,611 (90.9%) | 219/299 (73.2%) | 583,804,837/795,683,418 (73.4%) |

| Language (scanner evidence) | Binaries |
| --- | --- |
| unknown | 1,530/1,611 (95.0%) |
| c_cpp | 81/1,611 (5.0%) |

| Compiler families from `.comment` | Binaries |
| --- | --- |
| Absent | 1,611/1,611 (100.0%) |

<details>
<summary>Exact .comment strings</summary>

| String | Binaries |
| --- | --- |

</details>

## x86-64 Linux musl

0/300 (0.0%) sampled packages and 0/1,622 (0.0%) native files.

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

## Fresh readelf checks

10/10 (100.0%) completed checks agree on every marker. 10/10 requested checks are recorded. The selected packages are spread evenly through the ranked sample after limiting fresh downloads to packages at most 40 MB. The smallest loadable binary in each package is checked.

| Package | File | Canary | FORTIFY | RELRO | NOW | NX | IBT | SHSTK | Discrepancies |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| debianutils | usr/bin/tempfile | False | partial | full | True | True | True | True | — |
| dash | usr/bin/dash | True | partial | full | True | True | True | True | — |
| dosfstools | usr/sbin/fatlabel | True | partial | full | True | True | True | True | — |
| libfontconfig1 | usr/lib/x86_64-linux-gnu/libfontconfig.so.1.12.1 | True | partial | full | True | True | True | True | — |
| libxxf86vm1 | usr/lib/x86_64-linux-gnu/libXxf86vm.so.1.0.0 | True | not_applicable | partial | False | True | True | True | — |
| libfs6 | usr/lib/x86_64-linux-gnu/libFS.so.6.0.0 | True | partial | partial | False | True | True | True | — |
| libxss1 | usr/lib/x86_64-linux-gnu/libXss.so.1.0.0 | True | not_applicable | partial | False | True | True | True | — |
| libglade2-0 | usr/lib/x86_64-linux-gnu/libglade-2.0.so.0.0.7 | True | partial | partial | False | True | True | True | — |
| nautilus-sendto | usr/bin/nautilus-sendto | True | not_applicable | full | True | True | True | True | — |
| xscreensaver-data | usr/libexec/xscreensaver/cwaves | True | partial | full | True | True | True | True | — |

