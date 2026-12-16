# JLine PR #2501 follow-up

**READY.** All nine patched builds have full RELRO and preserve their stock ABI and libc requirements. Seven targets gained immediate binding. Both musl targets already had full RELRO and kept identical bytes. All eight published stock members reproduced 4.7.1 byte for byte, and both variants loaded for every target. RISC-V has no published member. Both branch revisions passed the Maven reactor checks. [ELF comparison](evidence/elf-summary.tsv) · [Byte comparisons](evidence/byte-comparison.tsv) · [Load summary](evidence/load-summary.tsv) · [Maven verification](evidence/maven-verification.txt)

Commit `d5621217b5ad3943a87c90ddd550185b2c122207` follows the fork's `84d7bbfcef82e60f5941b5eef9539d2ab540ddb7` commit. The author is Dickson <dickson.wu654@gmail.com>. `git diff --check` and reverse application of the format patch passed. The only changes are nine `-Wl,-z,relro,-z,now` additions to `native/Makefile.common`. The commit has no signature or trailers. [Patch](patch.diff) · [Commit](evidence/commit.txt) · [Scope check](evidence/patch-scope.txt)

## Target evidence

Each flag pair lists `GNU_RELRO` and immediate binding (`BIND_NOW` or `FLAGS_1 NOW`), in that order. In every completed pair, exports, imports, all GLIBC version requirements and `DT_NEEDED` entries match. The GLIBC column reports the highest requirement in both builds.

| Target | Builder | Stock flags | Patched flags | Highest GLIBC | Stock equals 4.7.1 | Both variants loaded |
| --- | --- | --- | --- | --- | --- | --- |
| [Linux-x86](evidence/elf-x86.txt) | Pinned dockcross x86 | Yes / No | Yes / Yes | 2.34 | Yes | [Native i386](evidence/build-x86.log) |
| [Linux-arm](evidence/elf-arm.txt) | Pinned multiarch crossbuild, arm-linux-gnueabi | Yes / No | Yes / Yes | 2.17 | Yes | [QEMU ARM](evidence/load-arm.log) |
| [Linux-armv6](evidence/elf-armv6.txt) | Pinned dockcross armv6 | Yes / No | Yes / Yes | 2.34 | Yes | [QEMU ARM, ARM1176](evidence/build-armv6.log) |
| [Linux-armv7](evidence/elf-armv7.txt) | Pinned multiarch crossbuild, arm-linux-gnueabihf | Yes / No | Yes / Yes | 2.17 | Yes | [QEMU ARM](evidence/load-armv7.log) |
| [Linux-arm64](evidence/elf-arm64.txt) | Pinned multiarch crossbuild, aarch64-linux-gnu | Yes / No | Yes / Yes | 2.17 | Yes | [QEMU AArch64](evidence/load-arm64.log) |
| [Linux-ppc64](evidence/elf-ppc64.txt) | Pinned multiarch crossbuild, powerpc64le-linux-gnu | Yes / No | Yes / Yes | 2.17 | Yes | [QEMU ppc64le](evidence/load-ppc64.log) |
| [Linux-riscv64](evidence/elf-riscv64.txt) | JLine's direct native target with Debian cross-GCC | Yes / No | Yes / Yes | 2.34 | No member | [QEMU RISC-V](evidence/build-riscv64.log) |
| [Linux-musl-x86_64](evidence/elf-musl-x86_64.txt) | Alpine 3.20, amd64 | Yes / Yes | Yes / Yes | None | Yes | [Native x86_64](evidence/retry-build-musl-x86_64.log) |
| [Linux-musl-arm64](evidence/elf-musl-arm64.txt) | Alpine 3.20, arm64 | Yes / Yes | Yes / Yes | None | Yes | [QEMU AArch64](evidence/build-musl-arm64-recovery.log) |

Both published musl members already have full RELRO. The explicit flags left each musl rebuild byte-identical to its stock counterpart. [Byte comparisons](evidence/byte-comparison.tsv) · [ELF analysis](evidence/elf-summary.tsv)

## Maven reactor

Each lane passed `mvn -B -ntp -pl native,terminal-jni,jansi -am verify` on Maven 3.9.11 and Temurin 25.0.1. Each reported 818 tests, two skipped, zero failures and zero errors. The `native` and `jansi` JAR members matched that lane's rebuilt glibc x86_64 library byte for byte. JVM logs confirmed loads and JNI symbol resolution in the native and terminal-jni test suites. [Suite and JAR evidence](evidence/maven-verification.txt) · [Maven version and exit codes](evidence/maven-reactor.log)

## Build and load method

- I built the fork parent and the follow-up commit in separate source trees. The 4.7.1 tag `515be8b00027a4d600a455aaba9d7fdae075bb56` and the parent have identical native C sources and `native/Makefile`. Both lanes used the JDK 11 headers fetched by that Makefile. I ran the Linux recipes' `make clean-native` and `make -j3 native` with the same platform and toolchain settings. I parsed the resulting ELFs and the Maven Central members with `readelf` and compared the files with `cmp`. [JAR source](https://repo.maven.apache.org/maven2/org/jline/jline-native/4.7.1/jline-native-4.7.1.jar) · [JAR checksum](evidence/maven-central.sha256) · [JNI headers](evidence/includes.sha256) · [ELF summary](evidence/elf-summary.tsv) · [Byte comparisons](evidence/byte-comparison.tsv)
- The project pins the glibc builder digests for `native-all`. The two musl recipes use `alpine:3.20`. I recorded the two platform digests used in this run. Linux-riscv64 has a direct `make native OS_NAME=Linux OS_ARCH=riscv64` path, so I used that path with Debian trixie's RISC-V cross-GCC 14.2.0 and binutils 2.44. JLine has no release recipe, builder pin, or 4.7.1 JAR member for RISC-V. [Native Makefile](https://github.com/jline/jline3/blob/84d7bbfcef82e60f5941b5eef9539d2ab540ddb7/native/Makefile) · [Target definitions](https://github.com/jline/jline3/blob/84d7bbfcef82e60f5941b5eef9539d2ab540ddb7/native/Makefile.common) · [Image digests](evidence/pulls.log) · [RISC-V build](evidence/build-riscv64.log)
- For musl arm64, I ran Alpine's arm64 compiler, assembler, linker and Make under QEMU user mode with PRoot inside Docker. I exposed Alpine's own GCC helper binaries through `COMPILER_PATH` and ran the resulting load probe with static QEMU directly. The stock binary matched the published member with `cmp`. [Alpine arm64 replay](evidence/build-musl-arm64-recovery.log)
- The load probe used `dlopen` in `RTLD_LAZY` and `RTLD_NOW` modes and resolved `Java_org_jline_nativ_CLibrary_isatty` with `dlsym`. I ran the x86 and musl x86_64 probes natively in Docker, and used direct static QEMU user mode with the matching libc for the foreign probes. The host's binfmt settings were untouched. The stock and patched x86_64 glibc library was also rebuilt for the Maven suites and matched the prior x86_64 patch hash in both lanes. The parent already uses the x86_64 flags. [QEMU packages](evidence/emulation-packages.txt) · [Rebuilt x86_64 ELF](evidence/elf-x86_64.txt) · [Prior release replay](../evidence/release-suite-summary.txt)

## Project policy

- The README welcomes pull requests. I found no separate CONTRIBUTING file or CLA or DCO requirement in the repository guidance or public PR head checks. `CLAUDE.md` specifies Conventional Commits and asks contributors to omit AI co-author trailers and attribution lines. [Contributing](https://github.com/jline/jline3/blob/84d7bbfcef82e60f5941b5eef9539d2ab540ddb7/README.md#contributing) · [Project guidance](https://github.com/jline/jline3/blob/84d7bbfcef82e60f5941b5eef9539d2ab540ddb7/CLAUDE.md) · [PR head checks](evidence/pr-check-runs.tsv)
- JLine CI watches `native/Makefile.common`. Its native refresh workflow can update stale tracked libraries on the PR branch when maintainers can modify the fork, and PR #2501 has that setting enabled. This commit contains the Makefile changes. [Native check](https://github.com/jline/jline3/blob/84d7bbfcef82e60f5941b5eef9539d2ab540ddb7/.github/workflows/master-build.yml) · [Refresh workflow](https://github.com/jline/jline3/blob/84d7bbfcef82e60f5941b5eef9539d2ab540ddb7/.github/workflows/rebuild-native-pr.yml) · [PR metadata](evidence/pr-metadata.json)
