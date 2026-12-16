# Linux x64 glibc npm addon full RELRO trial

**HOLD**. All 22 main source pairs completed and gained full RELRO. A separate LMDB build reproduced a cross-ABI eager-binding failure. The evidence supports discussing the default with maintainers.

## Source builds

| Measurement | Stock | Patched |
| --- | ---: | ---: |
| Successful package builds | 22 | 22 |
| Passing suites with the rebuilt addon traced | 21 | 21 |
| Packages loading at the listed oldest runtime | 19 | 19 |
| Packages loading on Node 26.15.0 | 22 | 22 |
| Built addon files scanned | 22 | 22 |
| Built addon files with full RELRO | 0 | 22 |

22 packages planned, 22 paired builds completed and 21 paired suites passed. 33 paired files moved from partial to full RELRO. 33 matched file pairs retained the same imported symbol names and DT_NEEDED entries. I observed 1 native load failure specific to the patched builds.

| Census rank | Release source | Oldest runtime | Build | Suite | Oldest load | LTS load | RELRO |
| ---: | --- | --- | --- | --- | --- | --- | --- |
| 373 | [sharp 0.35.6](https://github.com/lovell/sharp/tree/7fc8ce09e7ec0f57555ab6dec4f47a0a85a4dea7) | 20.9.0 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 1309 | [@parcel/watcher 2.6.0](https://github.com/parcel-bundler/watcher/tree/b46c53feb075c9dfd2c87d2183eb259df384d90b) | 10.0.0 | pass / pass | pass / pass | fail / fail | pass / pass | partial / full |
| 1714 | [msgpackr-extract 3.0.7](https://github.com/kriszyp/msgpackr-extract/tree/c7ff49b038c24ac19463dc90ed4420255ede0219) | 16.20.2* | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 3129 | [@datadog/pprof 5.21.0](https://github.com/DataDog/pprof-nodejs/tree/30ff2b88d76a01e1b5d0dc9e480074f5e5733a53) | 16.0.0 | pass / pass | pass / pass | build failed / build failed | pass / pass | partial / full |
| 3186 | [better-sqlite3 13.2.0](https://github.com/WiseLibs/better-sqlite3/tree/e6f92bfec30f843d9b48f6e68dba9ab170361e7f) | 22.0.0 | pass / pass | pass / pass | fail / fail | pass / pass | partial / full |
| 3925 | [bufferutil 4.2.0](https://github.com/websockets/bufferutil/tree/d8aa572cfd1f6308dc5947c2d1227930a175c040) | 6.14.2 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 4042 | [canvas 3.2.5](https://github.com/Automattic/node-canvas/tree/bac0df616a4f55d7c6509406d2de7edefcb1eb82) | 18.12.0 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 4418 | [utf-8-validate 6.1.0](https://github.com/websockets/utf-8-validate/tree/12ffd4344cd7be946fd39e31ce4a20087033ae06) | 6.14.2 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 4725 | [lmdb 3.5.12](https://github.com/kriszyp/lmdb-js/tree/0c726b78c3119c96097d39f9deaa94ec8a3fa2e3) | 20.20.0* | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 4868 | [bcrypt 6.0.0](https://github.com/kelektiv/node.bcrypt.js/tree/17894bd434f2466a1dd1b1384c904a1aa1de9a32) | 18.0.0 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 5402 | [re2 1.27.2](https://github.com/uhop/node-re2/tree/8be449752f3a4c1a1ae8047f1f1cffbb07298b52) | 22.22.2 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 5764 | [cbor-extract 2.2.3](https://github.com/kriszyp/cbor-extract/tree/872ee4bd0bb7355c0d1d07b3f4503d9ecc545e12) | 16.20.2* | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 6267 | [@mongodb-js/zstd 7.0.1](https://github.com/mongodb-js/zstd/tree/75d7a1ca9a747fcdf6c16f42e5298f7b1d9ecc61) | 20.19.0 | pass / pass | fail / fail | pass / pass | pass / pass | partial / full |
| 6653 | [keytar 7.9.0](https://github.com/atom/node-keytar/tree/5adb540f8557801c52254e969a6c7ed9ef4d16f0) | 10.0.0* | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 6762 | [tree-sitter 0.25.1](https://github.com/tree-sitter/node-tree-sitter/tree/75a0eccfedc491e26843bd744bb6806f8a8bfff4) | 20.19.6* | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 6909 | [node-liblzma 5.1.3](https://github.com/oorabona/node-liblzma/tree/70f72c869ac67b3c7c9d36c80f8a2600f8b2dd0f) | 22.0.0 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 6938 | [argon2 0.45.2](https://github.com/ranisalt/node-argon2/tree/23b62102615421ef49618ed3307870f868a38852) | 16.17.0 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 6998 | [tree-sitter-bash 0.25.1](https://github.com/tree-sitter/tree-sitter-bash/tree/801326684a26ffc4e749bb016c50c6c30bdfa345) | 20.19.6* | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 7048 | [secp256k1 5.0.2](https://github.com/cryptocoinjs/secp256k1-node/tree/187dd49d1b4d101cac2c19ad5d184e8a709ae601) | 18.0.0 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 7903 | [sqlite3 6.0.1](https://github.com/TryGhost/node-sqlite3/tree/a7badced76a78ccd191dd740e287f8ace025003b) | 20.17.0 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 8480 | [keccak 3.0.4](https://github.com/cryptocoinjs/keccak/tree/a048e85d21b7d727ee298ba42b01ffd454222d23) | 10.0.0 | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |
| 9095 | [tree-sitter-javascript 0.25.0](https://github.com/tree-sitter/tree-sitter-javascript/tree/44c892e0be055ac465d5eeddae6d3e194424e7de) | 20.19.6* | pass / pass | pass / pass | pass / pass | pass / pass | partial / full |

Pairs read stock / patched. A dash marks a check without a result. An asterisk marks an older test runtime inferred from release CI or a native ABI floor because the package has no engines.node declaration. The exact rationale is in [cohort.json](cohort.json). ABI-bound projects have separate old-runtime source builds in the plan.

- The suite column uses project tests on Node 26.15.0. Sharp uses its upstream test-unit script. For Canvas I raised Mocha's per-test timeout after the stock registerFont case timed out. Both repeated Canvas suites passed. [Canvas stock run](logs/packages/canvas/stock-test.log) · [Repeat](logs/packages/canvas--font-retry/result.json)
- zstd passed 19 tests in both source arms. Its release-environment assertion expected glibc 2.28 and failed in both arms on glibc 2.41. [Stock suite](logs/packages/@mongodb-js__zstd/stock-test.log) · [Patched suite](logs/packages/@mongodb-js__zstd/now-test.log)
- node-liblzma's initial source suite lacked generated WASM assets. I staged the release's WASM and glue, ran the upstream inline generator, and built the workspace packages. Both repeats passed 492 core, 214 tar-xz and 64 nxz tests, with three tar-xz skips per arm. The native addon links to the system liblzma in this trial. [Workspace retry](logs/packages/node-liblzma--workspace-retry/result.json)
- Datadog pprof's Node 16.0.0 source builds failed in both arms because those V8 headers lack ProfilerId and CpuProfiler::Start and Stop. Both better-sqlite3 builds with Node 22.0.0 headers exited on SIGSEGV on that runtime. Each package passed its suite and loaded in both arms on the current LTS. [pprof old headers](logs/packages/@datadog__pprof--old-abi/result.json) · [better-sqlite3 old headers](logs/packages/better-sqlite3--old-abi/result.json)
- SQLite's LTS-header build crashed on Node 20.17.0 in both arms. Rebuilding against the 20.17.0 headers let both variants load on 20.17.0 and on the current LTS. [Original pair](logs/packages/sqlite3/result.json) · [Oldest-header pair](logs/packages/sqlite3--old-abi/result.json)
- The node-gyp suite passed 116 tests with six pending after setting IPv4-first hostname resolution inside the container. The first run recorded six loopback connection refusals. The suite's hello addon shows GNU_RELRO and BIND_NOW. [Passing suite](logs/node-gyp-test.log) · [Default DNS run](logs/diagnostics/node-gyp-test-default-dns.log) · [Hello ELF](logs/node-gyp-hello.elf.txt)

## Published binaries

I opened 37 published Linux x64 glibc addon files from 25 packages. 37 files had partial RELRO. Both modes loaded in 54 of 77 file/runtime pairs, and both failed in 21. 2 loaded lazily and failed with eager binding. These counts include deliberate cross-ABI probes. The table lists runtimes where at least one published file loaded in both modes.

| Release | Addons scanned | Node versions with a load in both modes | Suite lazy / eager |
| --- | ---: | --- | --- |
| sharp 0.35.6 | 1 | 20.9.0, 26.15.0 | — / — |
| @parcel/watcher 2.6.0 | 1 | 10.16.3, 26.15.0 | fail / fail |
| msgpackr-extract 3.0.7 | 2 | 16.20.2, 26.15.0 | pass / pass |
| @datadog/pprof 5.21.0 | 9 | 26.15.0 | — / — |
| better-sqlite3 13.2.0 | 1 | 26.15.0 | — / — |
| bufferutil 4.2.0 | 1 | 26.15.0, 6.14.2, 8.11.2 | pass / pass |
| canvas 3.2.5 | 1 | 18.12.0, 26.15.0 | pass / pass |
| utf-8-validate 6.1.0 | 1 | 26.15.0, 6.14.2, 8.11.2 | pass / pass |
| lmdb 3.5.12 | 3 | 20.20.0, 26.15.0 | — / — |
| bcrypt 6.0.0 | 1 | 18.0.0, 26.15.0 | pass / pass |
| re2 1.27.2 | 1 | 26.15.0 | pass / pass |
| koffi 3.5.0 | 1 | 20.19.6, 26.15.0 | — / — |
| cbor-extract 2.2.3 | 2 | 16.20.2, 26.15.0 | pass / pass |
| @duckdb/node-bindings 2.0.1-r.1 | 1 | 24.0.0, 26.15.0 | — / — |
| @mongodb-js/zstd 7.0.1 | 1 | 20.19.0, 26.15.0 | fail / fail |
| keytar 7.9.0 | 1 | 10.0.0, 26.15.0 | pass / pass |
| tree-sitter 0.25.1 | 1 | 26.15.0 | pass / pass |
| node-liblzma 5.1.3 | 1 | 22.0.0, 26.15.0 | — / — |
| argon2 0.45.2 | 1 | 16.17.0, 26.15.0 | pass / pass |
| tree-sitter-bash 0.25.1 | 1 | 20.19.6, 26.15.0 | pass / pass |
| secp256k1 5.0.2 | 1 | 18.0.0, 26.15.0 | pass / pass |
| @lydell/node-pty 1.2.0-beta.18 | 1 | 20.19.6, 26.15.0 | — / — |
| sqlite3 6.0.1 | 1 | 20.17.0, 26.15.0 | pass / pass |
| keccak 3.0.4 | 1 | 10.0.0, 26.15.0 | pass / pass |
| tree-sitter-javascript 0.25.0 | 1 | 20.19.6, 26.15.0 | pass / pass |

Existing upstream suites passed with the published addon traced in 15 lazy runs and 15 eager runs. The test preload applies eager binding to the addon alone on Node 26.15.0.

## Binding failures

- LMDB 3.5.12's ABI 115 fast V8 variant was rebuilt with Node 20.18.0 headers. Both links loaded on Node 20.20.0. On Node 26.15.0, the stock link opened successfully and the patched link failed on _ZN2v813CFunctionInfoC2ERKNS_9CTypeInfoEjPS2_. Forcing eager binding on the stock link reproduced the patched error. This JUMP_SLOT relocation points to the three-argument v8::CFunctionInfo constructor. Node 26 exports the overload with an additional Int64Representation argument. LMDB calls CFunction::Make when enableDirectV8 requests the fast path. [Paired fast V8 build](logs/packages/lmdb--fast-v8/result.json) · [LMDB source](https://github.com/kriszyp/lmdb-js/blob/0c726b78c3119c96097d39f9deaa94ec8a3fa2e3/src/v8-functions.cpp)
- Published LMDB ABI 115 and 127 files showed the same cross-ABI failure on Node 26.15.0. The normal package loader rejects unmatched ABI tags and selects node.napi.glibc.node on that runtime. A real LMDB write and read succeeded in both modes through the package loader. The generic source pair also loaded on both runtimes and passed its suite. [Published probes](logs/published/lmdb/result.json) · [Package loader trace](logs/diagnostics/lmdb-wrapper.log) · [Paired generic build](logs/packages/lmdb/result.json)
- Parcel watcher 2.6.0 already failed on its declared Node 10.0.0 minimum. The stock rebuild reached initialization and failed on napi_add_finalizer. The patched rebuild and stock with LD_BIND_NOW=1 failed at dlopen on napi_call_threadsafe_function. Node 10.0.0 lacks that JUMP_SLOT import. Both source builds loaded on Node 10.16.3 and 26.15.0, and each passed 143 upstream tests on the LTS. The published file showed the same load results. [Paired source data](logs/packages/@parcel__watcher/result.json) · [Published probes](logs/published/@parcel__watcher/result.json)
- The separately downloaded RE2 ABI 127 release asset matched an input string on Node 22.22.2 under both binding modes. The published-file table uses the census ABI 147 file for RE2. [ABI 127 probe](logs/diagnostics/re2-abi127.log)
- A published SQLite suite run that started lazy completed its first arm and timed out in its eager arm. Reversing the order produced passing suites in both modes. The isolated parallel-insert test timed out twice in each mode. Each mode loaded the addon successfully. [Lazy-first run](logs/diagnostics/sqlite3-lazy-first/result.json) · [Eager-first run](logs/published-suites/sqlite3/result.json) · [Parallel-insert checks](logs/diagnostics/sqlite3-parallel.log)

## Inputs and scope

- I ranked the Linux x64 glibc entries by census npm download counts. The trial patch adds linker flags to Linux loadable-module targets. [Census](https://github.com/DicksonWu654/hardening-census/blob/6a0486617d5d729539fa0f9c561cb685bfe1d11e/reports/packages-npm.csv) · [Ranked rows](inputs/npm-cohort.csv) · [Source pins](inputs/sources.json) · [Patch](patch.diff)
- Debian trixie, glibc 2.41, GCC 14.2.0, node-gyp 13.2.0 at f027e4b41890678acc0cbb652e75b9a3b48b9726, and Node 26.15.0 Lithium. Source pairs share their package dependency install. readelf -Wl checks GNU_RELRO and readelf -Wd checks BIND_NOW. Each load opens the native file in a fresh Node process. [Toolchain log](logs/bootstrap.log) · [Runtime releases](https://nodejs.org/dist/index.json)
- The published-binary screen uses the same ELF in both modes and measures loader behavior. The Node 6 and 8 probes use LD_BIND_NOW because those releases expose no dlopen flags. All Node execution took place inside Docker. [Node's default loader flags](https://github.com/nodejs/node/blob/v26.15.0/src/node_binding.h#L137)
- The source table counts Node-loadable production addons. Canvas's post-build target and better-sqlite3's SQLite test extension have their own ELF logs.
- Expo modules macros and Vercel ship executables. Koffi uses CMake. The DuckDB source build needs its pnpm workspace and a separate engine. The @lydell/node-pty release redistributes Microsoft's native source. Both are in the published-binary checks.
- The build floor was 85 GiB. The last observed available space was 127.23 GiB. [Disk checks](logs/run.log) · [Machine-readable results](results.json)
