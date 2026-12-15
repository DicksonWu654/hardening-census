# RubyGems native hardening census

I ranked 5,000 gems by project-wide lifetime downloads using the RubyGems wildcard search API on 2026-12-11. The cutoff was 1,752,287 downloads. I inventoried 5,000/5,000 gems via the compact index and selected the highest stable version across platforms. For gems with no stable version in the index I used the version advertised by the project API. The scan covers Linux, Darwin and native Windows variants and generic ruby gems whose specification declares extension hooks or lists filenames typical of native payloads. The ranking and inventory include gems without scan candidates. [RubyGems downloads search](https://rubygems.org/api/v1/search.json?query=%2A) · [Compact Index](https://guides.rubygems.org/rubygems-org-compact-index-api/)

Publishers compile and upload platform gems, often using rake-compiler-dock cross-compilation images in release CI. The Nokogiri 1.19.7 workflow uses the GNU Linux image. The FFI 1.17.4 Rakefile calls the tool. Across the ranking, 15/5,000 generic gem specifications mention rake-compiler-dock, including grpc, google-protobuf and re2. A reference in the specification records a tool dependency or mention. Exact release flags require separate evidence. [rake-compiler-dock](https://github.com/rake-compiler/rake-compiler-dock/blob/a88ab022ecf2c37b5e1c12713ca2f5bca569af5d/README.md#L1-L35) · [Nokogiri workflow](https://github.com/sparklemotion/nokogiri/blob/v1.19.7/.github/workflows/ci.yml#L579-L604) · [FFI Rakefile](https://github.com/ffi/ffi/blob/v1.17.4/Rakefile#L127-L144)

The generic gem specification named an install-time hook and C, C++, or Objective-C source alongside that hook for 227/5,000 ranked gems. The scan finished for 227/227 of those generic gems. Of these, 195/227 shipped source only for native Ruby. Their generic archive contained no scanned native file, and the registry listed no separate native Ruby platform release. Examples include json, racc, nio4r, websocket-driver, puma, bigdecimal, msgpack, byebug, bcrypt, bootsnap, date, digest-crc. For GNU x86-64 Linux specifically, 211/227 lacked a generic native payload and either GNU platform tag. That count also includes gems with prebuilds for other platforms. The packaged metadata can miss extensions fetched by custom build hooks or whose source lives elsewhere. [RubyGems extensions guide](https://guides.rubygems.org/gems-with-extensions/)

| Gem | Version | Linux x86-64 platform variants | Headline ELF evidence |
| --- | --- | --- | --- |
| nokogiri | 1.19.7 | x86_64-linux-gnu, x86_64-linux-musl | yes |
| grpc | 1.86.0 | x86_64-linux-gnu, x86_64-linux-musl | yes |
| google-protobuf | 4.37.0 | x86_64-linux-gnu, x86_64-linux-musl | yes |
| ffi | 1.17.4 | x86_64-linux-gnu, x86_64-linux-musl | yes |
| sqlite3 | 2.10.2 | x86_64-linux-gnu, x86_64-linux-musl | yes |
| bcrypt | 3.1.22 | none | none |
| sassc | 2.4.0 | none | none |
| libv8-node | 24.12.0.1 | x86_64-linux, x86_64-linux-musl | none |
| mini_racer | 0.22.2 | none | none |
| re2 | 2.29.0 | x86_64-linux-gnu, x86_64-linux-musl | yes |
| msgpack | 1.8.7 | none | none |
| json | 3.2.0 | none | none |

Static archives are outside the linked-binary rates. Fresh downloads of the x86-64 Linux libv8 and libv8-node gems contained standard ar-format libv8_monolith.a members and yielded no linked binary rows. libv8-node can supply a static dependency to mini_racer, whose generic extension compiles locally. The headline also excludes the Dart AOT snapshot and libddwaf's hybrid musl-sysroot build. libddwaf publishes it under the unqualified x86_64-linux tag, and the binary has no dynamic libc dependency. [libv8-node build model](https://github.com/rubyjs/libv8-node/blob/0d3c1477bd3a89f6d84a86cb41fae84ea1b9514e/README.md#L62-L78) · [libddwaf release CI](https://github.com/DataDog/libddwaf-rb/blob/8636ba942a50ace58f2492341ba783a7c3d34463/.github/workflows/package.yml#L10-L18) · [libddwaf build documentation](https://github.com/DataDog/libddwaf-rb/blob/8636ba942a50ace58f2492341ba783a7c3d34463/README.md#L57-L65)

## Coverage

| Artifact scope | Ranked packages with candidate | Scanned artifacts | Artifacts containing native files |
| --- | --- | --- | --- |
| Generic ruby gem | 272/5,000 | 272/272 | 26/272 |
| Other native platform gem | 63/5,000 | 236/236 | 209/236 |
| x86-64 Linux GNU candidate | 34/5,000 | 35/35 | 33/35 |
| x86-64 Linux musl | 23/5,000 | 23/23 | 22/23 |

Artifact processing completed for 566/566 candidates. The scanner emitted 1,335 binary rows and 422 bundled-library detections from those 566 artifacts. 24/1,335 binary rows record a parse error.

## x86-64 Linux glibc-targeted ELF

The headline denominator is 126/1,335 scanned native files from 29/5,000 ranked packages representing 4,693,874,621/272,264,623,990 (1.72%) of ranked popularity. 126/126 files directly name a common glibc runtime library in their dependencies.

The package column counts packages with at least one eligible file or slice carrying the listed property. The popularity column assigns each such package its full download or install count once per row. Separate files in one package can put it in several FORTIFY or RELRO categories, so those package rates can sum to more than 100%. File counts for FORTIFY and RELRO are mutually exclusive. Popularity includes other versions and platforms.

Canary and FORTIFY use symbol evidence. A compiler can emit a canary only for functions that meet its protection criteria. FORTIFY compares checked imports with candidate unchecked imports, which can remain when an individual call is safe or ineligible. NX requires a non-executable PT_GNU_STACK marker. CET requires the corresponding GNU property note. ELF rates cover linked executables and shared objects with successful parses. The glibc-targeted scope follows the published tag and excludes files whose paths or dependencies identify musl. Shared objects can have no direct libc dependency and still load into a glibc process. Standalone executables without any declared shared-library dependencies remain outside the headline. Compiler and linker flags cannot be inferred unambiguously from these properties.

| Property | ELF files | Packages with evidence | Popularity weight |
| --- | --- | --- | --- |
| Canary | 78/126 (61.90%) | 22/29 (75.86%) | 4,462,303,884/4,693,874,621 (95.07%) |
| FORTIFY fortified | 0/126 (0.00%) | 0/29 (0.00%) | 0/4,693,874,621 (0.00%) |
| FORTIFY partial | 66/126 (52.38%) | 21/29 (72.41%) | 4,459,429,678/4,693,874,621 (95.01%) |
| FORTIFY unfortified | 60/126 (47.62%) | 12/29 (41.38%) | 762,988,108/4,693,874,621 (16.25%) |
| FORTIFY n.a. | 0/126 (0.00%) | 0/29 (0.00%) | 0/4,693,874,621 (0.00%) |
| RELRO full | 41/126 (32.54%) | 15/29 (51.72%) | 454,070,551/4,693,874,621 (9.67%) |
| RELRO partial | 84/126 (66.67%) | 17/29 (58.62%) | 4,348,591,694/4,693,874,621 (92.64%) |
| RELRO none | 1/126 (0.79%) | 1/29 (3.45%) | 15,675,785/4,693,874,621 (0.33%) |
| BIND_NOW | 41/126 (32.54%) | 15/29 (51.72%) | 454,070,551/4,693,874,621 (9.67%) |
| NX | 126/126 (100.00%) | 29/29 (100.00%) | 4,693,874,621/4,693,874,621 (100.00%) |
| CET IBT | 61/126 (48.41%) | 15/29 (51.72%) | 4,247,251,907/4,693,874,621 (90.48%) |
| CET SHSTK | 61/126 (48.41%) | 15/29 (51.72%) | 4,247,251,907/4,693,874,621 (90.48%) |

| Gap | Affected eligible packages | Popularity weight |
| --- | --- | --- |
| At least one file without canary evidence | 8/29 (27.59%) | 238,472,762/4,693,874,621 (5.08%) |
| At least one FORTIFY-eligible file with unchecked imports | 29/29 (100.00%) | 4,693,874,621/4,693,874,621 (100.00%) |
| At least one file without full RELRO | 18/29 (62.07%) | 4,364,267,479/4,693,874,621 (92.98%) |

## Compiler signatures and language

Compiler signatures come from .comment. A file can contain strings from several toolchains or linked objects. Language is the scanner's inference from comments, symbols, dependencies and sections. In the absence of these markers, the inference is unknown.

| Compiler family combination | ELF files |
| --- | --- |
| GCC | 90/126 (71.43%) |
| GCC + rustc | 23/126 (18.25%) |
| Clang/LLVM + GCC + rustc | 11/126 (8.73%) |
| Clang/LLVM | 1/126 (0.79%) |
| no .comment | 1/126 (0.79%) |

| Language inference | ELF files |
| --- | --- |
| c_cpp | 90/126 (71.43%) |
| rust | 32/126 (25.40%) |
| mixed | 3/126 (2.38%) |
| unknown | 1/126 (0.79%) |

### Most common exact .comment strings

Each file contributes once to each distinct string it contains.

| Signature | ELF files |
| --- | --- |
| GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | 66/126 (52.38%) |
| GCC: (Debian 10.2.1-6) 10.2.1 20210110 | 28/126 (22.22%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0 | 19/126 (15.08%) |
| rustc version 1.98.0 (88d9e12ae 2026-08-18) | 16/126 (12.70%) |
| rustc version 1.99.1 (58cf8f9c3 2026-10-13) | 5/126 (3.97%) |
| GCC: (Ubuntu 10.5.0-1ubuntu1~20.04) 10.5.0 | 4/126 (3.17%) |
| Linker: LLD 21.1.8 (/checkout/src/llvm-project/llvm 00d23d10dc48c6bb9d57ba96d4a748d85d77d0c7) | 4/126 (3.17%) |
| clang version 22.1.0-rc2 | 4/126 (3.17%) |
| rustc version 1.100.0 (0ef1bc386 2026-11-09) | 4/126 (3.17%) |
| rustc version 1.94.1 (e408947bf 2026-03-25) | 4/126 (3.17%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-44) | 3/126 (2.38%) |
| rustc version 1.95.0 (59807616e 2026-04-14) | 3/126 (2.38%) |
| GCC: (Debian 6.3.0-18+deb9u1) 6.3.0 20170516 | 2/126 (1.59%) |
| GCC: (GNU) 10.2.1 20210130 (Red Hat 10.2.1-11) | 2/126 (1.59%) |
| Debian clang version 23.1.2 (++20260920034005+85ac56026243-1~exp1~20260920034024.76) | 1/126 (0.79%) |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11) | 1/126 (0.79%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-29) | 1/126 (0.79%) |
| GCC: (GNU) 9.3.1 20200408 (Red Hat 9.3.1-2) | 1/126 (0.79%) |
| GCC: (Ubuntu 13.1.0-8ubuntu1~20.04.2) 13.1.0 | 1/126 (0.79%) |
| Linker: Debian LLD 23.1.2 | 1/126 (0.79%) |

## macOS arm64 Mach-O

The denominator is 162 arm64 executable, dylib and bundle slices from 50 artifacts and 45/5,000 ranked packages. PIE is measured for executable slices. FORTIFY uses checked imports and arm64e uses the CPU subtype.

| Property | Arm64 slices | Packages with evidence | Popularity weight |
| --- | --- | --- | --- |
| Canary | 134/162 (82.72%) | 36/45 (80.00%) | 5,354,788,694/5,626,262,916 (95.17%) |
| FORTIFY checked import | 89/162 (54.94%) | 25/45 (55.56%) | 4,949,669,225/5,626,262,916 (87.97%) |
| PIE (executables) | 45/45 (100.00%) | 16/16 (100.00%) | 853,450,629/853,450,629 (100.00%) |
| arm64e | 1/162 (0.62%) | 1/45 (2.22%) | 2,544,558/5,626,262,916 (0.05%) |

## Scanned platform inventory

| Published tag | Format | Machine | Files |
| --- | --- | --- | --- |
| aarch64-linux | elf | EM_AARCH64 | 78/1,335 |
| aarch64-linux-android | elf | EM_AARCH64 | 2/1,335 |
| aarch64-linux-gnu | elf | EM_AARCH64 | 72/1,335 |
| aarch64-linux-musl | elf | EM_AARCH64 | 96/1,335 |
| aarch64-mingw-ucrt | elf | EM_AARCH64 | 1/1,335 |
| aarch64-mingw-ucrt | pe | ARM64 | 10/1,335 |
| arm-linux | elf | EM_ARM | 3/1,335 |
| arm-linux-androideabi | elf | EM_ARM | 2/1,335 |
| arm-linux-gnu | elf | EM_ARM | 34/1,335 |
| arm-linux-gnueabihf | elf | EM_ARM | 2/1,335 |
| arm-linux-musl | elf | EM_ARM | 34/1,335 |
| arm-linux-musleabihf | elf | EM_ARM | 2/1,335 |
| arm64-darwin | mach_o | ARM64 | 116/1,335 |
| arm64-darwin | mach_o | universal | 1/1,335 |
| arm64-linux | elf | EM_AARCH64 | 2/1,335 |
| arm64-mswin64 | elf | EM_AARCH64 | 1/1,335 |
| arm64-mswin64 | pe | ARM64 | 1/1,335 |
| i386-mswin32 | pe | I386 | 4/1,335 |
| riscv64-linux-android | elf | EM_RISCV | 2/1,335 |
| riscv64-linux-gnu | elf | EM_RISCV | 2/1,335 |
| riscv64-linux-musl | elf | EM_RISCV | 2/1,335 |
| ruby | elf | EM_386 | 10/1,335 |
| ruby | elf | EM_AARCH64 | 54/1,335 |
| ruby | elf | EM_ARM | 8/1,335 |
| ruby | elf | EM_MIPS | 12/1,335 |
| ruby | elf | EM_PPC | 8/1,335 |
| ruby | elf | EM_PPC64 | 4/1,335 |
| ruby | elf | EM_S390 | 4/1,335 |
| ruby | elf | EM_X86_64 | 63/1,335 |
| ruby | mach_o | ARM | 4/1,335 |
| ruby | mach_o | ARM64 | 34/1,335 |
| ruby | mach_o | X86_64 | 30/1,335 |
| ruby | mach_o | universal | 9/1,335 |
| ruby | pe | AMD64 | 15/1,335 |
| ruby | pe | ARM64 | 2/1,335 |
| ruby | pe | I386 | 10/1,335 |
| universal-darwin | mach_o | universal | 1/1,335 |
| universal-mingw32 | pe | AMD64 | 10/1,335 |
| universal-mingw32 | pe | I386 | 10/1,335 |
| x64-mingw | pe | AMD64 | 1/1,335 |
| x64-mingw-ucrt | elf | EM_X86_64 | 1/1,335 |
| x64-mingw-ucrt | pe | AMD64 | 67/1,335 |
| x64-mingw32 | pe | AMD64 | 24/1,335 |
| x64-mswin64 | elf | EM_X86_64 | 1/1,335 |
| x64-mswin64 | pe | AMD64 | 1/1,335 |
| x86-linux | elf | EM_386 | 2/1,335 |
| x86-linux-gnu | elf | EM_386 | 22/1,335 |
| x86-linux-musl | elf | EM_386 | 22/1,335 |
| x86-mingw32 | pe | I386 | 67/1,335 |
| x86-mswin32-60 | pe | I386 | 15/1,335 |
| x86_64-darwin | mach_o | X86_64 | 110/1,335 |
| x86_64-darwin | mach_o | universal | 1/1,335 |
| x86_64-linux | elf | EM_X86_64 | 76/1,335 |
| x86_64-linux-android | elf | EM_X86_64 | 2/1,335 |
| x86_64-linux-gnu | elf | EM_X86_64 | 72/1,335 |
| x86_64-linux-musl | elf | EM_X86_64 | 96/1,335 |

| Format | Parser error class | Affected native files |
| --- | --- | --- |
| elf | ELFError | 4/1,335 |
| elf | ValueError | 20/1,335 |

## Fresh-download cross-checks

Ten distinct packages were redownloaded. Package and member SHA-256 matched the original scan for each check. GNU readelf inspected program headers, dynamic tags, symbol tables, GNU property notes and .comment.

| Package | Fresh member | Canary | Checked imports (up to 3) | RELRO | BIND_NOW | GNU_STACK | CET | First .comment | Scanner |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| nokogiri | lib/nokogiri/3.2/nokogiri.so | present | __fprintf_chk, __memcpy_chk, __memmove_chk (+7) | partial | no | RW | IBT+SHSTK | GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | agree |
| ffi | lib/3.0/ffi_c.so | present | __fprintf_chk, __sprintf_chk | partial | no | RW | IBT+SHSTK | GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | agree |
| pg | lib/3.1/pg_ext.so | present | __memcpy_chk | partial | no | RW | IBT+SHSTK | GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0 | agree |
| google-protobuf | lib/google/3.2/protobuf_c.so | present | __fprintf_chk, __longjmp_chk, __memcpy_chk (+2) | partial | no | RW | IBT+SHSTK | GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | agree |
| grpc | src/ruby/lib/grpc/3.2/grpc_c.so | present | __fdelt_chk, __fprintf_chk, __fread_chk (+7) | partial | no | RW | IBT+SHSTK | GCC: (Ubuntu 10.5.0-1ubuntu1~20.04) 10.5.0 | agree |
| sqlite3 | lib/sqlite3/3.2/sqlite3_native.so | present | __memcpy_chk, __memmove_chk, __memset_chk | partial | no | RW | IBT+SHSTK | GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | agree |
| commonmarker | lib/commonmarker/3.2/commonmarker.so | present | __memcpy_chk, __snprintf_chk, __vsnprintf_chk | full | yes | RW | none | GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | agree |
| prism | lib/prism/3.3/prism.so | present | __open_2 | partial | no | RW | IBT+SHSTK | GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | agree |
| sorbet-static | libexec/sorbet | present | __fdelt_chk, __memset_chk, __vsnprintf_chk | full | yes | RW | none | Linker: LLD 22.1.3 (https://github.com/llvm/llvm-project e9846648fd6183ee6d8cbdb4502213fcf902a211) | agree |
| re2 | lib/3.1/re2.so | present | __fread_chk, __memcpy_chk, __memmove_chk (+2) | partial | no | RW | IBT+SHSTK | GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | agree |
