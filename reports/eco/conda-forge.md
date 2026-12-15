# conda-forge native hardening census

Anaconda Repocore’s channel-level `download_count` orders package names by cumulative counts across platforms. For each intersecting name, the main linux-64 channel index supplies the most recently timestamped artifact with a SHA-256. The first ranked artifacts containing ELF files enter the sample, including relocatables. Standalone static libraries stored as ar archives are outside the scanner’s formats. Feedstock recipes run in conda-forge CI, which builds or repackages the archives served to conda clients.

Popularity snapshot date 2026-12-11. [Source 1](https://api.anaconda.org/repocore/channels/conda-forge/artifacts)

The sample includes 1,000/1,000 requested packages, with 9,627 native files. 0/1,736 (0.0%) ranked artifact attempts before the cutoff remain unresolved. The candidate cutoff reached source rank 2,152. The native-file sample includes incidental non-ELF files recognized by the scanner. The collector bounds expanded native payloads at 3 GB per archive. 736/1,736 (42.4%) inspected candidates had no qualifying native content. Artifact links and integrity hashes are in the manifest.

## Native file inventory

| Population | Files |
| --- | --- |
| x86-64 Linux glibc | 8,969/9,627 (93.2%) |
| x86-64 Linux glibc (package target) | 410/9,627 (4.3%) |
| ELF REL EM_X86_64 | 76/9,627 (0.8%) |
| pe | 59/9,627 (0.6%) |
| mach_o | 27/9,627 (0.3%) |
| ELF EM_AARCH64 | 27/9,627 (0.3%) |
| x86-64 static or freestanding | 16/9,627 (0.2%) |
| ELF REL EM_AARCH64 | 13/9,627 (0.1%) |
| ELF EM_386 | 8/9,627 (0.1%) |
| ELF REL EM_MIPS | 4/9,627 (0.0%) |
| ELF REL EM_386 | 3/9,627 (0.0%) |
| ELF REL EM_ARM | 2/9,627 (0.0%) |
| ELF REL EM_PPC | 2/9,627 (0.0%) |
| ELF REL EM_PPC64 | 2/9,627 (0.0%) |
| ELF REL EM_S390 | 2/9,627 (0.0%) |
| ELF REL EM_RISCV | 2/9,627 (0.0%) |
| ELF EM_RISCV | 1/9,627 (0.0%) |
| ELF REL EM_SPARCV9 | 1/9,627 (0.0%) |
| ELF EM_PPC | 1/9,627 (0.0%) |
| ELF EM_PPC64 | 1/9,627 (0.0%) |
| ELF REL EM_LOONGARCH | 1/9,627 (0.0%) |

| Non-ELF format | Machine | Files |
| --- | --- | --- |
| pe | AMD64 | 31/86 (36.0%) |
| mach_o | X86_64 | 18/86 (20.9%) |
| pe | ARM64 | 17/86 (19.8%) |
| pe | I386 | 11/86 (12.8%) |
| mach_o | ARM64 | 7/86 (8.1%) |
| mach_o | universal | 2/86 (2.3%) |

The headline covers x86-64 Linux glibc loadable ELF. The optional musl population uses the same measurements. An interpreter, needed library, SONAME or GLIBC symbol-version requirement supplies direct libc evidence. When those markers are inconclusive for shared objects, the repository target supplies the inference, shown separately in the inventory. Statically linked executables without a resolvable libc have their own inventory row. Package rows give every sampled package with a binary in the population one vote. Each binary’s package weight is counted once. Boolean protection requires the marker in every eligible binary in that package. Mixed packages use the weakest applicable FORTIFY category and weakest RELRO category. The “any checked import” row gives a package credit for a marker in any of its binaries. FORTIFY is inferred from checked and ordinary imports and on musl reflects the linked ABI. NX means a present non-executable GNU_STACK. CET counts GNU ELF property notes.

## x86-64 Linux glibc

995/1,000 (99.5%) sampled packages and 9,379/9,627 (97.4%) native files.

| Protection | Binaries | Packages | Popularity weight |
| --- | --- | --- | --- |
| Canary | 7,823/9,379 (83.4%) | 762/995 (76.6%) | 15,277,878,546/21,411,793,690 (71.4%) |
| BIND_NOW | 8,529/9,379 (90.9%) | 920/995 (92.5%) | 19,789,319,517/21,411,793,690 (92.4%) |
| NX | 9,379/9,379 (100.0%) | 995/995 (100.0%) | 21,411,793,690/21,411,793,690 (100.0%) |
| CET IBT | 33/9,379 (0.4%) | 1/995 (0.1%) | 30,091,425/21,411,793,690 (0.1%) |
| CET SHSTK | 33/9,379 (0.4%) | 1/995 (0.1%) | 30,091,425/21,411,793,690 (0.1%) |
| FORTIFY unfortified | 5,732/9,379 (61.1%) | 655/995 (65.8%) | 13,062,033,721/21,411,793,690 (61.0%) |
| FORTIFY partial | 1,921/9,379 (20.5%) | 286/995 (28.7%) | 7,393,757,994/21,411,793,690 (34.5%) |
| FORTIFY fortified | 194/9,379 (2.1%) | 9/995 (0.9%) | 136,051,438/21,411,793,690 (0.6%) |
| FORTIFY not applicable | 1,532/9,379 (16.3%) | 45/995 (4.5%) | 819,950,537/21,411,793,690 (3.8%) |
| FORTIFY any checked import | 2,115/9,379 (22.6%) | 435/995 (43.7%) | 10,826,682,854/21,411,793,690 (50.6%) |
| RELRO none | 29/9,379 (0.3%) | 3/995 (0.3%) | 22,856,046/21,411,793,690 (0.1%) |
| RELRO partial | 822/9,379 (8.8%) | 72/995 (7.2%) | 1,599,618,127/21,411,793,690 (7.5%) |
| RELRO full | 8,528/9,379 (90.9%) | 920/995 (92.5%) | 19,789,319,517/21,411,793,690 (92.4%) |

| Language (scanner evidence) | Binaries |
| --- | --- |
| c_cpp | 9,053/9,379 (96.5%) |
| fortran | 126/9,379 (1.3%) |
| unknown | 87/9,379 (0.9%) |
| rust | 77/9,379 (0.8%) |
| mixed | 28/9,379 (0.3%) |
| go | 8/9,379 (0.1%) |

| Compiler families from `.comment` | Binaries |
| --- | --- |
| Other GCC | 5,920/9,379 (63.1%) |
| Other GCC + Other Red Hat GCC | 2,714/9,379 (28.9%) |
| crosstool-NG GCC | 164/9,379 (1.7%) |
| Absent | 158/9,379 (1.7%) |
| Clang + Other GCC | 110/9,379 (1.2%) |
| Other GCC + Other Red Hat GCC + rustc | 65/9,379 (0.7%) |
| Clang + Ubuntu GCC | 63/9,379 (0.7%) |
| Other Red Hat GCC + crosstool-NG GCC | 47/9,379 (0.5%) |
| Clang + Other GCC + Other Red Hat GCC | 43/9,379 (0.5%) |
| Intel + Other GCC | 30/9,379 (0.3%) |
| Ubuntu GCC | 19/9,379 (0.2%) |
| Clang + Other GCC + Other Red Hat GCC + rustc | 10/9,379 (0.1%) |
| Other Red Hat GCC | 8/9,379 (0.1%) |
| Intel | 6/9,379 (0.1%) |
| Debian GCC | 5/9,379 (0.1%) |
| Ubuntu GCC + rustc | 3/9,379 (0.0%) |
| Other GCC + Ubuntu GCC + crosstool-NG GCC | 3/9,379 (0.0%) |
| Ubuntu GCC + crosstool-NG GCC | 3/9,379 (0.0%) |
| Clang + Debian GCC | 2/9,379 (0.0%) |
| Other GCC + Other Red Hat GCC + crosstool-NG GCC | 1/9,379 (0.0%) |
| Debian GCC + rustc | 1/9,379 (0.0%) |
| Other GCC + Other Red Hat GCC + Red Hat devtoolset signature | 1/9,379 (0.0%) |
| Other Red Hat GCC + Red Hat devtoolset signature | 1/9,379 (0.0%) |
| crosstool-NG GCC + rustc | 1/9,379 (0.0%) |
| Other GCC + crosstool-NG GCC | 1/9,379 (0.0%) |

<details>
<summary>Exact .comment strings</summary>

| String | Binaries |
| --- | --- |
| GCC: (conda-forge gcc 15.3.0-7) 15.3.0 | 6,556/9,379 (69.9%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-39) | 2,555/9,379 (27.2%) |
| GCC: (conda-forge gcc 15.3.0-4) 15.3.0 | 377/9,379 (4.0%) |
| GCC: (conda-forge gcc 13.4.0-20) 13.4.0 | 282/9,379 (3.0%) |
| GCC: (conda-forge gcc 15.3.0-5) 15.3.0 | 266/9,379 (2.8%) |
| GCC: (conda-forge gcc 14.4.0-1) 14.4.0 | 210/9,379 (2.2%) |
| GCC: (conda-forge gcc 16.2.0-7) 16.2.0 | 194/9,379 (2.1%) |
| GCC: (conda-forge gcc 14.4.0-7) 14.4.0 | 175/9,379 (1.9%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-20) | 172/9,379 (1.8%) |
| GCC: (crosstool-NG 1.27.0.94_fbd7de5) 15.2.0 | 159/9,379 (1.7%) |
| GCC: (GNU) 4.4.7 20120313 (Red Hat 4.4.7-23) | 150/9,379 (1.6%) |
| GCC: (conda-forge gcc 15.2.0-20) 15.2.0 | 126/9,379 (1.3%) |
| clang version 22.1.8 (https://github.com/conda-forge/clangdev-feedstock 66fb15be8ee4a98395b9e8ea37dbe37fb6109601) | 124/9,379 (1.3%) |
| GCC: (conda-forge gcc 14.3.0-18) 14.3.0 | 100/9,379 (1.1%) |
| GCC: (conda-forge gcc 13.3.0-1) 13.3.0 | 86/9,379 (0.9%) |
| GCC: (conda-forge gcc 14.3.0-16) 14.3.0 | 76/9,379 (0.8%) |
| Ubuntu clang version 17.0.6 (++20231208085808+6009708b4367-1~exp1~20231208085905.78) | 62/9,379 (0.7%) |
| GCC: (Ubuntu 11.4.0-2ubuntu1~18.04) 11.4.0 | 62/9,379 (0.7%) |
| Linker: Ubuntu LLD 17.0.6 | 62/9,379 (0.7%) |
| GCC: (GNU) 9.4.0 | 61/9,379 (0.7%) |
| GCC: (conda-forge gcc 16.2.0-6) 16.2.0 | 50/9,379 (0.5%) |
| GCC: (crosstool-NG 1.24.0.133_b0863d8_dirty) 9.3.0 | 48/9,379 (0.5%) |
| GCC: (conda-forge gcc 14.3.0-5) 14.3.0 | 47/9,379 (0.5%) |
| GCC: (conda-forge gcc 14.3.0-19) 14.3.0 | 46/9,379 (0.5%) |
| GCC: (conda-forge gcc 13.3.0-2) 13.3.0 | 45/9,379 (0.5%) |
| rustc version 1.100.0 (0ef1bc386 2026-11-09) | 44/9,379 (0.5%) |
| GCC: (conda-forge gcc 14.4.0-5) 14.4.0 | 35/9,379 (0.4%) |
| GCC: (GNU) 9.5.0 | 34/9,379 (0.4%) |
| Linker: LLD 23.1.0 | 34/9,379 (0.4%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-44) | 34/9,379 (0.4%) |
| Linker: LLD 23.1.5 (/checkout/src/llvm-project/llvm 0a5579eb649d3634a9c30ac873300cc2944fa070) | 31/9,379 (0.3%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2026.2.0 (2026.2.0.20260910) | 28/9,379 (0.3%) |
| clang version 23.1.0git | 28/9,379 (0.3%) |
| GCC: (conda-forge gcc 14.3.0-7) 14.3.0 | 23/9,379 (0.2%) |
| GCC: (GNU) 7.5.0 | 22/9,379 (0.2%) |
| GCC: (conda-forge gcc 10.4.0-19) 10.4.0 | 21/9,379 (0.2%) |
| GCC: (conda-forge gcc 15.3.0-1) 15.3.0 | 19/9,379 (0.2%) |
| GCC: (conda-forge gcc 11.4.0-13) 11.4.0 | 18/9,379 (0.2%) |
| rustc version 1.100.1 (20ddd0171 2026-11-25) | 17/9,379 (0.2%) |
| GCC: (conda-forge gcc 12.3.0-13) 12.3.0 | 17/9,379 (0.2%) |
| GCC: (conda-forge gcc 15.3.0-2) 15.3.0 | 14/9,379 (0.1%) |
| GCC: (GNU) 4.1.1 (altstack) | 12/9,379 (0.1%) |
| GCC: (GNU) 4.7.3 | 11/9,379 (0.1%) |
| GCC: (GNU) 7.3.0 | 11/9,379 (0.1%) |
| GCC: (conda-forge gcc 14.3.0-14) 14.3.0 | 11/9,379 (0.1%) |
| GCC: (conda-forge gcc 12.3.0-3) 12.3.0 | 9/9,379 (0.1%) |
| Intel(R) oneAPI DPC++/C++ Compiler 2026.2.0 (2026.2.0.20260915) | 8/9,379 (0.1%) |
| clang version 21.1.8 (https://github.com/conda-forge/clangdev-feedstock 0586bae95bd818412431982353f925478061d031) | 8/9,379 (0.1%) |
| GCC: (crosstool-NG 1.23.0.449-a04d0) 7.3.0 | 8/9,379 (0.1%) |
| GCC: (GNU) 9.3.0 | 7/9,379 (0.1%) |
| GCC: (conda-forge gcc 12.3.0-0) 12.3.0 | 6/9,379 (0.1%) |
| rustc version 1.98.1 (48a229cea 2026-09-01) | 6/9,379 (0.1%) |
| Linker: LLD 22.1.8 (/checkout/src/llvm-project/llvm 52ed14fcd56afc30f9cccd8ca8ce237c2eef7e04) | 6/9,379 (0.1%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-28) | 6/9,379 (0.1%) |
| GCC: (Ubuntu 5.5.0-12ubuntu1~16.04) 5.5.0 20171010 | 6/9,379 (0.1%) |
| GCC: (GNU) 4.9.4 | 6/9,379 (0.1%) |
| rustc version 1.97.1 (8bab26f4f 2026-07-14) | 5/9,379 (0.1%) |
| GCC: (conda-forge gcc 12.3.0-2) 12.3.0 | 5/9,379 (0.1%) |
| Linker: LLD 22.1.6 (/checkout/src/llvm-project/llvm dcc3606807c989700e0ac1cac18c31741bcd40d9) | 4/9,379 (0.0%) |
| GCC: (Ubuntu 4.8.2-19ubuntu1) 4.8.2 | 4/9,379 (0.0%) |
| rustc version 1.99.1 (58cf8f9c3 2026-10-13) | 3/9,379 (0.0%) |
| GCC: (GNU) 11.2.1 20220127 (Red Hat 11.2.1-9) | 3/9,379 (0.0%) |
| GCC: (Ubuntu 12.3.0-1ubuntu1~22.04) 12.3.0 | 3/9,379 (0.0%) |
| GCC: (Ubuntu 4.8.4-2ubuntu1~14.04.4) 4.8.4 | 3/9,379 (0.0%) |
| GCC: (crosstool-NG 1.27.0.119_cc9fd55) 10.5.0 | 3/9,379 (0.0%) |
| GCC: (conda-forge 10.3.0-15) 10.3.0 | 2/9,379 (0.0%) |
| Linker: LLD 23.1.1 (/checkout/src/llvm-project/llvm 1b9c0d5ff9bbe7634aead059efe6b11a7eeba145) | 2/9,379 (0.0%) |
| GCC: (conda-forge gcc 14.3.0-4) 14.3.0 | 2/9,379 (0.0%) |
| GCC: (GNU) 6.3.1 20170216 (Red Hat 6.3.1-3) | 2/9,379 (0.0%) |
| GCC: (conda-forge gcc 14.3.0-15) 14.3.0 | 2/9,379 (0.0%) |
| GCC: (Ubuntu 7.5.0-3ubuntu1~18.04) 7.5.0 | 2/9,379 (0.0%) |
| GCC: (Ubuntu 11.5.0-1ubuntu1~24.04) 11.5.0 | 2/9,379 (0.0%) |
| GCC: (GNU) 10.3.0 | 2/9,379 (0.0%) |
| GCC: (Ubuntu 5.4.0-6ubuntu1~16.04.12) 5.4.0 20160609 | 2/9,379 (0.0%) |
| clang version 18.1.8 (https://github.com/conda-forge/clangdev-feedstock 12303b10a39c08f9cf71b2fb4eadbd70e3f8dd6b) | 2/9,379 (0.0%) |
| Linker: LLD 21.1.8 (https://github.com/conda-forge/llvmdev-feedstock 878f6203bfc5e3761a00d05b938841d3493949e0) | 2/9,379 (0.0%) |
| GCC: (Debian 10.2.0-15) 10.2.0 | 2/9,379 (0.0%) |
| GCC: (Debian 9.3.0-15) 9.3.0 | 2/9,379 (0.0%) |
| GCC: (Ubuntu 7.4.0-1ubuntu1~16.04~ppa1) 7.4.0 | 2/9,379 (0.0%) |
| GCC: (Ubuntu 8.4.0-1ubuntu1~18.04) 8.4.0 | 2/9,379 (0.0%) |
| Intel Corporation | 1/9,379 (0.0%) |
| GCC: (conda-forge gcc 14.3.0-20) 14.3.0 | 1/9,379 (0.0%) |
| GCC: (crosstool-NG 1.24.0.131_87df0e6_dirty) 7.5.0 | 1/9,379 (0.0%) |
| clang version 22.1.0-rc2 | 1/9,379 (0.0%) |
| Linker: LLD 24.0.0 (https://chromium.googlesource.com/a/external/github.com/llvm/llvm-project 87a9299d09d9eed3c6f2c3d652b231ae208b8a13) | 1/9,379 (0.0%) |
| rustc version 1.102.0-nightly (b8794ab3b 2026-11-27) (b8794ab3b96cbe1cd0698ecec35b7ffcedc9e995-1-llvmorg-24-init-22876-g87a9299d chromium) | 1/9,379 (0.0%) |
| GCC: (Debian 10.2.1-6) 10.2.1 20210110 | 1/9,379 (0.0%) |
| GCC: (crosstool-NG 1.24.0.133_b0863d8_dirty) 7.5.0 | 1/9,379 (0.0%) |
| GCC: (conda-forge gcc 12.3.0-5) 12.3.0 | 1/9,379 (0.0%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-30) | 1/9,379 (0.0%) |
| rustc version 1.91.1 (ed61e7d7e 2025-11-07) | 1/9,379 (0.0%) |
| Linker: LLD 21.1.2 (/checkout/src/llvm-project/llvm 8c30b9c5098bdff1d3d9a2d460ee091cd1171e60) | 1/9,379 (0.0%) |
| rustc version 1.102.0-nightly (5989b83b1 2026-12-03) | 1/9,379 (0.0%) |
| Linker: LLD 23.1.7 (/checkout/src/llvm-project/llvm bd7951a39a64ff0079af1bdbe48711edb39b059f) | 1/9,379 (0.0%) |
| GCC: (crosstool-NG 1.24.0.388_94b98a4) 4.8.5 | 1/9,379 (0.0%) |
| rustc version 1.96.0 (ac68faa20 2026-05-25) | 1/9,379 (0.0%) |
| GCC: (Ubuntu 13.3.0-6ubuntu2~24.04) 13.3.0 | 1/9,379 (0.0%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.2) 11.4.0 | 1/9,379 (0.0%) |
| Linker: LLD 21.1.8 | 1/9,379 (0.0%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0 | 1/9,379 (0.0%) |
| rustc version 1.93.1 (0bcbc19370 2026-04-16) (1.93.1-ms-20260416.7+0bcbc19370) | 1/9,379 (0.0%) |
| GCC: (Ubuntu 4.4.3-4ubuntu5.1) 4.4.3 | 1/9,379 (0.0%) |
| GCC: (conda-forge gcc 13.4.0-17) 13.4.0 | 1/9,379 (0.0%) |
| GCC: (Debian 12.2.0-14) 12.2.0 | 1/9,379 (0.0%) |
| Debian clang version 16.0.6 (15~deb12u1) | 1/9,379 (0.0%) |
| clang version 9.0.1-14  | 1/9,379 (0.0%) |
| Ubuntu clang version 3.4-1ubuntu3 (tags/RELEASE_34/final) (based on LLVM 3.4) | 1/9,379 (0.0%) |
| GCC: (Debian 12.2.0-10) 12.2.0 | 1/9,379 (0.0%) |
| GCC: (Ubuntu 4.8.4-2ubuntu1~14.04.1) 4.8.4 | 1/9,379 (0.0%) |
| GCC: (Ubuntu 4.8.4-2ubuntu1~14.04) 4.8.4 | 1/9,379 (0.0%) |
| GCC: (Ubuntu 4.4.3-4ubuntu5) 4.4.3 | 1/9,379 (0.0%) |
| GCC: (GNU) 4.2.4 (Ubuntu 4.2.4-1ubuntu1) | 1/9,379 (0.0%) |
| GCC: (GNU) 4.2.4 (Ubuntu 4.2.4-1ubuntu4) | 1/9,379 (0.0%) |
| GCC: (conda-forge gcc 11.4.0-2) 11.4.0 | 1/9,379 (0.0%) |
| GCC: (conda-forge gcc 11.3.0-19) 11.3.0 | 1/9,379 (0.0%) |
| GCC: (conda-forge gcc 15.3.0-3) 15.3.0 | 1/9,379 (0.0%) |
| GCC: (conda-forge gcc 12.3.0-7) 12.3.0 | 1/9,379 (0.0%) |
| GCC: (Ubuntu/Linaro 4.6.3-1ubuntu5) 4.6.3 | 1/9,379 (0.0%) |
| GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | 1/9,379 (0.0%) |
| GCC: (crosstool-NG 1.26.0.108_7460d94) 14.2.0 | 1/9,379 (0.0%) |
| GCC: (GNU) 14.2.0 | 1/9,379 (0.0%) |
| GCC: (Debian 8.3.0-6) 8.3.0 | 1/9,379 (0.0%) |

</details>

## Compiler activation and exceptions

The Linux x86-64 GCC activation recipe sets `-fstack-protector-strong` in `CFLAGS` and `CXXFLAGS`, `-D_FORTIFY_SOURCE=2` in `CPPFLAGS`, and `-z relro -z now` in linker flags. A checked import provides evidence of a fortified call site. The numeric FORTIFY level and stack-protector mode require build evidence. Full RELRO here requires both GNU_RELRO and BIND_NOW. [Compiler activation recipe](https://github.com/conda-forge/ctng-compiler-activation-feedstock/blob/0c50ce4d7f23c6c2b4927735256db7110f1497d0/recipe/build_scripts.sh#L7-L46)

962/995 (96.7%) packages carry a loadable ELF with at least one of those marker gaps.

- Rust evidence on a file with a marker gap in 47/47 (100.0%) tagged packages.
- Go evidence on a file with a marker gap in 8/8 (100.0%) tagged packages.

| Toolchain evidence | Package | Example file | Canary | FORTIFY | RELRO |
| --- | --- | --- | --- | --- | --- |
| go | git-lfs | bin/git-lfs | False | not_applicable | partial |
| go | gh | bin/gh | False | not_applicable | partial |
| go | databricks-cli | bin/databricks | False | not_applicable | partial |
| go | zaber-motion | lib/zaber-motion-lib.so | True | partial | full |
| go | wandb | lib/python3.11/site-packages/wandb/bin/wandb-core | False | not_applicable | none |
| go | terragrunt | bin/terragrunt | False | not_applicable | partial |
| go | terraform | bin/terraform | False | not_applicable | partial |
| go | nsight-compute | nsight-compute-2026.4.1/host/target-linux-x64/plugins/efa_metrics/nic_sampler | False | unfortified | partial |
| rust | cryptography | site-packages/cryptography/hazmat/bindings/_rust.abi3.so | True | unfortified | full |
| rust | rpds-py | lib/python3.12/site-packages/rpds/rpds.cpython-312-x86_64-linux-gnu.so | False | unfortified | full |
| rust | pydantic-core | lib/python3.15/site-packages/pydantic_core/_pydantic_core.cpython-315-x86_64-linux-gnu.so | False | unfortified | full |
| rust | librsvg | bin/rsvg-convert | False | unfortified | full |
| rust | hypothesis | site-packages/hypothesis/_native.abi3.so | False | unfortified | full |
| rust | git | bin/git | True | partial | full |
| rust | ripgrep | bin/rg | True | unfortified | full |
| rust | bcrypt | lib/python3.11/site-packages/bcrypt/_bcrypt.cpython-311-x86_64-linux-gnu.so | False | unfortified | full |
| rust | dulwich | lib/python3.15t/site-packages/dulwich/_diff_tree.cpython-315t-x86_64-linux-gnu.so | False | unfortified | full |
| rust | ruff | bin/ruff | True | unfortified | full |
| rust | uv | bin/uv | True | unfortified | full |
| rust | rattler-build | bin/rattler-build | True | unfortified | full |
| rust | py-rattler | site-packages/rattler/rattler.abi3.so | True | partial | full |
| rust | rav1e | lib/librav1e.so.0.8.1 | False | unfortified | full |
| rust | tokenizers | lib/python3.14/site-packages/tokenizers/tokenizers.abi3.so | True | unfortified | full |
| rust | watchfiles | site-packages/watchfiles/_rust_notify.abi3.so | False | unfortified | full |
| rust | snowflake-connector-python | lib/python3.11/site-packages/snowflake/connector/_core/sf_core_python.cpython-311-x86_64-linux-gnu.so | True | unfortified | full |
| rust | python-chromedriver-binary | site-packages/chromedriver_binary/chromedriver | True | partial | full |
| rust | libdovi | lib/libdovi.so.3.4.0 | False | unfortified | full |
| rust | hf-xet | site-packages/hf_xet/hf_xet.abi3.so | True | unfortified | full |
| rust | tensorboard-data-server | lib/python3.10/site-packages/tensorboard_data_server/bin/server | True | unfortified | full |
| rust | safetensors | lib/python3.12/site-packages/safetensors/_safetensors_rust.abi3.so | False | unfortified | full |

The static or freestanding x86-64 population also includes files with Go or Rust markers. The absence of dynamic symbols or dynamic binding is expected for many static builds.

| Toolchain evidence | Static x86-64 files |
| --- | --- |
| Go | 11/16 (68.8%) |
| Rust | 1/16 (6.2%) |

| Toolchain evidence | Package | Static example file |
| --- | --- | --- |
| go | go | go/bin/go |
| go | google-cloud-sdk | share/google-cloud-sdk-595.0.0-0/bin/gcloud-crc32c |
| rust | marimo | lib/python3.12/site-packages/marimo/_lsp/copilot/bin/linux/x64/rg |

Packaged recipe lines below provide leads for file-level attribution. A platform-specific source URL can identify an upstream binary. A flag assignment shows a build intervention.

| Package with a marker gap | Recipe file | Observed line |
| --- | --- | --- |
| tk | recipe/build.sh | CFLAGS="-O3 -isystem ${BUILD_PREFIX}/include" |
| libopenblas | recipe/build.sh | unset CFLAGS |
| libopenblas | recipe/build.sh | make QUIET_MAKE=${QUIET_MAKE} DYNAMIC_ARCH=${DYNAMIC_ARCH} BINARY=${BINARY} NO_LAPACK=0 CFLAGS="${CF}" \ |
| libopenblas | recipe/build.sh | QUIET_MAKE=${QUIET_MAKE} DYNAMIC_ARCH=${DYNAMIC_ARCH} BINARY=${BINARY} NO_LAPACK=0 CFLAGS="${CF}" \ |
| libglib | recipe/build.sh | unset CFLAGS |
| libglib | recipe/build.sh | unset CXXFLAGS |
| libglib | recipe/build.sh | export CPPFLAGS="-isystem $BUILD_PREFIX/include -DCONDA_PREFIX=\\\"$BUILD_PREFIX\\\"" |
| libgrpc | recipe/build-cpp.sh | unset CFLAGS |
| libgrpc | recipe/build-cpp.sh | unset CXXFLAGS |
| libgrpc | recipe/parent/build-cpp.sh | unset CFLAGS |
| libgrpc | recipe/parent/build-cpp.sh | unset CXXFLAGS |
| glib | recipe/build.sh | unset CFLAGS |
| glib | recipe/build.sh | unset CXXFLAGS |
| glib | recipe/build.sh | export CPPFLAGS="-isystem $BUILD_PREFIX/include -DCONDA_PREFIX=\\\"$BUILD_PREFIX\\\"" |
| llvm-openmp | recipe/parent/build.sh | export CPPFLAGS="-mmacosx-version-min=${MACOSX_DEPLOYMENT_TARGET} -isystem ${PREFIX}/include -D_FORTIFY_SOURCE=2" |
| glib-tools | recipe/build.sh | unset CFLAGS |
| glib-tools | recipe/build.sh | unset CXXFLAGS |
| glib-tools | recipe/build.sh | export CPPFLAGS="-isystem $BUILD_PREFIX/include -DCONDA_PREFIX=\\\"$BUILD_PREFIX\\\"" |
| gdk-pixbuf | recipe/build.sh | unset CFLAGS |
| ffmpeg | recipe/build.sh | export LDFLAGS="${new_ldflags}" |
| librsvg | recipe/build.sh | unset CFLAGS |
| librsvg | recipe/build.sh | unset CPPFLAGS |
| libpython | recipe/parent/build.sh | CFLAGS="-isysroot ${CONDA_BUILD_SYSROOT} "${CFLAGS} |
| libpython | recipe/parent/build.sh | LDFLAGS="-isysroot ${CONDA_BUILD_SYSROOT} "${LDFLAGS} |
| libpython | recipe/parent/build.sh | CPPFLAGS="-isysroot ${CONDA_BUILD_SYSROOT} "${CPPFLAGS} |
| libpython | recipe/parent/build.sh | CFLAGS="${BASH_REMATCH[1]}${BASH_REMATCH[3]}" |
| libpython | recipe/parent/build.sh | CFLAGS="-O2 -I${BUILD_PREFIX}/include" \ |
| libpython | recipe/parent/build.sh | CPPFLAGS="-O2 -I${BUILD_PREFIX}/include" \ |
| libpython | recipe/parent/patches/0017-Do-not-pass-g-to-GCC-when-not-Py_DEBUG.patch | -    CFLAGS="-g -O2" |
| libpython | recipe/parent/patches/0017-Do-not-pass-g-to-GCC-when-not-Py_DEBUG.patch | +    CFLAGS="-O2" |
| libpython | recipe/parent/patches/0017-Do-not-pass-g-to-GCC-when-not-Py_DEBUG.patch | -    CFLAGS="-g" |
| grpcio | recipe/parent/build-cpp.sh | unset CFLAGS |
| grpcio | recipe/parent/build-cpp.sh | unset CXXFLAGS |
| libboost | recipe/parent/build.sh | CXXFLAGS="${BOOTSTRAP_CXXFLAGS}" CFLAGS="${BOOTSTRAP_CFLAGS}" \ |
| libharfbuzz | recipe/parent/build.sh | unset CFLAGS |
| libharfbuzz | recipe/parent/build.sh | unset CPPFLAGS |
| libharfbuzz | recipe/parent/build.sh | unset CXXFLAGS |
| qt6-main | recipe/run_test.sh | export LDFLAGS="-L${PREFIX}/lib" |
| poppler | recipe/install.sh | unset CFLAGS |
| poppler | recipe/install.sh | unset CPPFLAGS |
| poppler | recipe/install.sh | unset CXXFLAGS |
| poppler | recipe/parent/build.sh | unset CFLAGS |
| poppler | recipe/parent/build.sh | unset CPPFLAGS |
| poppler | recipe/parent/build.sh | unset CXXFLAGS |
| poppler | recipe/parent/install.sh | unset CFLAGS |

- **Repackaged upstream binaries · `cudatoolkit`**. The recipe retrieves NVIDIA’s CUDA installer. The distributed runtime library comes from that payload. `lib/libcudart.so.11.3.109` carries canary `False`, FORTIFY `unfortified`, and RELRO `none`.
- **Build flag override · `tk`**. The packaged build script supplies its own `CFLAGS`. `bin/wish9.0` carries canary `False`, FORTIFY `not_applicable`, and RELRO `full`.
- **Go toolchain · `gh`**. The scanner identifies Go code. `bin/gh` carries canary `False`, FORTIFY `not_applicable`, and RELRO `partial`.
- **Rust toolchain · `uv`**. The scanner identifies Rust code. `bin/uv` carries canary `True`, FORTIFY `unfortified`, and RELRO `full`.

## x86-64 Linux musl

0/1,000 (0.0%) sampled packages and 0/9,627 (0.0%) native files.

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
| openssl | lib/libssl.so.3 | True | partial | full | True | True | False | False | — |
| gmp | lib/libgmpxx.so.4.7.0 | True | not_applicable | full | True | True | False | False | — |
| rdma-core | bin/ibv_devices | True | unfortified | full | True | True | False | False | — |
| xxhash | lib/libxxhash.so.0.8.3 | True | unfortified | full | True | True | False | False | — |
| rasterio | lib/python3.14t/site-packages/rasterio/cache.cpython-314t-x86_64-linux-gnu.so | True | unfortified | full | True | True | False | False | — |
| cuda-nvcc-tools | bin/__nvcc_device_query | False | unfortified | partial | False | True | False | False | — |
| pyopencl | lib/python3.13/site-packages/pyopencl/_cl.cpython-313-x86_64-linux-gnu.so | False | unfortified | full | True | True | False | False | — |
| gmsh | bin/gmsh | False | not_applicable | full | True | True | False | False | — |
| coin-or-utils | lib/libCoinUtils.so.3.11.13 | True | partial | full | True | True | False | False | — |
| r-s7 | lib/R/library/S7/libs/S7.so | True | partial | full | True | True | False | False | — |

