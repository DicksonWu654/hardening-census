# Binary hardening scanner

`pipeline/scan.py` reads regular files under an extracted artifact. It identifies ELF from its magic, PE from the DOS and PE signatures, and thin or universal Mach-O from its magic. A big-endian fat Mach-O has the same magic as a Java class, so the scanner also checks the slice count. The scanner skips symlinks and special files. It opens files for reading and never invokes their loaders, entry points, scripts, or imports.

From `pipeline/` with Python 3.12 and the project venv:

```sh
export TMPDIR="$(pwd -P)/../data/tmp"
uv venv --python /usr/bin/python3.12 .venv
uv pip install --python .venv/bin/python -r requirements.txt
nice -n 10 .venv/bin/python -I scan.py --ecosystem pypi --package NAME \
  --version VERSION --artifact FILENAME --root EXTRACTED_DIR \
  --out-elf ../data/results/elf.jsonl \
  --out-libs ../data/results/bundled_libs.jsonl
```

Both outputs use an exclusive advisory lock while appending JSON lines. The binary output retains the historical `--out-elf` name and includes all three formats. A recognized binary with a parser exception gets a row with `parse_error` and any fields already decoded. Scanning continues after per-file errors. A file that cannot be opened or read emits an I/O diagnostic. Consumers should exclude rows with `parse_error` from protection rates.

## Common binary fields

| Field | Meaning |
|---|---|
| `ecosystem`, `package`, `version`, `artifact` | Identity supplied by the caller. |
| `path` | POSIX path relative to the scan root. |
| `sha256`, `size` | Whole-file hash and byte count. |
| `format`, `is_elf`, `is_pe`, `is_macho` | Format from magic bytes. `format` is `elf`, `pe`, or `mach_o`. |
| `machine` | ELF `e_machine`, PE COFF machine name, or Mach-O CPU type. Universal Mach-O uses `universal` with the individual CPU types in `slices`. |
| `parse_error` | Null on successful parsing, otherwise a short exception detail. Unknown boolean and numeric fields in failed rows are null. |

## ELF fields

| Field | Computation and limits |
|---|---|
| `elf_type` | ELF header type without the `ET_` prefix. Typical values are `DYN`, `EXEC`, and `REL`. |
| `is_shared_object`, `pie` | An `EXEC` has false PIE. A `DYN` is a PIE executable if it has `DF_1_PIE`, `DT_DEBUG`, or an interpreter with neither a SONAME nor a defined `__so_start`. Other `DYN` files are shared objects. PIE is null for shared objects and other non-executables. An unconventional static PIE or dual-use DSO can be ambiguous. |
| `soname`, `needed`, `rpath`, `runpath` | Dynamic tags `DT_SONAME`, `DT_NEEDED`, `DT_RPATH`, and `DT_RUNPATH`. `needed` preserves order. The path fields preserve literal strings, including variables such as `$ORIGIN`. |
| `language`, `language_evidence` | `rust` uses `.rustc`, rustc comments, or Rust panic, allocation, and mangled core/std symbols. `go` uses Go build info magic, sections, or runtime symbols. `zig` uses Zig comments or known startup and panic symbols. `fortran` uses runtime dependencies, runtime symbols, or compiler comments. C++ ABI symbols and dependencies indicate `c_cpp`. Compiler comments and Python C API symbols serve as fallback C/C++ evidence when stronger indicators are absent. `mixed` means several language indicators matched. `unknown` means there was insufficient evidence. The evidence array records the matched sections, comments, dependencies, and representative symbols. Linker stubs and runtimes can contribute evidence. Stripped symbols, fully inlined code, and missing compiler sections can hide a language. |
| `compiler_comments`, `gcc_switches` | All nonempty NUL-delimited strings in `.comment` and `.GCC.command.line`, respectively. A producer string can come from just one input object. Recorded GCC switches cover only objects built with switch recording enabled. |
| `canary` | The static or dynamic symbol table imports or defines `__stack_chk_fail`, `__stack_chk_guard`, or `__stack_chk_fail_local`. An enabled compiler option may leave no marker if no function needs protection. A runtime definition can survive even when other functions lack canaries. Stripping can hide local or statically linked implementations. |
| `fortify_chk_imports`, `fortify_other_imports` | Sorted unique undefined dynamic function names ending in `_chk`, plus a separate list for the glibc `__open*_2` and `__mq_open_2` wrappers. A matching suffix can belong to an unrelated function. |
| `fortifiable_imports`, `fortify_status` | Sorted unique undefined dynamic functions matching the plain-name list. Wrapped and plain imports together mean `partial`. Wrapped only means `fortified`. Plain only means `unfortified`. Neither means `not_applicable`. The status measures import evidence. A correctly fortified build can still import plain calls for operations proven safe or whose object size is unknown. Builtins may inline checks or the whole call. Static linkage and other libc implementations can hide checked calls. |
| `bind_now`, `relro` | Immediate binding is `DT_BIND_NOW`, `DF_BIND_NOW`, or `DF_1_NOW`. RELRO is `none` without `PT_GNU_RELRO`, `partial` with the segment, and `full` with the segment and immediate binding. A static image with no PLT relocations can have partial status by this rule. |
| `nx`, `execstack` | `nx` requires a present `PT_GNU_STACK` with no executable flag. `execstack` requires an explicit executable flag on a stack header. Both are false when the header is missing. These fields describe the requested stack permissions. |
| `cet_ibt`, `cet_shstk` | Bits 0 and 1 of `GNU_PROPERTY_X86_FEATURE_1_AND` in the GNU property note. A sectionless ELF can expose the note through `PT_NOTE`. Bits are false when absent or inapplicable. ENDBR instructions can exist with no advertised IBT. Loader and CPU support determine runtime enforcement. |
| `glibcxx_assertions_hint`, `libcpp_hardening_hint` | C++ assertion and hardening symbol markers. The former searches for `__glibcxx_assert_fail` or `__replacement_assert`. The latter searches for `__libcpp_verbose_abort`, `__libcpp_assertion_handler`, or `__libcpp_hardening`. An ordinary abort path can share the marker. Inlining, absent eligible calls, and symbol stripping can hide the markers. |
| `stack_clash`, `auto_var_init` | Always `not_detectable`. |
| `stripped` | No `SHT_SYMTAB`. Separate debug files, debug-section removal, and partial symbol stripping can differ from this classification. |
| `function_count`, `text_size` | Count of `STT_FUNC` entries across static and dynamic symbol tables, including undefined entries and duplicates across tables. Sectionless dynamic symbols are recovered when available. `text_size` is the `.text` size in bytes, or null when missing. Neither field measures unique functions or total executable bytes. |

The plain-name FORTIFY list includes the requested entries and the additional glibc variants found in `debug/Versions`, the linked version maps, and the libc manual. `getlogin_r` and `ptsname_r` are in the login version map. `fdelt` corresponds to a wrapper used by fd-set macros. `select` and `pselect` are retained as requested reporting candidates even though glibc has no direct checked variants. Their use can raise the reported unfortified or partial count. [glibc 2.42 debug versions](https://github.com/bminor/glibc/blob/glibc-2.42/debug/Versions) · [Login versions](https://github.com/bminor/glibc/blob/glibc-2.42/login/Versions) · [Linux versions](https://github.com/bminor/glibc/blob/glibc-2.42/sysdeps/unix/sysv/linux/Versions) · [Fortification manual](https://github.com/bminor/glibc/blob/glibc-2.42/manual/maint.texi)

## PE fields

| Field | Computation and limits |
|---|---|
| `dynamic_base`, `high_entropy_va`, `nx_compat` | The dynamic base, high entropy VA, and NX compatibility bits in `DllCharacteristics`. Runtime ASLR also depends on relocations and loader policy. |
| `guard_cf` | `GuardFlags` has `CF_INSTRUMENTED` in the load config. Coverage of individual calls requires instruction-level analysis. |
| `gs_cookie` | The load config points at a `SecurityCookie`. A cookie can exist with incomplete function coverage. |
| `safeseh`, `seh`, `no_seh` | On x86, SafeSEH requires a nonzero handler table and count in the load config. `safeseh` is null on other architectures. `no_seh` is the DLL flag and `seh` is its inverse. An allowed handler is different from a verified table entry. |
| `cet_compat` | The CET bit in the extended DLL characteristics debug entry (type 20). This is image metadata. |

## Mach-O fields

| Field | Computation and limits |
|---|---|
| `canary`, `fortify_chk_imports` | Imported `___stack_chk_fail` and sorted unique imported names ending in `_chk`. Inlined checks and local implementations can escape the import scan. |
| `pie` | Header `MH_PIE` flag. DYLIB and bundle images typically omit it. |
| `arm64e`, `pointer_auth` | ARM64 subtype 2 after masking capability bits. The subtype identifies the arm64e ABI. Plain arm64 may still use pointer-authentication instructions. |
| `code_signature` | Presence of `LC_CODE_SIGNATURE`. Ad hoc signatures count. Signature validity and identity are outside this scan. |
| `slices` | One entry per slice. Top-level booleans require all slices to advertise the flag. The top-level checked import list is the union. |

## Bundled libraries

Each row has the artifact identity, path and SHA-256 of the containing binary, `lib`, `lib_version`, `evidence`, and `confidence`. Handled families include zlib and zlib-ng, libpng, libjpeg and libjpeg-turbo, libwebp and SharpYUV, libtiff, OpenSSL/libcrypto/libssl, BoringSSL, Expat, SQLite, libxml2, libxslt, FreeType, HarfBuzz, libcurl, libarchive, bzip2, xz/liblzma, zstd, LZ4, Brotli, libffi, OpenBLAS, GMP, libyaml, PCRE and PCRE2, libuv, and ICU.

- `soname` identifies libraries from ELF SONAME, Mach-O install name, or PE export name. `filename` recognizes common library names and auditwheel hash suffixes. Only selected library families use recognizable release-style suffixes for versions. ABI-only suffixes are left unknown.
- `version_string` comes from targeted patterns in data sections or a read-only load-segment fallback. Examples include zlib copyright banners, libpng versions, dated OpenSSL banners, Expat versions, and a SQLite release string near its source ID. A recognizable compiled BoringSSL source path can identify BoringSSL without a version.
- `symbol` uses defined library-specific symbols. Known version objects support libxml2, libxslt, GMP, and SQLite. On x86-64, a few version accessors recover literal strings or packed version numbers from specific instruction layouts. FreeType version macros can be recovered from a recognized constructor layout. The scanner reads these instructions as bytes.
- `high` covers known version symbols, a recognized SONAME, or a matching version string backed by binary identity or strong symbol evidence. `medium` covers distinctive symbols or version strings alone. `low` covers filename-only attribution. A missing or ambiguous version is null. A static copy is attributed to the containing executable or extension.
- Dynamic dependencies alone produce no detection. For example, the Pillow controls contain references and compatibility text for host `libz.so.1`, with no bundled zlib-ng binary detected. Headers, status strings, versioned dependencies, library forks, and stale build strings can still confuse attribution. Removed symbols, renamed APIs, stripped read-only strings, and unrecognized compiler layouts reduce sensitivity. A detected version identifies a reported source version and cannot establish which backports are present.

The scan also leaves runtime enforcement, per-function coverage, general CFI and bounds checking, instruction-level pointer authentication, sanitizer coverage, exploitability, and the state of transitive system libraries outside scope.

## Verification

Verification ran against the provided workspace on Ubuntu 24.04.4 LTS. The host identifies itself as `server`. The Ubuntu inputs were 200 byte copies of regular x86-64 `ET_EXEC` or `ET_DYN` files from `/usr/lib/x86_64-linux-gnu`. Selection deduplicated inodes, took up to 20 files with an interpreter or executable header, and filled the remainder from other `ET_DYN` files. It sorted relative paths by SHA-256 within each group. The executable mix was 18 PIE, one non-PIE, and one PAM DSO with its own diagnostic entry point.

The wheels were the current non-yanked manylinux x86-64 PyPI releases compatible with CPython 3.12 on 2026-12-10. The selection preferred a CPython 3.12 or newest compatible abi3 tag and the lowest glibc floor within that tag. Downloads went directly to `files.pythonhosted.org`, matched PyPI JSON SHA-256 digests, and were extracted as data. The scans and comparison used network-disabled `bwrap` with a fresh environment and read-only parser/input mounts.

The venv setup used exact-version wheels with SHA-256 digests checked against PyPI metadata. The offline installation and parser runs used a separate namespace with no network, no inherited credentials, and no home mount. The parser runs exposed the workspace, system runtime, and explicit output paths. [SEAL developer-targeted intrusion guidance](https://frameworks.securityalliance.org/devsecops/developer-targeted-intrusions/overview/)

### Ubuntu controls

| Field | Count and rate |
|---|---:|
| Canary evidence | 170/200 (85%) |
| FORTIFY fortified / partial / unfortified / N/A | 18 / 92 / 20 / 70 (9% / 46% / 10% / 35%) |
| Any FORTIFY wrapper | 110/200 (55%) |
| Any plain fortifiable import | 112/200 (56%) |
| RELRO full / partial / none | 152 / 48 / 0 (76% / 24% / 0%) |
| Immediate binding | 152/200 (76%) |
| NX stack / executable stack | 200 / 0 (100% / 0%) |
| PIE among executables | 18/19 (94.7%) |
| CET IBT / SHSTK | 196 / 196 (98% each) |
| RPATH / RUNPATH | 0 / 5 (0% / 2.5%) |
| libstdc++ assertion / libc++ hardening marker | 0 / 0 |
| Stripped | 197/200 (98.5%) |
| Compiler comments / GCC switches | 3 / 0 (1.5% / 0%) |
| SONAME / dependency list present | 110 / 199 (55% / 99.5%) |
| Nonzero FUNC count / .text present | 199 / 200 (99.5% / 100%) |
| C/C++ / Rust / unknown | 14 / 1 / 185 (7% / 0.5% / 92.5%) |
| Parse errors | 0 |

### Wheels

FORTIFY counts are ordered **fortified / partial / unfortified / N/A**. RELRO counts are ordered **full / partial / none**. CET counts are ordered **IBT / SHSTK**. Every wheel ELF had NX, and all were DSOs with PIE inapplicable.

| Wheel | ELF | Canary | FORTIFY | RELRO | CET | Languages | Bundled libraries |
|---|---:|---:|---|---|---|---|---|
| numpy 2.5.5 | 20 | 0 (0%) | 0/0/17/3 | 0/20/0 | 0/0 | 19 C/C++, 1 Fortran | OpenBLAS 0.3.34.237.2 |
| Pillow 13.0.0 | 26 | 1 (3.8%) | 0/1/21/4 | 2/24/0 | 1/1 | 25 C/C++, 1 unknown | Brotli 1.2.0 (2 files), bzip2 1.0.8, FreeType 2.14.3, HarfBuzz 14.5.0, JPEG Turbo 3.2.0, xz 5.8.4, libpng 1.6.58, SharpYUV 0.4.2 (2 files), libtiff 4.7.2, libwebp 1.6.0 (3 files), zstd 1.5.7 |
| lxml 6.2.1 | 7 | 0 (0%) | 0/0/7/0 | 0/7/0 | 0/0 | 7 C/C++ | libxml2 2.14.6 and zlib 1.4 in both etree and objectify, libxslt 1.1.43 in etree |
| cryptography 51.0.1 | 1 | 0 (0%) | 0/0/1/0 | 1/0/0 | 0/0 | 1 Rust | OpenSSL 4.1.1 |
| psycopg2-binary 2.9.13 | 16 | 10 (62.5%) | 0/10/6/0 | 1/15/0 | 0/0 | 7 C/C++, 9 unknown | OpenSSL 3.5.8 in libcrypto, OpenSSL release unknown in libssl, PCRE 8.32 |
| grpcio 1.86.0 | 1 | 1 (100%) | 0/0/1/0 | 0/1/0 | 0/0 | 1 C/C++ | BoringSSL release unknown and zlib 1.3.2 |
| orjson 3.13.0 | 1 | 0 (0%) | 0/0/1/0 | 1/0/0 | 0/0 | 1 Rust | None detected |
| PyYAML 6.0.4 | 1 | 0 (0%) | 0/0/1/0 | 0/1/0 | 0/0 | 1 C/C++ | libyaml 0.2.6 |
| regex 2026.12.10 | 1 | 0 (0%) | 0/0/1/0 | 0/1/0 | 0/0 | 1 C/C++ | None detected |
| SciPy 1.18.1 | 111 | 4 (3.6%) | 0/0/104/7 | 2/109/0 | 2/2 | 104 C/C++, 5 Fortran, 2 unknown | OpenBLAS 0.3.31.dev |
| **Total** | **185** | **16 (8.6%)** | **0/11/160/14** | **7/178/0** | **3/3** | **165 C/C++, 6 Fortran, 2 Rust, 12 unknown** | **29 detections** |

### Checksec.py comparison

Installed `checksec-py==0.7.5` as a verification tool and called its `ELFSecurity` API using Ubuntu's libc explicitly. The comparison driver substituted an empty module for the unused `lddwrap` import to disable its discovery path and avoid installing CLI-only dependencies. Checksec FORTIFY counts were normalized to the same four categories. PIE maps checksec's DSO and relocatable states to null.

| Field | Ubuntu | Wheels | Combined |
|---|---:|---:|---:|
| Canary | 200/200 | 185/185 | 385/385 |
| FORTIFY status | 197/200 | 185/185 | 382/385 (99.2%) |
| Any `_chk` evidence | 200/200 | 185/185 | 385/385 |
| RELRO | 200/200 | 185/185 | 385/385 |
| NX | 200/200 | 185/185 | 385/385 |
| PIE | 200/200 | 185/185 | 385/385 |

Each FORTIFY disagreement came from one Ubuntu file:

- `libbd_part.so.3.0.0` imports `open`. The scanner tracks glibc's `__open_2` wrapper and reports unfortified. Checksec builds its candidate list from `_chk` exports and reports N/A.
- `libtsan.so.2.0.0` imports checked calls and defines dynamic interceptor symbols for plain functions such as `printf`, `memcpy`, and `read`. The scanner counts only imports and reports fortified. Checksec counts both defined and undefined dynamic symbols and reports partial.
- `zsh/5.9/zsh/zselect.so` imports `select`, `__fdelt_chk`, and `__strcpy_chk`. The requested candidate list makes its status partial. Checksec sees two checked imports and no plain candidate and reports fortified. [checksec.py source](https://github.com/Wenzel/checksec.py)

### Manual version checks

| Distribution | Detections | Independent reference |
|---|---|---|
| Pillow 13.0.0 | Brotli 1.2.0 (2), bzip2 1.0.8, FreeType 2.14.3, HarfBuzz 14.5.0, JPEG Turbo 3.2.0, xz 5.8.4, libpng 1.6.58, libtiff 4.7.2, libwebp 1.6.0 (3), zstd 1.5.7 | All 13 matched the tagged wheel dependency manifest. Brotli, xz, and zstd also matched their `.libs` suffixes. [Wheel build script](https://github.com/python-pillow/Pillow/blob/13.0.0/.github/workflows/wheels-dependencies.sh) · [Dependency manifest](https://github.com/python-pillow/Pillow/blob/13.0.0/.github/dependencies.json) |
| lxml 6.2.1 | libxml2 2.14.6 (2), libxslt 1.1.43 | Three detections matched the changelog, which identifies patched library builds. [lxml changelog](https://github.com/lxml/lxml/blob/lxml-6.2.1/CHANGES.txt) |
| cryptography 51.0.1 | OpenSSL 4.1.1 | The 51.0.0 release notes identify the OpenSSL update for Linux, Windows and macOS wheels. [cryptography changelog](https://github.com/pyca/cryptography/blob/51.0.1/CHANGELOG.rst) |

### PE and Mach-O spot checks

Scanned one Windows AMD64 and one macOS ARM64 cryptography 51.0.1 extension, with zero parse errors. The Windows file declared dynamic base, high entropy VA, NX compatibility, CFG instrumentation and a security cookie. It had no CET compatibility marker. `llvm-readobj --file-headers --coff-load-config --coff-debug-directory` confirmed the header and load-config values. The macOS dylib had a canary import, three checked imports, and `LC_CODE_SIGNATURE`. It did not advertise PIE or arm64e. `llvm-objdump --macho --private-headers` confirmed the type, flag state and signature load command. Both contained the OpenSSL 4.1.1 banner.

The final ELF run reproduced 385 binary rows and 29 wheel library detections. The initial verification run wrote 385 binary rows and 33 library rows to the shared result files. The production fetch had appended rows before cleanup, so only the verification prefixes were removed. Both production suffixes were verified byte for byte under the append locks. The verification scratch directory was deleted.
