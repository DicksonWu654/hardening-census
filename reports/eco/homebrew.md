# Homebrew native hardening census

I ranked 1,000 currently published Homebrew/core formulae by stable installs in the Homebrew/core 365-day analytics from 2025-12-11 through 2026-12-11. The cutoff was 20,043 installs. The cohort uses current core formula names and excludes HEAD installs and third-party taps. The weight covers installs across operating systems and architectures. I selected each available x86_64_linux bottle and, among the top 200, one macOS arm64 bottle per formula with preference for the newest macOS target. Of the top 200, 6/200 have no arm64 macOS bottle tag (ca-certificates, certifi, libcap, bubblewrap, nvm, keyutils). The inventory records all advertised tags, including arm64_linux availability for 915/1,000 ranked formulae. [Homebrew/core 365-day analytics](https://formulae.brew.sh/api/analytics/install/homebrew-core/365d.json) · [Formula JSON API](https://formulae.brew.sh/api/formula.json)

Homebrew/core centrally builds and publishes bottles. BrewTestBot builds on supported platforms during pull-request CI and uploads the bottles to GitHub Packages after approval. Homebrew automatically downloads the matching bottle when the install qualifies. This census retrieved digest-addressed blobs with scoped anonymous GHCR tokens. [Homebrew/brew Bottles.md, lines 7–26](https://github.com/Homebrew/brew/blob/555f92abda69866e29cc7944cb9b3c03d419aeff/docs/Bottles.md#L7-L26)

At the cited Homebrew/brew revision, superenv prepends compiler shims to PATH, chooses CPU optimization flags and defaults to -O2 for GCC and -Os for other compilers. Linux overrides the optimization level to -O2. The C/C++ shim injects these flags, declared include and library paths, and a build-path remap. Linux linking adds brewed glibc search paths, runtime paths and a dynamic linker path when available. These branches have no unconditional injection of stack-protector, FORTIFY, full RELRO, PIE or x86 CET flags. The shim emits -mbranch-protection=standard for Linux arm64 when GCC is at least 9. This enables pointer authentication and BTI on that target. The macOS measurement uses the arm64e Mach-O subtype. [ENV/super.rb, lines 92–132](https://github.com/Homebrew/brew/blob/555f92abda69866e29cc7944cb9b3c03d419aeff/Library/Homebrew/extend/ENV/super.rb#L92-L132) · [Linux ENV/super.rb, lines 35–56](https://github.com/Homebrew/brew/blob/555f92abda69866e29cc7944cb9b3c03d419aeff/Library/Homebrew/extend/os/linux/extend/ENV/super.rb#L35-L56) · [Compiler shim, lines 320–407](https://github.com/Homebrew/brew/blob/555f92abda69866e29cc7944cb9b3c03d419aeff/Library/Homebrew/shims/super/cc#L320-L407) · [Branch-protection condition, lines 476–478](https://github.com/Homebrew/brew/blob/555f92abda69866e29cc7944cb9b3c03d419aeff/Library/Homebrew/shims/super/cc#L476-L478)

The Homebrew/core GCC formula configures default PIE on Linux. This provides a concrete example of a toolchain default outside the compiler shim. The bottle results also reflect the compilers, recipe options and upstream build systems in use for each release. [GCC formula, lines 116–126](https://github.com/Homebrew/homebrew-core/blob/0d9a7fc340956fa97e8180cb3884e0b7660ed30c/Formula/g/gcc.rb#L116-L126)

## Coverage

| Artifact scope | Ranked packages with candidate | Scanned artifacts | Artifacts containing native files |
| --- | --- | --- | --- |
| x86-64 Linux | 915/1,000 | 915/915 | 891/915 |
| arm64 macOS | 194/200 | 194/194 | 191/194 |

Artifact processing completed for 1,109/1,109 candidates. The scanner emitted 25,119 binary rows and 381 bundled-library detections from those 1,109 artifacts. 356/25,119 binary rows record a parse error.

## x86-64 Linux glibc-targeted ELF

The headline denominator is 13,275/25,119 scanned native files from 858/1,000 ranked packages representing 232,790,814/258,419,778 (90.08%) of ranked popularity. 12,619/13,275 files directly name a common glibc runtime library in their dependencies.

The package column counts packages with at least one eligible file or slice carrying the listed property. The popularity column assigns each such package its full download or install count once per row. Separate files in one package can put it in several FORTIFY or RELRO categories, so those package rates can sum to more than 100%. File counts for FORTIFY and RELRO are mutually exclusive. Popularity includes other versions and platforms.

Canary and FORTIFY use symbol evidence. A compiler can emit a canary only for functions that meet its protection criteria. FORTIFY compares checked imports with candidate unchecked imports, which can remain when an individual call is safe or ineligible. NX requires a non-executable PT_GNU_STACK marker. CET requires the corresponding GNU property note. ELF rates cover linked executables and shared objects with successful parses. The glibc-targeted scope follows the published tag and excludes files whose paths or dependencies identify musl. Shared objects can have no direct libc dependency and still load into a glibc process. Standalone executables without any declared shared-library dependencies remain outside the headline. Compiler and linker flags cannot be inferred unambiguously from these properties.

| Property | ELF files | Packages with evidence | Popularity weight |
| --- | --- | --- | --- |
| Canary | 11,013/13,275 (82.96%) | 756/858 (88.11%) | 217,301,465/232,790,814 (93.35%) |
| FORTIFY fortified | 844/13,275 (6.36%) | 187/858 (21.79%) | 52,030,008/232,790,814 (22.35%) |
| FORTIFY partial | 5,549/13,275 (41.80%) | 678/858 (79.02%) | 204,553,434/232,790,814 (87.87%) |
| FORTIFY unfortified | 3,605/13,275 (27.16%) | 297/858 (34.62%) | 74,540,465/232,790,814 (32.02%) |
| FORTIFY n.a. | 3,277/13,275 (24.69%) | 254/858 (29.60%) | 69,036,301/232,790,814 (29.66%) |
| RELRO full | 6,269/13,275 (47.22%) | 532/858 (62.00%) | 152,136,262/232,790,814 (65.35%) |
| RELRO partial | 6,918/13,275 (52.11%) | 564/858 (65.73%) | 184,752,670/232,790,814 (79.36%) |
| RELRO none | 88/13,275 (0.66%) | 70/858 (8.16%) | 9,716,770/232,790,814 (4.17%) |
| BIND_NOW | 6,270/13,275 (47.23%) | 532/858 (62.00%) | 152,136,262/232,790,814 (65.35%) |
| NX | 13,273/13,275 (99.98%) | 858/858 (100.00%) | 232,790,814/232,790,814 (100.00%) |
| CET IBT | 12,483/13,275 (94.03%) | 660/858 (76.92%) | 202,722,232/232,790,814 (87.08%) |
| CET SHSTK | 12,501/13,275 (94.17%) | 664/858 (77.39%) | 204,849,900/232,790,814 (88.00%) |

| Gap | Affected eligible packages | Popularity weight |
| --- | --- | --- |
| At least one file without canary evidence | 297/858 (34.62%) | 78,837,285/232,790,814 (33.87%) |
| At least one FORTIFY-eligible file with unchecked imports | 781/797 (97.99%) | 222,099,131/224,483,426 (98.94%) |
| At least one file without full RELRO | 628/858 (73.19%) | 193,559,610/232,790,814 (83.15%) |

## Compiler signatures and language

Compiler signatures come from .comment. A file can contain strings from several toolchains or linked objects. Language is the scanner's inference from comments, symbols, dependencies and sections. In the absence of these markers, the inference is unknown.

| Compiler family combination | ELF files |
| --- | --- |
| GCC | 12,723/13,275 (95.84%) |
| Clang/LLVM + GCC | 249/13,275 (1.88%) |
| GCC + rustc | 193/13,275 (1.45%) |
| no .comment | 89/13,275 (0.67%) |
| Clang/LLVM + GCC + rustc | 10/13,275 (0.08%) |
| Clang/LLVM | 5/13,275 (0.04%) |
| Clang/LLVM + rustc | 3/13,275 (0.02%) |
| Clang/LLVM + GCC + Intel | 1/13,275 (0.01%) |
| GCC + Intel | 1/13,275 (0.01%) |
| other .comment | 1/13,275 (0.01%) |

| Language inference | ELF files |
| --- | --- |
| c_cpp | 12,938/13,275 (97.46%) |
| rust | 190/13,275 (1.43%) |
| go | 92/13,275 (0.69%) |
| unknown | 26/13,275 (0.20%) |
| mixed | 20/13,275 (0.15%) |
| fortran | 9/13,275 (0.07%) |

### Most common exact .comment strings

Each file contributes once to each distinct string it contains.

| Signature | ELF files |
| --- | --- |
| GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | 11,432/13,275 (86.12%) |
| GCC: (Ubuntu 12.3.0-1ubuntu1~22.04.3) 12.3.0 | 458/13,275 (3.45%) |
| GCC: (Ubuntu 12.3.0-1ubuntu1~22.04.2) 12.3.0 | 314/13,275 (2.37%) |
| GCC: (GNU) 12.5.0 | 289/13,275 (2.18%) |
| GCC: (Ubuntu 14.2.0-4ubuntu2~24.04.1) 14.2.0 | 249/13,275 (1.88%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04) 11.4.0 | 187/13,275 (1.41%) |
| rustc version 1.99.1 (58cf8f9c3 2026-10-13) (Homebrew) | 86/13,275 (0.65%) |
| Linker: LLD 21.0.0 | 71/13,275 (0.53%) |
| clang version 21.0.0 | 64/13,275 (0.48%) |
| rustc version 1.100.1 (20ddd0171 2026-11-25) (Homebrew) | 62/13,275 (0.47%) |
| GCC: (Homebrew GCC 16.2.0) 16.2.0 | 60/13,275 (0.45%) |
| Homebrew clang version 23.1.7 | 59/13,275 (0.44%) |
| GCC: (Homebrew GCC 14.4.0) 14.4.0 | 47/13,275 (0.35%) |
| clang version 21.0.0 (https://github.com/swiftlang/llvm-project.git 82cdc19fa54d566969527b56f587ea8ea30bef51) | 40/13,275 (0.30%) |
| GCC: (Ubuntu 11.3.0-1ubuntu1~22.04) 11.3.0 | 37/13,275 (0.28%) |
| Homebrew clang version 23.1.6 | 36/13,275 (0.27%) |
| rustc version 1.100.0 (0ef1bc386 2026-11-09) (Homebrew) | 30/13,275 (0.23%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.2) 11.4.0 | 26/13,275 (0.20%) |
| GCC: (Ubuntu 5.4.0-6ubuntu1~16.04.12) 5.4.0 20160609 | 26/13,275 (0.20%) |
| GCC: (Ubuntu 11.2.0-19ubuntu1) 11.2.0 | 22/13,275 (0.17%) |

## macOS arm64 Mach-O

The denominator is 2,445 arm64 executable, dylib and bundle slices from 191 artifacts and 191/200 ranked packages. PIE is measured for executable slices. FORTIFY uses checked imports and arm64e uses the CPU subtype.

| Property | Arm64 slices | Packages with evidence | Popularity weight |
| --- | --- | --- | --- |
| Canary | 1,722/2,445 (70.43%) | 169/191 (88.48%) | 163,475,710/180,052,554 (90.79%) |
| FORTIFY checked import | 730/2,445 (29.86%) | 116/191 (60.73%) | 111,670,835/180,052,554 (62.02%) |
| PIE (executables) | 1,077/1,077 (100.00%) | 132/132 (100.00%) | 128,193,277/128,193,277 (100.00%) |
| arm64e | 0/2,445 (0.00%) | 0/191 (0.00%) | 0/180,052,554 (0.00%) |

## Scanned platform inventory

| Published tag | Format | Machine | Files |
| --- | --- | --- | --- |
| arm64_golden_gate | elf | EM_AARCH64 | 2/25,119 |
| arm64_golden_gate | elf | EM_LOONGARCH | 1/25,119 |
| arm64_golden_gate | elf | EM_PPC64 | 1/25,119 |
| arm64_golden_gate | elf | EM_RISCV | 1/25,119 |
| arm64_golden_gate | elf | EM_S390 | 1/25,119 |
| arm64_golden_gate | elf | EM_X86_64 | 6/25,119 |
| arm64_golden_gate | mach_o | ARM64 | 2,573/25,119 |
| arm64_golden_gate | mach_o | X86_64 | 1/25,119 |
| arm64_golden_gate | mach_o | universal | 8/25,119 |
| arm64_golden_gate | pe | AMD64 | 10/25,119 |
| arm64_golden_gate | pe | ARM64 | 8/25,119 |
| arm64_golden_gate | pe | I386 | 11/25,119 |
| x86_64_linux | elf | 36902 | 1/25,119 |
| x86_64_linux | elf | EM_AARCH64 | 3/25,119 |
| x86_64_linux | elf | EM_ARM | 1/25,119 |
| x86_64_linux | elf | EM_LOONGARCH | 1/25,119 |
| x86_64_linux | elf | EM_NONE | 356/25,119 |
| x86_64_linux | elf | EM_PARISC | 2/25,119 |
| x86_64_linux | elf | EM_PPC | 2/25,119 |
| x86_64_linux | elf | EM_PPC64 | 1/25,119 |
| x86_64_linux | elf | EM_RISCV | 1/25,119 |
| x86_64_linux | elf | EM_S390 | 2/25,119 |
| x86_64_linux | elf | EM_SPARC | 1/25,119 |
| x86_64_linux | elf | EM_SPARCV9 | 1/25,119 |
| x86_64_linux | elf | EM_X86_64 | 13,807/25,119 |
| x86_64_linux | mach_o | ARM64 | 1/25,119 |
| x86_64_linux | mach_o | X86_64 | 1/25,119 |
| x86_64_linux | pe | 0xfd1d | 848/25,119 |
| x86_64_linux | pe | AMD64 | 57/25,119 |
| x86_64_linux | pe | ARM64 | 38/25,119 |
| x86_64_linux | pe | ARMNT | 2/25,119 |
| x86_64_linux | pe | I386 | 7,368/25,119 |
| x86_64_linux | pe | IA64 | 2/25,119 |

| Format | Parser error class | Affected native files |
| --- | --- | --- |
| elf | ELFError | 356/25,119 |

ELF-format Scheme caches shipped by Guile and GDB account for 356/356 parser errors. Guile loads those files as compiled Scheme modules.

The Linux dotnet bottle contributes 2,784/8,344 PE-format files from its managed payload. The PE signature describes the container format. These rows stay outside the Linux ELF and macOS Mach-O denominators.

## Fresh-download cross-checks

Ten distinct packages were redownloaded. Package and member SHA-256 matched the original scan for each check. GNU readelf inspected program headers, dynamic tags, symbol tables, GNU property notes and .comment.

| Package | Fresh member | Canary | Checked imports (up to 3) | RELRO | BIND_NOW | GNU_STACK | CET | First .comment | Scanner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| openssl@3 | openssl@3/3.5.10/bin/openssl | present | __fdelt_chk, __fprintf_chk, __memcpy_chk (+5) | full | yes | RW | IBT+SHSTK | GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | agree |
| xz | xz/5.8.5/bin/lzmadec | present | __fprintf_chk, __memcpy_chk, __printf_chk (+1) | full | yes | RW | IBT+SHSTK | GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | agree |
| sqlite | sqlite/3.55.0/bin/sqlite3 | present | __fprintf_chk, __memcpy_chk, __memset_chk (+3) | full | yes | RW | IBT+SHSTK | GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | agree |
| gh | gh/2.106.1/bin/gh | absent | none | none | no | RW | none | none | agree |
| node | node/26.15.0/bin/node | absent | none | full | yes | RW | IBT+SHSTK | GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | agree |
| zstd | zstd/1.6.0/bin/pzstd | present | __fprintf_chk, __fread_chk, __memcpy_chk | full | yes | RW | IBT+SHSTK | GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | agree |
| readline | readline/8.3.6/lib/libhistory.so.8.3 | present | __fprintf_chk, __snprintf_chk, __sprintf_chk (+1) | partial | no | RW | IBT+SHSTK | GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | agree |
| lz4 | lz4/1.11.1/bin/lz4 | present | __fprintf_chk, __fread_chk, __memcpy_chk (+3) | full | yes | RW | IBT+SHSTK | GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | agree |
| pcre2 | pcre2/10.49/bin/pcre2grep | present | __fprintf_chk, __memcpy_chk, __printf_chk (+2) | full | yes | RW | IBT+SHSTK | GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | agree |
| glib | glib/2.90.2/bin/gapplication | present | none | full | yes | RW | IBT+SHSTK | GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0 | agree |

Five additional fresh arm64 executable slices were checked with LLVM objdump.

| Formula | Fresh member | Canary | FORTIFY | PIE | arm64e | Scanner |
| --- | --- | --- | --- | --- | --- | --- |
| openssl@3 | openssl@3/3.5.10/bin/openssl | yes | yes | yes | no | agree |
| xz | xz/5.8.5/bin/lzmadec | yes | no | yes | no | agree |
| sqlite | sqlite/3.55.0/bin/sqlite3 | yes | yes | yes | no | agree |
| gh | gh/2.106.1/bin/gh | no | no | yes | no | agree |
| node | node/26.15.0/bin/node | no | no | yes | no | agree |
