# Maven Central native hardening census

Popularity snapshot 2026-12-11T03:51:46+00:00.

Sonatype Central Search supplied name and group matches for JNI, native and Linux artifacts, plus named bindings and native-heavy families. The sample selected the 400 highest-ranked stable coordinates, named seeds, and additional JavaCPP, LWJGL and JavaFX bindings. The popularity proxy is the highest deps.dev direct-dependent count among the three latest stable versions published at least 180 days before the snapshot. For newer projects it uses up to three available stable versions. Unavailable dependent records contribute zero and are flagged in the candidate file. The maximum avoids directly summing repeat dependents, and the lag gives versions time to accumulate usage. This proxy measures recorded dependency relationships. The candidate frame oversamples names and groups associated with native code, and the weights describe this frame.

Versions come from the Central version metadata. The stable release is preferred and alpha, beta, RC, milestone and other recognized prerelease labels are excluded. The ordinary jar and Linux x86-64 classifier jars were streamed from Central, along with generic native classifiers and supplementary platform jars. Early coordinates used an expanded platform classifier list. Later coordinates sampled Linux aarch64, Windows and macOS classifiers below 24 MB. Archive members were identified by format header. Jars with ELF enter the ELF sample. PE- and Mach-O-only jars are labeled supplementary. Dependency-only jars and POMs can deliver natives through another coordinate. Their dependents are attributed to the coordinate that declares the dependency in deps.dev.

Project publishers supply the JNI libraries and executables when they publish jars. A build can compile native sources in a publisher release job or bundle a native dependency prepared by another project. Central distributes the published jars. Maven and Gradle resolve the artifact and classifier. Java loaders commonly extract the library and load it from a filesystem path. The POM can identify a source repository or declare build plugins. These declarations describe the build configuration and give limited evidence about any particular embedded library.

[Sonatype Central Search](https://central.sonatype.com/solrsearch/select) · [deps.dev API](https://docs.deps.dev/api/v3alpha/) · [Maven repository layout](https://maven.apache.org/repository/layout.html)

## Sample and platform coverage

- Ranked 1,452 package IDs and selected 503 / 1,452 for screening.
- Logged 503 / 503 selected packages, including 0 / 503 with errors (0 failed operations).
- Inspected 1,345 / 1,345 ordinary and classifier jars identified in matching release directories.
- Applied the expanded supplementary classifier list to 168 / 503 selected coordinates.
- Omitted 363 / 1,708 jars under the supplementary classifier policy.
- The proxy recorded at least one direct dependent for 457 / 503 selected coordinates.
- Retained 901 / 1,345 downloaded archives with native binaries, including 494 / 901 with ELF.
- Found native binaries in 253 / 503 packages and ELF in 236 / 503.
- Found headline ELF in 228 / 236 packages with ELF. The headline includes 1,456 distinct ELF per package.
- The scanner recorded 3 / 6,031 binary parse errors.
  Parse errors by format elf 2 / 3 (66.7%), mach_o 1 / 3 (33.3%).
  - ELFError: SHT_SYMTAB section points at section 0 of type SHT_NULL, expected SHT_STRTAB in 2 / 3 parse errors.
  - ValueError: cannot parse Mach-O in 1 / 3 parse errors.
- Publisher metadata supplied repository URLs for 900 / 901 retained archives and explicit build hints for 433 / 901.
- Registry digests verified for 901 / 901 retained archives. The manifest records local SHA-256 for every retained archive.

The headline includes ELF64 x86-64 executables and shared objects with explicit glibc dependency, interpreter, symbol-version or target evidence. Musl, other operating systems, unresolved libc, other architectures, PE, Mach-O and debug companions are tabulated separately. The platform table counts archive member occurrences.

| Platform | Count |
|---|---:|
| x86-64 Linux glibc | 1,502 / 6,031 (24.9%) |
| pe | 1,447 / 6,031 (24.0%) |
| mach_o | 1,308 / 6,031 (21.7%) |
| aarch64 Linux glibc | 466 / 6,031 (7.7%) |
| x86-64 other OS/libc | 263 / 6,031 (4.4%) |
| aarch64 other OS/libc | 224 / 6,031 (3.7%) |
| EM_ARM Linux glibc | 139 / 6,031 (2.3%) |
| x86 Linux glibc | 134 / 6,031 (2.2%) |
| EM_PPC64 Linux glibc | 120 / 6,031 (2.0%) |
| ELF REL | 95 / 6,031 (1.6%) |
| x86 other OS/libc | 90 / 6,031 (1.5%) |
| EM_ARM other OS/libc | 76 / 6,031 (1.3%) |
| EM_RISCV Linux glibc | 31 / 6,031 (0.5%) |
| x86-64 libc unresolved | 27 / 6,031 (0.4%) |
| aarch64 libc unresolved | 21 / 6,031 (0.3%) |
| EM_ARM libc unresolved | 14 / 6,031 (0.2%) |
| x86-64 Linux musl | 12 / 6,031 (0.2%) |
| aarch64 Linux musl | 10 / 6,031 (0.2%) |
| EM_S390 Linux glibc | 9 / 6,031 (0.1%) |
| EM_MIPS Linux glibc | 7 / 6,031 (0.1%) |
| x86 Linux musl | 6 / 6,031 (0.1%) |
| EM_LOONGARCH Linux glibc | 5 / 6,031 (0.1%) |
| EM_SPARCV9 other OS/libc | 4 / 6,031 (0.1%) |
| EM_SPARC32PLUS other OS/libc | 3 / 6,031 (0.0%) |
| EM_PPC64 Linux musl | 3 / 6,031 (0.0%) |
| EM_PPC Linux glibc | 2 / 6,031 (0.0%) |
| EM_PPC64 libc unresolved | 2 / 6,031 (0.0%) |
| EM_RISCV libc unresolved | 2 / 6,031 (0.0%) |
| EM_RISCV Linux musl | 2 / 6,031 (0.0%) |
| EM_S390 Linux musl | 2 / 6,031 (0.0%) |
| EM_ARM Linux musl | 2 / 6,031 (0.0%) |
| ELF parse error | 2 / 6,031 (0.0%) |
| EM_SPARCV9 Linux glibc | 1 / 6,031 (0.0%) |

## x86-64 Linux glibc hardening

Each package contributes once. Canary, BIND_NOW, NX and CET require the property on every distinct headline binary in the package. RELRO uses the weakest observed category. FORTIFY uses the weakest applicable category and assigns n.a. when all headline binaries lack both checked and fortifiable imports. Binary weights deduplicate identical bytes within a package. Popularity weights count each package once and use the popularity proxy above. FORTIFY and canary are symbol-based signals. CET uses ELF GNU property notes.

| Protection | Packages | Popularity weight | Distinct ELF per package |
|---|---:|---:|---:|
| Canary | 82 / 228 (36.0%) | 1,054 / 4,575 (23.0%) | 869 / 1,456 (59.7%) |
| FORTIFY fortified | 1 / 228 (0.4%) | 4 / 4,575 (0.1%) | 15 / 1,456 (1.0%) |
| FORTIFY partial | 51 / 228 (22.4%) | 651 / 4,575 (14.2%) | 526 / 1,456 (36.1%) |
| FORTIFY unfortified | 169 / 228 (74.1%) | 3,856 / 4,575 (84.3%) | 790 / 1,456 (54.3%) |
| FORTIFY n.a. | 7 / 228 (3.1%) | 64 / 4,575 (1.4%) | 125 / 1,456 (8.6%) |
| RELRO full | 10 / 228 (4.4%) | 475 / 4,575 (10.4%) | 98 / 1,456 (6.7%) |
| RELRO partial | 193 / 228 (84.6%) | 2,977 / 4,575 (65.1%) | 1,291 / 1,456 (88.7%) |
| RELRO none | 25 / 228 (11.0%) | 1,123 / 4,575 (24.5%) | 67 / 1,456 (4.6%) |
| BIND_NOW | 10 / 228 (4.4%) | 475 / 4,575 (10.4%) | 98 / 1,456 (6.7%) |
| NX | 227 / 228 (99.6%) | 4,573 / 4,575 (100.0%) | 1,455 / 1,456 (99.9%) |
| CET IBT | 33 / 228 (14.5%) | 192 / 4,575 (4.2%) | 683 / 1,456 (46.9%) |
| CET SHSTK | 33 / 228 (14.5%) | 192 / 4,575 (4.2%) | 691 / 1,456 (47.5%) |

## Compiler signatures and language

Compiler families come from .comment strings. Co-occurring signatures can reflect linked objects compiled with different toolchains. Language is the scanner's inference from symbols, dependencies, comments and build metadata markers in the ELF. Both tables use distinct headline ELF per package.

| Compiler signatures | Count |
|---|---:|
| GCC | 1,334 / 1,456 (91.6%) |
| No .comment | 87 / 1,456 (6.0%) |
| GCC + Intel | 12 / 1,456 (0.8%) |
| Clang/LLVM + GCC | 8 / 1,456 (0.5%) |
| Intel | 6 / 1,456 (0.4%) |
| Clang/LLVM | 4 / 1,456 (0.3%) |
| GCC + Rust | 3 / 1,456 (0.2%) |
| Clang/LLVM + GCC + Rust | 2 / 1,456 (0.1%) |

| Most frequent verbatim .comment signatures | Distinct ELF per package |
|---|---:|
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0 | 533 / 1,456 (36.6%) |
| GCC: (GNU) 4.4.7 20120313 (Red Hat 4.4.7-23) | 217 / 1,456 (14.9%) |
| GCC: (GNU) 6.3.1 20170216 (Red Hat 6.3.1-3) | 210 / 1,456 (14.4%) |
| GCC: (GNU) 9.3.1 20200408 (Red Hat 9.3.1-2) | 109 / 1,456 (7.5%) |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-10) | 100 / 1,456 (6.9%) |
| GCC: (Ubuntu 12.3.0-1ubuntu1~22.04.3) 12.3.0 | 64 / 1,456 (4.4%) |
| GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0 | 52 / 1,456 (3.6%) |
| GCC: (GNU) 15.2.1 20260123 (Red Hat 15.2.1-7) | 42 / 1,456 (2.9%) |
| GCC: (GNU) 14.2.0 | 24 / 1,456 (1.6%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-44) | 21 / 1,456 (1.4%) |
| GCC: (GNU) 11.2.1 20220127 (Red Hat 11.2.1-9) | 20 / 1,456 (1.4%) |
| GCC: (Debian 12.2.0-14+deb12u1) 12.2.0 | 20 / 1,456 (1.4%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-28) | 16 / 1,456 (1.1%) |
| GCC: (GNU) 4.1.2 20080704 (Red Hat 4.1.2-54) | 15 / 1,456 (1.0%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.2) 11.4.0 | 15 / 1,456 (1.0%) |

| Language evidence | Count |
|---|---:|
| c_cpp | 1,385 / 1,456 (95.1%) |
| unknown | 52 / 1,456 (3.6%) |
| fortran | 12 / 1,456 (0.8%) |
| mixed | 6 / 1,456 (0.4%) |
| rust | 1 / 1,456 (0.1%) |

## Fresh-download readelf spot checks

10 / 10 fresh downloads matched both SHA-256 and all seven scanner fields.
Checks span packages and prioritize new protection outcomes. The JSONL preserves the member path and readelf excerpts.

| Package | ELF member | Canary | FORTIFY | RELRO | NOW | NX | IBT | SHSTK | Match |
|---|---|---|---|---|---|---|---|---|---|
| io.grpc:grpc-netty-shaded | `META-INF/native/libio_grpc_netty_shaded_netty_tcnative_linux_x86_64.so` | yes | unfortified | partial | no | yes | no | no | yes |
| com.microsoft.onnxruntime:onnxruntime | `ai/onnxruntime/native/linux-x64/libonnxruntime4j_jni.so` | yes | partial | full | yes | yes | yes | yes | yes |
| net.jpountz.lz4:lz4 | `linux/amd64/liblz4-java.so` | no | unfortified | none | no | yes | no | no | yes |
| org.lwjgl:lwjgl-opengl | `linux/x64/org/lwjgl/opengl/liblwjgl_opengl.so` | no | n.a. | partial | no | yes | no | no | yes |
| org.bytedeco:ffmpeg | `org/bytedeco/ffmpeg/linux-x86_64-gpl/libva-drm.so.2` | yes | fortified | partial | no | yes | yes | yes | yes |
| net.linlan.tools:rapidocr-onnx-linux-x86_64 | `lib/libRapidOcr.so` | yes | partial | partial | no | no | no | no | yes |
| com.github.luben:zstd-jni | `linux/amd64/libzstd-jni-1.6.0-1.so` | no | unfortified | full | yes | yes | no | no | yes |
| org.conscrypt:conscrypt-openjdk-uber | `META-INF/native/libconscrypt_openjdk_jni-linux-x86_64.so` | yes | partial | partial | no | yes | no | no | yes |
| org.eclipse.platform:org.eclipse.swt.gtk.linux.x86_64 | `libswt-glx-gtk-4975r23.so` | no | unfortified | partial | no | yes | no | no | yes |
| net.java.dev.jna:jna | `com/sun/jna/linux-x86-64/libjnidispatch.so` | no | unfortified | none | no | yes | no | no | yes |

## Reproduce

Run from the pipeline directory with the existing Python 3.12 environment.

```sh
export TMPDIR="$(pwd -P)/../data/tmp"
nice -n 10 .venv/bin/python3 -I eco/jvm_dotnet.py maven run --retry-errors
nice -n 10 .venv/bin/python3 -I eco/jvm_dotnet_report.py maven --spot-check
```
