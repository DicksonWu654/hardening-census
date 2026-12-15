# Fedora 45 native hardening census

Fedora Everything release and updates metadata feeds a popularity proxy. Each distinct package name contributes at most one vote per direct dependency provider, resolving named hard requirements against all matching `Provides` capabilities. Noarch packages contribute votes. This proxy matches capability names, including alternatives, and ignores dependency version constraints. Koji builds binary RPMs, and Bodhi publishes stable updates that DNF retrieves.

Popularity snapshot date 2026-12-11. [Source 1](https://dl.fedoraproject.org/pub/fedora/linux/releases/45/Everything/x86_64/os/repodata/repomd.xml) · [Source 2](https://dl.fedoraproject.org/pub/fedora/linux/updates/45/Everything/x86_64/repodata/repomd.xml)

The sample includes 300/300 requested packages, with 2,064 native files. 0/347 (0.0%) ranked artifact attempts before the cutoff remain unresolved. The candidate cutoff reached source rank 347. The 200 MB compressed-size cutoff applies before scanning. The sample requires a loadable ELF. 47/347 (13.5%) inspected candidates had no qualifying native content. Artifact links and integrity hashes are in the manifest.

## Native file inventory

| Population | Files |
| --- | --- |
| x86-64 Linux glibc | 1,935/2,064 (93.8%) |
| x86-64 Linux glibc (package target) | 96/2,064 (4.7%) |
| ELF REL EM_X86_64 | 19/2,064 (0.9%) |
| ELF REL EM_386 | 13/2,064 (0.6%) |
| x86-64 static or freestanding | 1/2,064 (0.0%) |

The headline covers x86-64 Linux glibc loadable ELF. The optional musl population uses the same measurements. An interpreter, needed library, SONAME or GLIBC symbol-version requirement supplies direct libc evidence. When those markers are inconclusive for shared objects, the repository target supplies the inference, shown separately in the inventory. Statically linked executables without a resolvable libc have their own inventory row. Package rows give every sampled package with a binary in the population one vote. Each binary’s package weight is counted once. Boolean protection requires the marker in every eligible binary in that package. Mixed packages use the weakest applicable FORTIFY category and weakest RELRO category. The “any checked import” row gives a package credit for a marker in any of its binaries. FORTIFY is inferred from checked and ordinary imports and on musl reflects the linked ABI. NX means a present non-executable GNU_STACK. CET counts GNU ELF property notes.

## x86-64 Linux glibc

300/300 (100.0%) sampled packages and 2,031/2,064 (98.4%) native files.

| Protection | Binaries | Packages | Popularity weight |
| --- | --- | --- | --- |
| Canary | 1,642/2,031 (80.8%) | 149/300 (49.7%) | 42,781/147,957 (28.9%) |
| BIND_NOW | 1,887/2,031 (92.9%) | 194/300 (64.7%) | 114,612/147,957 (77.5%) |
| NX | 2,031/2,031 (100.0%) | 300/300 (100.0%) | 147,957/147,957 (100.0%) |
| CET IBT | 1,873/2,031 (92.2%) | 181/300 (60.3%) | 91,776/147,957 (62.0%) |
| CET SHSTK | 1,882/2,031 (92.7%) | 187/300 (62.3%) | 110,623/147,957 (74.8%) |
| FORTIFY unfortified | 480/2,031 (23.6%) | 122/300 (40.7%) | 92,085/147,957 (62.2%) |
| FORTIFY partial | 842/2,031 (41.5%) | 107/300 (35.7%) | 33,386/147,957 (22.6%) |
| FORTIFY fortified | 223/2,031 (11.0%) | 1/300 (0.3%) | 283/147,957 (0.2%) |
| FORTIFY not applicable | 486/2,031 (23.9%) | 70/300 (23.3%) | 22,203/147,957 (15.0%) |
| FORTIFY any checked import | 1,065/2,031 (52.4%) | 164/300 (54.7%) | 72,574/147,957 (49.1%) |
| RELRO none | 0/2,031 (0.0%) | 0/300 (0.0%) | 0/147,957 (0.0%) |
| RELRO partial | 144/2,031 (7.1%) | 106/300 (35.3%) | 33,345/147,957 (22.5%) |
| RELRO full | 1,887/2,031 (92.9%) | 194/300 (64.7%) | 114,612/147,957 (77.5%) |

| Language (scanner evidence) | Binaries |
| --- | --- |
| unknown | 1,279/2,031 (63.0%) |
| c_cpp | 741/2,031 (36.5%) |
| fortran | 7/2,031 (0.3%) |
| rust | 3/2,031 (0.1%) |
| mixed | 1/2,031 (0.0%) |

| Compiler families from `.comment` | Binaries |
| --- | --- |
| Absent | 1,937/2,031 (95.4%) |
| Red Hat gcc-toolset signature | 94/2,031 (4.6%) |

<details>
<summary>Exact .comment strings</summary>

| String | Binaries |
| --- | --- |
| GCC: (GNU) 16.1.1 20260703 (Red Hat 16.1.1-4) | 50/2,031 (2.5%) |
| GHC 9.10.3 | 50/2,031 (2.5%) |
| GCC: (GNU) 15.3.1 20260722 (Red Hat 15.3.1-1) | 42/2,031 (2.1%) |
| GCC: (GNU) 16.2.1 20260819 (Red Hat 16.2.1-2) | 2/2,031 (0.1%) |

</details>

## x86-64 Linux musl

0/300 (0.0%) sampled packages and 0/2,064 (0.0%) native files.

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
| cargo | usr/bin/cargo | False | unfortified | full | True | True | False | True | — |
| ghc-pretty | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHSpretty-1.1.3.6-inplace-ghc9.10.3.so | False | not_applicable | partial | False | True | False | False | — |
| ghc-text | usr/lib64/ghc-9.10.3/lib/x86_64-linux-ghc-9.10.3-inplace/libHStext-2.1.3-inplace-ghc9.10.3.so | False | unfortified | partial | False | True | False | False | — |
| ghc-hashable | usr/lib64/ghc-9.10.3/lib/libHShashable-1.5.1.0-IOVq8g4B58423QXYpDMyNv-ghc9.10.3.so | True | fortified | partial | False | True | False | False | — |
| perl-Storable | usr/lib64/perl5/vendor_perl/auto/Storable/Storable.so | True | partial | full | True | True | True | True | — |
| ghc-th-abstraction | usr/lib64/ghc-9.10.3/lib/libHSth-abstraction-0.7.2.0-HPv2KLw6EHiLyT9CKbQOH5-ghc9.10.3.so | False | not_applicable | partial | False | True | False | False | — |
| kf6-kio-widgets-libs | usr/lib64/libKF6KIOWidgets.so.6.32.0 | True | partial | full | True | True | True | True | — |
| ghc-text-iso8601 | usr/lib64/ghc-9.10.3/lib/libHStext-iso8601-0.1.1-JfOCngRDyKXGY0TIZtQTFi-ghc9.10.3.so | False | not_applicable | partial | False | True | False | False | — |
| tcl | usr/bin/tclsh9.0 | False | not_applicable | full | True | True | True | True | — |
| libavcodec-free | usr/lib64/libavcodec.so.63.1.103 | True | partial | full | True | True | False | True | — |

