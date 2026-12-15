# Debian 12 native hardening census

Debian Popcon `by_inst` ranks participating installations across Debian releases. The ranking is intersected with Bookworm release, updates and security indexes. Debian’s build farm publishes binary `.deb` files that APT retrieves.

Popularity snapshot date 2026-12-11. [Source 1](https://popcon.debian.org/by_inst.gz)

The sample includes 300/300 requested packages, with 1,438 native files. 0/316 (0.0%) ranked artifact attempts before the cutoff remain unresolved. The candidate cutoff reached source rank 410. The 200 MB compressed-size cutoff applies before scanning. The sample requires a loadable ELF. 16/316 (5.1%) inspected candidates had no qualifying native content. Artifact links and integrity hashes are in the manifest.

## Native file inventory

| Population | Files |
| --- | --- |
| x86-64 Linux glibc | 1,390/1,438 (96.7%) |
| x86-64 Linux glibc (package target) | 43/1,438 (3.0%) |
| x86-64 static or freestanding | 5/1,438 (0.3%) |

The headline covers x86-64 Linux glibc loadable ELF. The optional musl population uses the same measurements. An interpreter, needed library, SONAME or GLIBC symbol-version requirement supplies direct libc evidence. When those markers are inconclusive for shared objects, the repository target supplies the inference, shown separately in the inventory. Statically linked executables without a resolvable libc have their own inventory row. Package rows give every sampled package with a binary in the population one vote. Each binary’s package weight is counted once. Boolean protection requires the marker in every eligible binary in that package. Mixed packages use the weakest applicable FORTIFY category and weakest RELRO category. The “any checked import” row gives a package credit for a marker in any of its binaries. FORTIFY is inferred from checked and ordinary imports and on musl reflects the linked ABI. NX means a present non-executable GNU_STACK. CET counts GNU ELF property notes.

## x86-64 Linux glibc

299/300 (99.7%) sampled packages and 1,433/1,438 (99.7%) native files.

| Protection | Binaries | Packages | Popularity weight |
| --- | --- | --- | --- |
| Canary | 1,261/1,433 (88.0%) | 262/299 (87.6%) | 67,406,454/77,075,888 (87.5%) |
| BIND_NOW | 814/1,433 (56.8%) | 194/299 (64.9%) | 51,107,964/77,075,888 (66.3%) |
| NX | 1,433/1,433 (100.0%) | 299/299 (100.0%) | 77,075,888/77,075,888 (100.0%) |
| CET IBT | 0/1,433 (0.0%) | 0/299 (0.0%) | 0/77,075,888 (0.0%) |
| CET SHSTK | 0/1,433 (0.0%) | 0/299 (0.0%) | 0/77,075,888 (0.0%) |
| FORTIFY unfortified | 124/1,433 (8.7%) | 59/299 (19.7%) | 14,804,991/77,075,888 (19.2%) |
| FORTIFY partial | 759/1,433 (53.0%) | 215/299 (71.9%) | 56,862,005/77,075,888 (73.8%) |
| FORTIFY fortified | 184/1,433 (12.8%) | 3/299 (1.0%) | 688,259/77,075,888 (0.9%) |
| FORTIFY not applicable | 366/1,433 (25.5%) | 22/299 (7.4%) | 4,720,633/77,075,888 (6.1%) |
| FORTIFY any checked import | 943/1,433 (65.8%) | 237/299 (79.3%) | 62,506,312/77,075,888 (81.1%) |
| RELRO none | 35/1,433 (2.4%) | 1/299 (0.3%) | 298,505/77,075,888 (0.4%) |
| RELRO partial | 584/1,433 (40.8%) | 104/299 (34.8%) | 25,669,419/77,075,888 (33.3%) |
| RELRO full | 814/1,433 (56.8%) | 194/299 (64.9%) | 51,107,964/77,075,888 (66.3%) |

| Language (scanner evidence) | Binaries |
| --- | --- |
| unknown | 1,374/1,433 (95.9%) |
| c_cpp | 59/1,433 (4.1%) |

| Compiler families from `.comment` | Binaries |
| --- | --- |
| Absent | 1,433/1,433 (100.0%) |

<details>
<summary>Exact .comment strings</summary>

| String | Binaries |
| --- | --- |

</details>

## x86-64 Linux musl

0/300 (0.0%) sampled packages and 0/1,438 (0.0%) native files.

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
| dpkg | sbin/start-stop-daemon | True | partial | full | True | True | False | False | — |
| cpio | bin/mt-gnu | True | partial | partial | False | True | False | False | — |
| openssl | usr/bin/openssl | True | partial | full | True | True | False | False | — |
| libcap2-bin | sbin/getcap | True | fortified | full | True | True | False | False | — |
| libsasl2-modules | usr/lib/x86_64-linux-gnu/sasl2/libanonymous.so.2.0.25 | True | partial | full | True | True | False | False | — |
| bsdextrautils | usr/bin/colcrt | True | partial | full | True | True | False | False | — |
| libfontconfig1 | usr/lib/x86_64-linux-gnu/libfontconfig.so.1.12.0 | True | partial | partial | False | True | False | False | — |
| libcairo2 | usr/lib/x86_64-linux-gnu/libcairo.so.2.11600.0 | True | partial | full | True | True | False | False | — |
| libpciaccess0 | usr/lib/x86_64-linux-gnu/libpciaccess.so.0.11.1 | True | partial | partial | False | True | False | False | — |
| libpolkit-agent-1-0 | usr/lib/x86_64-linux-gnu/libpolkit-agent-1.so.0.0.0 | True | partial | full | True | True | False | False | — |

