# NuGet native hardening census

Popularity snapshot 2026-12-11T03:49:01+00:00.

The NuGet v3 Search API supplied cumulative package-level totalDownloads and the latest listed stable version. Search returned 4,000 unfiltered rows at offsets 0, 1,000, 2,000 and 3,000. Download-sorted Gallery pages 191–265 supplied additional IDs, and exact package-ID queries returned their counts and stable versions. The merged IDs were deduplicated case-insensitively and sorted by totalDownloads. The first 5,000 formed the frame. Search and Gallery indexes can drift between requests. The resulting frame approximates the global top 5,000. Weights are lifetime package downloads across all versions and platforms.

The flat-container ZIP directory was read with HTTP byte ranges. The screen matched native asset directories including runtimes/<RID>/native, shared-library suffixes and Windows native package or architecture paths. Candidate archives were downloaded and inspected by magic, including members beyond the matching paths. CLR PE images were excluded. Coverage is strongest for standard runtime layouts and shared-library suffixes. Unconventional extensionless payloads and native Windows-only DLLs under managed paths can escape the ZIP-directory screen.

Project publishers build and package native assets, sometimes by repackaging publisher-built dependencies such as SQLite or librdkafka. NuGet distributes the nupkg. Package restore and the .NET SDK select runtime-identifier assets for deployment. The runtime or package loader resolves those assets for P/Invoke or native hosting. The nuspec can provide a repository URL and commit. It generally gives little evidence about the toolchain or release worker that produced any individual library.

[NuGet Search API](https://learn.microsoft.com/en-us/nuget/api/search-query-service-resource) · [Native assets in NuGet packages](https://learn.microsoft.com/en-us/nuget/create-packages/native-files-in-net-packages) · [NuGet.org Gallery](https://www.nuget.org/packages?sortby=totalDownloads-desc)

## Sample and platform coverage

- Ranked 5,206 package IDs and selected 5,000 / 5,206 for screening.
- Logged 5,000 / 5,000 selected packages, including 0 / 5,000 with errors (0 failed operations).
- Directory screening avoided 4,668 / 5,000 full downloads.
- Successful probes fetched 52,005,833 bytes by range. The screened-out archives total 10,043,338,283 bytes.
- Completed 332 / 5,000 full nupkg inspections.
- Retained 307 / 332 downloaded archives with native binaries, including 156 / 307 with ELF.
- Found native binaries in 307 / 5,000 packages and ELF in 156 / 5,000.
- Found headline ELF in 111 / 156 packages with ELF. The headline includes 312 distinct ELF per package.
- The scanner recorded 34 / 4,546 binary parse errors.
  Parse errors by format mach_o 26 / 34 (76.5%), elf 8 / 34 (23.5%).
  - ValueError: cannot parse Mach-O in 26 / 34 parse errors.
  - AttributeError: 'Section' object has no attribute 'iter_notes' in 6 / 34 parse errors.
  - ValueError: ELF segment PT_GNU_RELRO extends past end of file in 2 / 34 parse errors.
- Publisher metadata supplied repository URLs for 233 / 307 retained archives and explicit build hints for 0 / 307.
- Registry digests verified for 307 / 307 retained archives. The manifest records local SHA-256 for every retained archive.

The headline includes ELF64 x86-64 executables and shared objects with explicit glibc dependency, interpreter, symbol-version or target evidence. Musl, other operating systems, unresolved libc, other architectures, PE, Mach-O and debug companions are tabulated separately. The platform table counts archive member occurrences.

| Platform | Count |
|---|---:|
| pe | 2,567 / 4,546 (56.5%) |
| mach_o | 747 / 4,546 (16.4%) |
| x86-64 Linux glibc | 329 / 4,546 (7.2%) |
| aarch64 Linux glibc | 232 / 4,546 (5.1%) |
| x86-64 other OS/libc | 144 / 4,546 (3.2%) |
| x86-64 Linux musl | 113 / 4,546 (2.5%) |
| aarch64 Linux musl | 87 / 4,546 (1.9%) |
| EM_ARM Linux glibc | 83 / 4,546 (1.8%) |
| aarch64 other OS/libc | 37 / 4,546 (0.8%) |
| EM_ARM other OS/libc | 32 / 4,546 (0.7%) |
| EM_ARM Linux musl | 29 / 4,546 (0.6%) |
| x86 other OS/libc | 28 / 4,546 (0.6%) |
| aarch64 libc unresolved | 16 / 4,546 (0.4%) |
| x86-64 libc unresolved | 16 / 4,546 (0.4%) |
| x86 Linux glibc | 12 / 4,546 (0.3%) |
| EM_PPC64 Linux glibc | 12 / 4,546 (0.3%) |
| elf debug companion | 11 / 4,546 (0.2%) |
| ELF parse error | 8 / 4,546 (0.2%) |
| EM_RISCV Linux musl | 7 / 4,546 (0.2%) |
| EM_RISCV Linux glibc | 7 / 4,546 (0.2%) |
| EM_S390 Linux glibc | 6 / 4,546 (0.1%) |
| mach_o debug companion | 5 / 4,546 (0.1%) |
| EM_MIPS Linux glibc | 4 / 4,546 (0.1%) |
| EM_S390 Linux musl | 4 / 4,546 (0.1%) |
| EM_LOONGARCH Linux glibc | 3 / 4,546 (0.1%) |
| EM_LOONGARCH Linux musl | 3 / 4,546 (0.1%) |
| ELF REL | 2 / 4,546 (0.0%) |
| x86 Linux musl | 1 / 4,546 (0.0%) |
| EM_ARM libc unresolved | 1 / 4,546 (0.0%) |

## x86-64 Linux glibc hardening

Each package contributes once. Canary, BIND_NOW, NX and CET require the property on every distinct headline binary in the package. RELRO uses the weakest observed category. FORTIFY uses the weakest applicable category and assigns n.a. when all headline binaries lack both checked and fortifiable imports. Binary weights deduplicate identical bytes within a package. Popularity weights count each package once and use the popularity proxy above. FORTIFY and canary are symbol-based signals. CET uses ELF GNU property notes.

| Protection | Packages | Popularity weight | Distinct ELF per package |
|---|---:|---:|---:|
| Canary | 64 / 111 (57.7%) | 3,070,277,198 / 4,824,763,510 (63.6%) | 153 / 312 (49.0%) |
| FORTIFY fortified | 0 / 111 (0.0%) | 0 / 4,824,763,510 (0.0%) | 0 / 312 (0.0%) |
| FORTIFY partial | 32 / 111 (28.8%) | 1,108,525,630 / 4,824,763,510 (23.0%) | 54 / 312 (17.3%) |
| FORTIFY unfortified | 75 / 111 (67.6%) | 3,649,022,313 / 4,824,763,510 (75.6%) | 211 / 312 (67.6%) |
| FORTIFY n.a. | 4 / 111 (3.6%) | 67,215,567 / 4,824,763,510 (1.4%) | 47 / 312 (15.1%) |
| RELRO full | 23 / 111 (20.7%) | 1,099,483,759 / 4,824,763,510 (22.8%) | 99 / 312 (31.7%) |
| RELRO partial | 83 / 111 (74.8%) | 3,615,297,101 / 4,824,763,510 (74.9%) | 208 / 312 (66.7%) |
| RELRO none | 5 / 111 (4.5%) | 109,982,650 / 4,824,763,510 (2.3%) | 5 / 312 (1.6%) |
| BIND_NOW | 23 / 111 (20.7%) | 1,099,483,759 / 4,824,763,510 (22.8%) | 99 / 312 (31.7%) |
| NX | 111 / 111 (100.0%) | 4,824,763,510 / 4,824,763,510 (100.0%) | 312 / 312 (100.0%) |
| CET IBT | 14 / 111 (12.6%) | 488,705,542 / 4,824,763,510 (10.1%) | 30 / 312 (9.6%) |
| CET SHSTK | 14 / 111 (12.6%) | 488,705,542 / 4,824,763,510 (10.1%) | 30 / 312 (9.6%) |

## Compiler signatures and language

Compiler families come from .comment strings. Co-occurring signatures can reflect linked objects compiled with different toolchains. Language is the scanner's inference from symbols, dependencies, comments and build metadata markers in the ELF. Both tables use distinct headline ELF per package.

| Compiler signatures | Count |
|---|---:|
| GCC | 187 / 312 (59.9%) |
| Clang/LLVM + GCC | 107 / 312 (34.3%) |
| No .comment | 6 / 312 (1.9%) |
| GCC + Rust | 5 / 312 (1.6%) |
| Clang/LLVM | 4 / 312 (1.3%) |
| Clang/LLVM + GCC + Rust | 2 / 312 (0.6%) |
| Unclassified .comment | 1 / 312 (0.3%) |

| Most frequent verbatim .comment signatures | Distinct ELF per package |
|---|---:|
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-10) | 100 / 312 (32.1%) |
| GCC: (Ubuntu 7.5.0-3ubuntu1~18.04) 7.5.0 | 52 / 312 (16.7%) |
| clang version 22.1.8 | 44 / 312 (14.1%) |
| Linker: LLD 22.1.8 | 43 / 312 (13.8%) |
| GCC: (Ubuntu 5.4.0-6ubuntu1~16.04.12) 5.4.0 20160609 | 22 / 312 (7.1%) |
| Linker: LLD 16.0.6 | 19 / 312 (6.1%) |
| clang version 16.0.6 | 19 / 312 (6.1%) |
| GCC: (GNU) 4.8.5 20150623 (Red Hat 4.8.5-44) | 15 / 312 (4.8%) |
| GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11) | 14 / 312 (4.5%) |
| GCC: (Ubuntu 11.4.0-1ubuntu1~22.04.3) 11.4.0 | 12 / 312 (3.8%) |
| GCC: (GNU) 10.2.1 20210130 (Red Hat 10.2.1-11) | 8 / 312 (2.6%) |
| GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-28) | 8 / 312 (2.6%) |
| GCC: (Debian 10.2.1-6) 10.2.1 20210110 | 8 / 312 (2.6%) |
| Linker: LLD 20.1.8 | 7 / 312 (2.2%) |
| GCC: (Debian 8.3.0-6) 8.3.0 | 7 / 312 (2.2%) |

| Language evidence | Count |
|---|---:|
| c_cpp | 304 / 312 (97.4%) |
| rust | 7 / 312 (2.2%) |
| unknown | 1 / 312 (0.3%) |

## Fresh-download readelf spot checks

10 / 10 fresh downloads matched both SHA-256 and all seven scanner fields.
Checks span packages and prioritize new protection outcomes. The JSONL preserves the member path and readelf excerpts.

| Package | ELF member | Canary | FORTIFY | RELRO | NOW | NX | IBT | SHSTK | Match |
|---|---|---|---|---|---|---|---|---|---|
| Grpc.Tools | `tools/linux_x64/grpc_csharp_plugin` | yes | unfortified | partial | no | yes | no | no | yes |
| Microsoft.ML.OnnxRuntime.Gpu.Linux | `runtimes/linux-x64/native/libonnxruntime_providers_tensorrt.so` | yes | partial | full | yes | yes | yes | yes | yes |
| Gee.External.Capstone | `runtimes/linux-x64/native/libcapstone.so` | no | unfortified | none | no | yes | no | no | yes |
| Snowflake.Data | `runtimes/linux-x64/native/libsf_mini_core.so` | no | n.a. | full | yes | yes | no | no | yes |
| SQLitePCLRaw.lib.e_sqlite3 | `runtimes/linux-x64/native/libe_sqlite3.so` | yes | partial | partial | no | yes | yes | yes | yes |
| MongoDB.Libmongocrypt | `content/libmongocrypt.so` | yes | partial | partial | no | yes | no | no | yes |
| Grpc.Core | `runtimes/linux-x64/native/libgrpc_csharp_ext.x64.so` | yes | unfortified | partial | no | yes | no | no | yes |
| librdkafka.redist | `runtimes/linux-x64/native/centos8-librdkafka.so` | no | unfortified | partial | no | yes | no | no | yes |
| Microsoft.NETCore.App.Runtime.linux-x64 | `runtimes/linux-x64/native/libSystem.Net.Security.Native.so` | yes | unfortified | full | yes | yes | no | no | yes |
| Microsoft.Azure.Cosmos | `runtimes/linux-x64/native/libQueryPlanInterop.so` | no | unfortified | partial | no | yes | no | no | yes |

## Reproduce

Run from the pipeline directory with the existing Python 3.12 environment.

```sh
export TMPDIR="$(pwd -P)/../data/tmp"
nice -n 10 .venv/bin/python3 -I eco/jvm_dotnet.py nuget run --retry-errors
nice -n 10 .venv/bin/python3 -I eco/jvm_dotnet_report.py nuget --spot-check
```
