# Opt-in native extension hardening

The geometric-mean steady-state instruction overhead is **+0.92%** across 20 packages. The corrected Python cohort measured **+0.91%** instructions and the four CET-enabled Node pairs measured **+0.97%**. The Python calculation uses 13 archived pairs and three independent reruns. Bufferutil is an unexplained wall-time outlier and is excluded from wall-time aggregates. The other three npm wall-time IQRs span zero, leaving their wall-time differences unresolved within host noise.

The experiment compares release-source rebuilds. The rebuild pairs use the same release sources and target architectures. The verifier found identical non-hardening compile options in the 14 Python pairs with full compiler logs. Their hardened link commands also picked up compile defaults from the environment, with no LTO invocation in those links. Published PyPI wheels and npm prebuilds were inspected as archive data. Their binaries were never loaded.

## Results

The table includes 16 PyPI packages and four npm addons. Python runs use CPython 3.13 and GCC 14 on manylinux 2.28 x86-64. Node runs use Node 24.20.0 and GCC 12 on Debian Bookworm. The release files, URLs, hashes and per-object markers are recorded in the registry manifest, additional npm candidates and published scan logs.

- **C** is a dynamic canary import. **F** is a checked libc import. A missing F can reflect available object sizes, optimization, or the absence of a fortifiable call.
- **R** is a GNU RELRO segment and **N** is immediate binding. Full RELRO requires both.
- **I** and **S** are linked IBT and SHSTK notes. They describe the ELF file. Runtime CET enforcement was outside the experiment.
- **X** is a non-executable GNU stack. Counts such as C 1/2 refer to ELF objects. Test cells give pass/fail counts and list skips or expected failures separately.
- Compatibility cells show explicit auditwheel repair under manylinux2014, 2.28 and 2.34, followed by the highest imported GLIBC version.

| Package | Version | Published | Baseline | Hardened | Tests B / H | Instructions | Wall overhead and median [IQR] B / H | Policies and max glibc |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| markupsafe | 3.0.4 | R X | R X | R N I S X | 79/0 (1 skip/xfail) / 79/0 (1 skip/xfail) | +1.00% | +1.85% [-14.44%, +16.16%] unresolved within host noise<br>151.67 [144.45, 173.64] / 154.43 [140.74, 174.26] ms | ✓ / ✓ / ✓ · 2.14 |
| msgpack | 1.2.4 | R X | R X | C R N I S X | 160/0 (1 skip/xfail) / 160/0 (1 skip/xfail) | +1.98% | +7.92% [-8.91%, +23.19%] unresolved within host noise<br>163.85 [138.53, 176.82] / 166.90 [138.23, 191.74] ms | ✓ / ✓ / ✓ · 2.14 |
| ujson | 6.1.0 | R X | R X | C R N I S X | 477/0 (1 skip/xfail) / 477/0 (1 skip/xfail) | +4.33% | -1.05% [-13.35%, +17.41%] unresolved within host noise<br>174.15 [163.44, 189.94] / 192.52 [160.18, 197.46] ms | ✗ / ✓ / ✓ · 2.14 |
| simplejson | 4.3.0 | R X | R X | C R N I S X | 262/0 (20 skip/xfail) / 262/0 (20 skip/xfail) | +0.57% | +2.37% [-5.82%, +13.58%] unresolved within host noise<br>180.22 [165.02, 194.72] / 178.67 [164.75, 200.82] ms | ✓ / ✓ / ✓ · 2.4 |
| regex | 2026.12.10 | R X | R X | C R N I S X | 105/0 / 105/0 | +4.93% | +2.02% [-9.77%, +7.81%] unresolved within host noise<br>139.61 [133.52, 145.64] / 140.35 [136.98, 143.04] ms | ✓ / ✓ / ✓ · 2.14 |
| multidict | 7.2.1 | R X | R X | C R N I S X | 4294/0 (175 skip/xfail) / 4294/0 (175 skip/xfail) | +0.14% | -2.54% [-7.53%, +7.57%] unresolved within host noise<br>216.74 [205.83, 240.73] / 214.81 [207.67, 238.81] ms | ✓ / ✓ / ✓ · 2.14 |
| frozenlist | 1.8.0 | R X | R X | C R N I S X | 104/0 / 104/0 | 0.00%<br>Compile argv unavailable. Visible DWARF optimization and architecture match. Archived: −0.21%. | +2.04% [-3.13%, +7.42%] unresolved within host noise<br>162.39 [153.25, 169.31] / 164.90 [157.69, 172.12] ms | ✓ / ✓ / ✓ · 2.4 |
| propcache | 0.5.4 | R X | R X | C R N I S X | 61/0 / 61/0 | -0.01%<br>Compile argv unavailable. Visible DWARF optimization and architecture match. Archived: −0.12%. | +1.63% [-10.49%, +15.51%] unresolved within host noise<br>180.42 [145.78, 198.33] / 170.92 [159.70, 190.67] ms | ✓ / ✓ / ✓ · 2.14 |
| wrapt | 2.5.2 | R X | R X | C F R N I S X | 1375/0 (43 skip/xfail) / 1375/0 (43 skip/xfail) | +0.37%<br>Independent rerun replaces the mixed launch log. | −3.27% [−11.13%, +1.53%] unresolved within host noise<br>162.46 [149.48, 164.67] / 148.72 [140.48, 159.63] ms | ✓ / ✓ / ✓ · 2.4 |
| zstandard | 0.26.0 | R X | R X | C F R N I S X | 251/0 (44 skip/xfail) / 251/0 (44 skip/xfail) | +0.07% | -6.60% [-13.47%, -4.61%]<br>130.00 [128.11, 133.10] / 119.81 [116.07, 123.53] ms | ✓ / ✓ / ✓ · 2.14 |
| lz4 | 4.4.5 | R X | R X | C R N I S X | 19804/0 / 19804/0 | +0.04% | +1.61% [+0.06%, +5.82%]<br>105.37 [100.79, 110.31] / 107.06 [102.76, 110.73] ms | ✓ / ✓ / ✓ · 2.14 |
| brotli | 1.2.1 | R X | R X | C F R N I S X | 595/0 / 595/0 | +0.06% | -0.40% [-9.70%, +7.59%] unresolved within host noise<br>141.17 [136.01, 149.00] / 143.05 [133.79, 150.24] ms | ✓ / ✓ / ✓ · 2.14 |
| xxhash | 4.1.0 | R X | R X | C R N I S X | 310/0 (5 skip/xfail) / 310/0 (5 skip/xfail) | +0.09% | +0.66% [-3.73%, +5.85%] unresolved within host noise<br>166.51 [161.94, 182.17] / 164.05 [162.97, 171.88] ms | ✓ / ✓ / ✓ · 2.14 |
| mmh3 | 5.3.2 | R X | R X | C R N I S X | 103/0 / 103/0 | 0.00% | +2.21% [-0.35%, +4.81%] unresolved within host noise<br>175.71 [169.69, 181.81] / 176.02 [173.90, 180.72] ms | ✓ / ✓ / ✓ · 2.4 |
| bitarray | 3.12.5 | R X | R X | C 2/2 F 1/2 R N I S X | 721/0 (6 skip/xfail) / 721/0 (6 skip/xfail) | 0.00% | -9.45% [-19.13%, -3.26%]<br>203.45 [191.23, 207.82] / 185.50 [159.55, 191.51] ms | ✓ / ✓ / ✓ · 2.14 |
| hiredis | 3.5.0 | R X | R X | C F R N I S X | 65/0 / 65/0 | +1.12% | +7.36% [-0.24%, +12.66%] unresolved within host noise<br>149.38 [138.15, 169.90] / 157.31 [145.01, 167.96] ms | ✓ / ✓ / ✓ · 2.17 |
| bcrypt | 6.0.0 | R X | R X | C F R N I S X | 75/0 / 75/0 | +0.81% | -0.05% [-1.15%, +0.95%] unresolved within host noise<br>148.54 [146.89, 150.21] / 148.13 [146.56, 149.56] ms | — |
| bufferutil | 4.2.0 | C R I S X | R X | C R N I S X | 8/0 / 8/0 | +0.08% | -46.60% [-53.92%, -40.70%] (unexplained outlier, excluded from wall-time aggregates)<br>181.90 [170.38, 221.32] / 98.89 [92.47, 102.46] ms | — |
| classic-level | 3.0.0 | R X | R X | C F R N I S X | 5344/0 / 5344/0 | +0.94% | +3.43% [-5.54%, +20.15%] unresolved within host noise<br>124.22 [106.68, 134.59] / 136.36 [115.23, 140.54] ms | — |
| better-sqlite3 | 13.2.0 | C F R I S X | R X | C 1/1 F 1/1 R N I S X (production addon) | 369/0 / 369/0 | +2.07% | +1.16% [-8.53%, +4.56%] unresolved within host noise<br>107.54 [103.66, 112.99] / 109.89 [100.82, 111.83] ms | — |

Geometric-mean instruction overhead across 20 paired workloads is +0.92%.

The Python suites passed **28,766** cases per mode and the Node suites passed **5,796** per mode. No selected pair showed a hardened-only failure or a FORTIFY abort. LZ4 exercised its block and frame suites. Its streaming feature is off in the release build configuration. The regex harness ran its collected tests directly and skipped the redundant unittest entrypoint. The xxhash comparison also ran its Pyright checks. Bitarray's free-threading suite is scoped to the free-threaded interpreter. The mmh3 runner restores the test helper from the exact release tag. Classic-level uses the TAP suite behind its npm test script and takes the matching vendored source from the release tarball where the Git archive omits submodules.

All **25** production and wheel ELF objects gained full RELRO and both CET notes. Canaries appeared in **20/21** Python ELFs and **4/4** production Node addons. Checked libc calls appeared in **6/21** and **3/4**, respectively. The better-sqlite3 production addon contributes one object, with each listed protection present in **1/1**. Its separate test helper also has full RELRO, NX, IBT and SHSTK. MarkupSafe had no visible canary import. An ELF can still call libc directly when the compiler lacks enough object-size information to emit a checked call. Python ELF scans · New Node ELF scans

Every hardened wheel repaired under manylinux 2.28 and 2.34. Fifteen also repaired under manylinux2014. The exception, ujson, required `CXXABI_1.3.9` in both modes and reported a minimum tag of manylinux 2.24. The checked libc imports in the selected rebuilds used GLIBC_2.3.4 and the canary imports used GLIBC_2.4. Auditwheel also checked the C++ ABI and dependency closure. Baseline ujson link and repair · Hardened ujson policy evidence

The sampling frame was the 15,000 packages in the December 1, 2026 30-day PyPI ranking snapshot. Selected Python ranks range from 30 to 963. The latest releases were resolved on December 10. PyYAML and cffi were replaced after the stock manylinux image lacked the libyaml and libffi headers. Yarl was kept as a supplemental pair with the same module-name assertion mismatch in both suites. The bufferutil and better-sqlite3 published artifacts already carried some ELF hardening and lacked immediate binding. Ranking snapshot · Published scan

The independent reruns replace wrapt's mixed launch log and provide the displayed frozenlist and propcache instruction values. The frozenlist and propcache build logs omit the full compiler argument vectors. DWARF shows matching optimization and architecture, but full compiler argument parity remains unverified for those two. Bitarray's two objects both carry a canary and one imports a checked libc function. [Independent verification](fix-VERIFY.md) · Rerun counts used for the corrections

## Prototype behavior

- manylinux honors MANYLINUX_HARDENING=1 at the entrypoint. The opt-in shares its base flags with build_utils.sh. It supplies O2 when a language flag variable is unset so FORTIFY works with backends that replace the default flags. Existing flags precede the additions. The preset probes x86 C and C++ compilers independently for CET. The manylinux2014 fixture uses GCC 10, which accepts the flag. Its final shared library still lacks CET notes. An older GCC 7 compiler rejects the flag and the feature test omits it.
- cibuildwheel honors hardening = true, CIBW_HARDENING=1 or CIBW_HARDENING_LINUX=1. It appends stack protection, FORTIFY=2 and supported x86 CET to C and C++ flags and appends RELRO/NOW to linker flags. Current setuptools uses a present CFLAGS or CXXFLAGS in place of its defaults. The prototype reads the interpreter's compile flags when a setuptools build has either unset. An early diagnostic wheel set omitted O3 and is outside the comparison.
- Node-gyp accepts GYP_DEFINES=hardening=1 on Linux. On x64 it probes the C and C++ compilers and the shared-library linker before adding `-fcf-protection=full` and `-Wl,-z,ibt,-z,shstk`. GCC 12 on Bookworm emitted CET-instrumented objects. The linked notes required explicit properties because the startup objects lacked them. The linker options also generate IBT-compatible PLT entries. Explicit linker properties are a compatibility declaration. Runtime CET enforcement and compatibility of hand-written assembly or separately linked inputs were outside the check. Feature probe · Fresh main apply check
- maturin selects Cargo's target Rust flags in src/compile.rs and uses CARGO_ENCODED_RUSTFLAGS for its additions where required. The final Rust link has no consumer for ambient LDFLAGS. On the PyO3 fixture with maturin 1.16.0, LDFLAGS=-Wl,-z,lazy yielded NOW. RUSTFLAGS with -C link-arg=-Wl,-z,lazy cleared NOW, and -C link-arg=-Wl,-z,relro,-z,now restored it. New controls · [Earlier native and Zig controls](../reports/defaults.md)

## Measurement procedure

Hardware instruction counting was denied in the container. Callgrind counts instructions in the workload loop using start and stop client requests, with three alternating-order pairs per package. Native wall time uses 15 alternating-order pairs on the same logical CPU within each pair using taskset. The loop is timed after warmup. Ujson, multidict, propcache, xxhash and better-sqlite3 use workloads from their upstream benchmark code. The other pairs use the representative operations in the benchmark drivers. Install, imports, dataset preparation and teardown are outside the timed interval. Node uses --jitless in both modes to give Callgrind a stable instruction stream. The driver checks output and native module origin. Eager-binding cost at import lies outside these steady-state measurements.

Benchmark workers used CPUs 24, 26, 28 and 30 on an AMD Ryzen 9 7950X3D. Each package's raw file records its CPU. The paired samples use a common CPU even when different packages run on different workers.

The table reports the ratio of median instruction counts and the median of paired wall-time ratios. Wall IQRs are the 25th to 75th percentiles of those ratios, with each mode's median and IQR shown below. A paired IQR that excludes zero describes a difference for that workload and build pair. These IQRs describe the observed spread and are not confidence intervals. Bufferutil's archived and independently rerun wall-time shifts had no established cause. The current row uses the CET rerun and keeps bufferutil's instructions in the headline. [Independent bufferutil controls](fix-VERIFY.md#bufferutil-wall-time) · New npm timings

The instruction geometric mean equally weights package ratios. The four new npm runs retain the native Callgrind files, each launch log, raw samples and the hashes of the measured addons. Callgrind traces · Raw benchmark data

The independent verification preserves the per-trial instruction counts and the recorded suite outcomes. [Verification report](fix-VERIFY.md) · [Recompute from the report tables](../METHODS.md#offline-replay)
