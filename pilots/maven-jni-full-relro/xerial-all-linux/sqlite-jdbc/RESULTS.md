# SQLite JDBC 3.55.0.0 Linux full RELRO

**READY.** 15 of 15 targets have verified full RELRO with matching paired ABI and GLIBC requirements.

The native refresh derives its build matrix from `native-all`. Maven publishes 11 Linux ELF members in the main JAR and four in the `natives-android` classifier. The patch adds the flags at final link flag selection for `Linux`, `Linux-Musl` and `Linux-Android`. Linux AArch64 and the musl recipes inherit the defaults, so the flags also reach those builds. [Native workflow](https://github.com/xerial/sqlite-jdbc/blob/fa41ae0cbb712f4bb79843aa58e6b0a453e82060/.github/workflows/build-native.yml) · [Makefile](https://github.com/xerial/sqlite-jdbc/blob/fa41ae0cbb712f4bb79843aa58e6b0a453e82060/Makefile) · [JAR inventory](../evidence/published-inventory.tsv)

Published, stock and patched ELF checks list GNU_RELRO followed by BIND_NOW or FLAGS_1 NOW. The symbol comparison includes versioned dynamic names, bindings and visibility. The final GLIBC column is the highest numbered version in each ELF version-needs table.

| Target | Published RELRO/NOW | Stock RELRO/NOW | Patched RELRO/NOW | Exports / imports | Highest GLIBC stock / patched | Stock matches JAR | Runtime |
| --- | --- | --- | --- | --- | --- | --- | --- |
| [x86](../evidence/sqlite/x86.patched.elf.txt) | no/no | no/no | yes/yes | yes/yes | 2.3 / 2.3 | yes | [Both eager loads passed](../evidence/sqlite/x86.load.log) · [Stock suite](../evidence/sqlite/x86.stock.suite.log) · [Patched suite](../evidence/sqlite/x86.patched.suite.log) · [Selected stock suite](../evidence/sqlite/x86.stock.filtered-suite.log) · [Selected patched suite](../evidence/sqlite/x86.patched.filtered-suite.log) |
| [x86_64](../evidence/sqlite/x86_64.patched.elf.txt) | no/no | no/no | yes/yes | yes/yes | 2.3 / 2.3 | yes | [Both eager loads passed](../evidence/sqlite/x86_64.load.log) · [Stock suite](../evidence/sqlite/x86_64.stock.suite.log) · [Patched suite](../evidence/sqlite/x86_64.patched.suite.log) · [Prior JNI suites](../evidence/prior-x86_64/sqlite/release-suite-summary.txt) |
| [arm](../evidence/sqlite/arm.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.34 / 2.34 | yes | [Both eager loads passed](../evidence/sqlite/arm.load.log) · [Both JNI smoke runs passed](../evidence/sqlite/arm.jni-smoke.log) |
| [armv6](../evidence/sqlite/armv6.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.28 / 2.28 | yes | [Both eager loads passed](../evidence/sqlite/armv6.load.log) · [Both JNI smoke runs passed](../evidence/sqlite/armv6.jni-smoke.log) |
| [armv7](../evidence/sqlite/armv7.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.28 / 2.28 | yes | [Both eager loads passed](../evidence/sqlite/armv7.load.log) · [Both JNI smoke runs passed](../evidence/sqlite/armv7.jni-smoke.log) |
| [aarch64](../evidence/sqlite/aarch64.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.17 / 2.17 | yes | [Both eager loads passed](../evidence/sqlite/aarch64.load.log) · [Both JNI smoke runs passed](../evidence/sqlite/aarch64.jni-smoke.log) |
| [ppc64](../evidence/sqlite/ppc64.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.34 / 2.34 | yes | [Both eager loads passed](../evidence/sqlite/ppc64.load.log) · [Both JNI smoke runs passed](../evidence/sqlite/ppc64.jni-smoke.log) |
| [riscv64](../evidence/sqlite/riscv64.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | 2.34 / 2.34 | yes | [Both eager loads passed](../evidence/sqlite/riscv64.load.log) · [Both JNI smoke runs passed](../evidence/sqlite/riscv64.jni-smoke.log) |
| [musl-x86](../evidence/sqlite/musl-x86.patched.elf.txt) | yes/yes | yes/yes | yes/yes | yes/yes | none / none | yes | [Both eager loads passed](../evidence/sqlite/musl-x86.load.log) |
| [musl-x86_64](../evidence/sqlite/musl-x86_64.patched.elf.txt) | yes/yes | yes/yes | yes/yes | yes/yes | none / none | yes | [Both eager loads passed](../evidence/sqlite/musl-x86_64.load.log) · [Both JNI smoke runs passed](../evidence/sqlite/musl-x86_64.jni-smoke.log) |
| [musl-aarch64](../evidence/sqlite/musl-aarch64.patched.elf.txt) | yes/no | yes/no | yes/yes | yes/yes | none / none | yes | [Both eager loads passed](../evidence/sqlite/musl-aarch64.load.log) · [JNI smoke gap](../evidence/sqlite/musl-aarch64.jni-smoke.log) |
| [android-arm](../evidence/sqlite/android-arm.patched.elf.txt) | yes/yes | yes/yes | yes/yes | yes/yes | none / none | yes | Android runtime unavailable |
| [android-aarch64](../evidence/sqlite/android-aarch64.patched.elf.txt) | yes/yes | yes/yes | yes/yes | yes/yes | none / none | yes | Android runtime unavailable |
| [android-x86](../evidence/sqlite/android-x86.patched.elf.txt) | yes/yes | yes/yes | yes/yes | yes/yes | none / none | yes | Android runtime unavailable |
| [android-x86_64](../evidence/sqlite/android-x86_64.patched.elf.txt) | yes/yes | yes/yes | yes/yes | yes/yes | none / none | yes | Android runtime unavailable |

The stock build was byte-identical to the JAR for 15 completed targets. Exact member names, SHA-256 values and paired ABI checks are in the evidence table. Builder tags are recorded as named by the projects. A `:latest` tag names a mutable input, and each pulled image was inspected for its resolved digest. [ELF data](../evidence/elf-matrix.tsv) · [Builder matrix](../evidence/builder-matrix.txt)

The earlier x86-64 release replay reproduced the published member byte for byte. Its patched build added full RELRO and kept the same imported and exported symbols and GLIBC version requirements. Each non-root x86-64 Maven suite reported 551 tests, with 8 skipped and zero failures or errors. Both rebuilt libraries also loaded a separate shared extension and called its SQL function on CentOS 5. [ELF and ABI](../evidence/prior-x86_64/sqlite/release-abi-comparison.txt) · [Test and load evidence](../evidence/prior-x86_64/sqlite/release-suite-summary.txt)

The Linux members in the `natives-all` and `natives-linux` classifiers match the main JAR byte for byte. [Classifier hashes](../evidence/sqlite/classifier-comparison.tsv)

I used the release source and changed only `Makefile.common` between lanes. The fork and release inputs for the native recipes also differ only in that file. [Method](../evidence/method.txt) · [Native source comparison](../evidence/sqlite/release-input-difference.txt)

The fresh x86-64 Maven suites each reported 551 tests with zero failures, zero errors and eight skipped. On x86, the full stock and patched runs both reported 551 tests, four failed pointer-cleanup assertions, three Mockito attachment errors and eight skipped. The four assertions read a Java long that the existing native pointer conversion only partly initializes on a 32-bit architecture. A separate x86 run used the extracted i386 loader and configured Mockito as a Java agent. Each lane passed all 114 tests in OSInfoTest, ExtensionTest, JSON1Test and UDFTest. [Suite counts](../evidence/suite-summary.tsv) · [Stock x86 suite](../evidence/sqlite/x86.stock.suite.log) · [Patched x86 suite](../evidence/sqlite/x86.patched.suite.log)

Both builds for all 11 targets outside Android passed eager loading. AArch64 musl used an Alpine 3.22 sysroot after the compiler image lacked a usable loader. The emulated Alpine JVM tried to re-execute its foreign launcher, so AArch64 musl has a native loader check. The 32-bit x86 musl runtime check also used the native loader. The Android stock and patched binaries are identical. [AArch64 musl load](../evidence/sqlite/musl-aarch64.load.log) · [JVM attempt](../evidence/sqlite/musl-aarch64.jni-smoke.log)

`CONTRIBUTING.md` requires Conventional Commits and asks contributors to avoid force-pushing PR branches. I found no AI submission rule or CLA in the repository guidance. [Contribution guide](https://github.com/xerial/sqlite-jdbc/blob/e9d20c3af76aabf90db2f2cab765c4b03c45c68d/CONTRIBUTING.md)

The fork branch has one unsigned follow-up commit by Dickson with no trailers. [Commit record](../evidence/sqlite/commits.txt) · [Patch](patch.diff)
