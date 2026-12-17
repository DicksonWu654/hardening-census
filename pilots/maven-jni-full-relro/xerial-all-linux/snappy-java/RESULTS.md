# Snappy Java 1.1.10.12 Linux full RELRO

**READY.** 12 of 12 targets have verified full RELRO with matching paired ABI and GLIBC requirements.

The native refresh invokes `make clean-native native-all` and the release publishes the bundled resources. The JAR also carries Linux `ppc`, `ppc64` and `loongarch64` members. They have no active recipe in that workflow. The patch adds the flags to the 11 other live link definitions and keeps the original x86-64 flags. [Native workflow](https://github.com/xerial/snappy-java/blob/71683f76863faede57302a7f075a59388b770096/.github/workflows/build-native.yml) · [Makefile](https://github.com/xerial/snappy-java/blob/71683f76863faede57302a7f075a59388b770096/Makefile) · [JAR inventory](../evidence/published-inventory.tsv)

Published, stock and patched ELF checks list GNU_RELRO followed by BIND_NOW or FLAGS_1 NOW. The symbol comparison includes versioned dynamic names, bindings and visibility. The final GLIBC column is the highest numbered version in each ELF version-needs table.

| Target | Published RELRO/NOW | Stock RELRO/NOW | Patched RELRO/NOW | Exports / imports | Highest GLIBC stock / patched | Stock matches JAR | Runtime |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [x86](../evidence/snappy/x86.patched.elf.txt) | no/no | no/no | yes/yes | yes/yes | 2.3.2 / 2.3.2 | yes | [Both eager loads passed](../evidence/snappy/x86.load.log) · [Stock suite](../evidence/snappy/x86.stock.suite.log) · [Patched suite](../evidence/snappy/x86.patched.suite.log) |
| [x86_64](../evidence/snappy/x86_64.patched.elf.txt) | no/no | no/no | yes/yes | yes/yes | 2.3.2 / 2.3.2 | yes | [Both eager loads passed](../evidence/snappy/x86_64.load.log) · [Stock suite](../evidence/snappy/x86_64.stock.suite.log) · [Patched suite](../evidence/snappy/x86_64.patched.suite.log) · [Prior JNI suites](../evidence/prior-x86_64/snappy/release-suite-summary.txt) |
| [x86_64-musl](../evidence/snappy/x86_64-musl.patched.elf.txt) | yes/yes | yes/yes | yes/yes | yes/yes | none / none | yes | [Both eager loads passed](../evidence/snappy/x86_64-musl.load.log) · [Both JNI smoke runs passed](../evidence/snappy/x86_64-musl.jni-smoke.log) |
| [arm](../evidence/snappy/arm.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.4 / 2.4 | yes | [Both eager loads passed](../evidence/snappy/arm.load.log) · [Both JNI smoke runs passed](../evidence/snappy/arm.jni-smoke.log) |
| [armv6](../evidence/snappy/armv6.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.4 / 2.4 | yes | [Both eager loads passed](../evidence/snappy/armv6.load.log) · [Both JNI smoke runs passed](../evidence/snappy/armv6.jni-smoke.log) |
| [armv7](../evidence/snappy/armv7.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.4 / 2.4 | yes | [Both eager loads passed](../evidence/snappy/armv7.load.log) · [Both JNI smoke runs passed](../evidence/snappy/armv7.jni-smoke.log) |
| [aarch64](../evidence/snappy/aarch64.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.17 / 2.17 | no | [Both eager loads passed](../evidence/snappy/aarch64.load.log) · [Both JNI smoke runs passed](../evidence/snappy/aarch64.jni-smoke.log) |
| [android-arm](../evidence/snappy/android-arm.patched.elf.txt) | yes/yes | yes/yes | yes/yes | yes/yes | none / none | yes | Android runtime unavailable |
| [android-aarch64](../evidence/snappy/android-aarch64.patched.elf.txt) | yes/yes | yes/yes | yes/yes | yes/yes | none / none | yes | Android runtime unavailable |
| [ppc64le](../evidence/snappy/ppc64le.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.17 / 2.17 | no | [Both eager loads passed](../evidence/snappy/ppc64le.load.log) · [Both JNI smoke runs passed](../evidence/snappy/ppc64le.jni-smoke.log) |
| [riscv64](../evidence/snappy/riscv64.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.34 / 2.34 | yes | [Both eager loads passed](../evidence/snappy/riscv64.load.log) · [Both JNI smoke runs passed](../evidence/snappy/riscv64.jni-smoke.log) |
| [s390x](../evidence/snappy/s390x.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.4 / 2.4 | yes | [Both eager loads passed](../evidence/snappy/s390x.load.log) · [Both JNI smoke runs passed](../evidence/snappy/s390x.jni-smoke.log) |

The stock build was byte-identical to the JAR for 10 completed targets. Exact member names, SHA-256 values and paired ABI checks are in the evidence table. Builder tags are recorded as named by the projects. A `:latest` tag names a mutable input, and each pulled image was inspected for its resolved digest. [ELF data](../evidence/elf-matrix.tsv) · [Builder matrix](../evidence/builder-matrix.txt)

The earlier x86-64 release replay reproduced the published member byte for byte. Its patched build added full RELRO and kept the same imported and exported symbols and GLIBC version requirements. Each x86-64 `testFull` run passed 145 tests with one ignored. Both rebuilt libraries also passed a compression round trip on the CentOS 5 JVM. [ELF and ABI](../evidence/prior-x86_64/snappy/release-abi-comparison.txt) · [Test and load evidence](../evidence/prior-x86_64/snappy/release-suite-summary.txt)

The other three shipped Linux ELF members are recorded separately. [Published ELF details](../evidence/snappy/shipped-outside-workflow.txt)

I used the release source and changed only `Makefile.common` between lanes. The fork and release inputs for the native recipes also differ only in that file. [Method](../evidence/method.txt) · [Native source comparison](../evidence/snappy/release-input-difference.txt)

Fresh x86-64 suites passed 145 tests per lane with one ignored. On 32-bit x86, both unfiltered runs passed 134 tests and failed the same 11 large-array cases with Java heap exhaustion. Both reruns passed 145 tests using the project's CI setting, which skips those 11 cases. Both JNI round trips passed under QEMU on seven foreign Linux architectures. Snappy ARMv7 uses the soft-float ABI, and both JNI runs used the matching armel JVM. [Suite and resource hashes](../evidence/snappy/ci-suites.log) · [ARMv7 runtime](../evidence/snappy/armv7.jni-smoke.log)

Both builds for all ten targets outside Android passed eager loading. The Android stock and patched binaries are identical. The musl x86-64 JNI smoke runs used Alpine OpenJDK 17. [Test counts](../evidence/suite-summary.tsv)

The repository has no separate contribution guide. `CLAUDE.md` documents the build and test commands. I found no AI submission rule or CLA in the repository guidance. [Build guidance](https://github.com/xerial/snappy-java/blob/38cda3d2b93353285d2b29be6ad328291ab9c098/CLAUDE.md)

The fork branch has one unsigned follow-up commit by Dickson with no trailers. [Commit record](../evidence/snappy/commits.txt) · [Patch](patch.diff)

Stock binaries differed from the published member for `aarch64`, `ppc64le`. The ELF data include published-to-stock symbol and version comparisons.
