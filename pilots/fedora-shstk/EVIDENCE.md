# Fedora 45 shadow stacks and PyPI wheels

Measured on 2026-12-12. [Summary and decision](RESULT.md)

## Runtime and provenance

The host was an AMD Ryzen 9 7950X3D (Zen 4) with Linux 6.8.0-151-generic and `user_shstk` in `/proc/cpuinfo`. Docker 29.8.1 ran x86-64 containers with its default seccomp filter. The kernel reported `shstk` in marked Python under stock glibc with `glibc.cpu.hwcaps=SHSTK:glibc.cpu.x86_shstk=permissive` and under COPR with the tunable unset. Under `on`, enforcing threads also reported `shstk wrss` in `x86_Thread_features_locked`. Interpreter-only runs checked both main and worker threads. [Host](logs/host.txt) · [Docker](logs/docker-version.txt) · [Stock preflight](logs/fedora-stock-control.log)

| Container input | SHA-256 image digest or local image ID |
| --- | --- |
| `registry.fedoraproject.org/fedora:45` linux/amd64 | `b3b438b89e562a9a3a9b4fb0fc3ad011a9e251dc9d4212d4bc0f0d18ec407fc7` |
| Fedora 45 amd64 OCI manifest | `a81f2b231ea047caad32e30af553642c7d301955ba590d75dabee0278f2d13d3` |
| Fedora 45 stock runtime, local | `711c4d6f50c62fe2c01d0566efb5ee1ac9418794bc1f9202dadce566423c7a59` |
| Fedora 45 COPR runtime, local | `244a98150d0f4d86ba1dcb5b801805432008cc34793d9a9ee10752e2f5ac9def` |
| cibuildwheel 4.3.5 default `manylinux_2_28_x86_64` builder | `e0adf18521ad35192df733a6c62d35df7801957d24e0470238aacecfab2188a3` |

Fedora's change page links the `submachine/glibc-x86_64-SHSTK-Testing` COPR under **Early Testing**, followed by the `/proc` procedure in **How To Test**. The Fedora 45 x86-64 RPMs came from build **11182743**, matching Esler's reported glibc NVR. Both images had Fedora RPMs `python3.14-3.14.10-2.fc45.x86_64` and `python3.14-libs-3.14.10-2.fc45.x86_64`. The interpreter, libpython, libc, libm, and ld.so carried `IBT, SHSTK` in both images. Their file SHA-256s, build IDs and RPM changelogs are in the runtime log. [Fedora change](https://fedoraproject.org/wiki/Changes/ShadowStack#How_To_Test) · [COPR build](https://copr.fedorainfracloud.org/coprs/submachine/glibc-x86_64-SHSTK-Testing/build/11182743/) · [Runtime ELF](logs/runtimes.txt) · [Esler's facts](logs/esler-fedora45-copr-on-ubuntu-24.04-facts.txt)

| RPM NVR, x86_64 | RPM SHA-256 |
| --- | --- |
| `glibc-2.44-2.fc45` | `8d6ec366a92f423acdc112c722b6ee9f81723fbcc6d60615401a09ec7fd0b007` |
| `glibc-common-2.44-2.fc45` | `df314456af481691c0212028dfd000a51a8ee9c51a3ef2fc4e67d136ec457e5c` |
| `glibc-minimal-langpack-2.44-2.fc45` | `a33df1c38aeaec9a07a16e3a762f77242086c8ecb8c17b493d4a83f8c2c481c2` |
| `glibc-2.44.9000-99.fc45` | `f55d285b85ea06bd3f444e396310f8b8e0fa20503b1f85050451e4c9ff90ca27` |
| `glibc-common-2.44.9000-99.fc45` | `2c0b4e5d8dfda28397069874ce726e731d0296677459057e976b5422bf6a778d` |
| `glibc-minimal-langpack-2.44.9000-99.fc45` | `3703ce85ae84238677d72fd60fee6a1682432287d946d5a64299096e232882fb` |

Stock RPM hashes are from Fedora downloads matching the installed NVRs. COPR hashes are from the RPMs cached by the successful upgrade. `rpm -Kv` verified all six signatures against the respective repository keys. [Stock RPM signatures](logs/fedora-stock-rpms.log) · [COPR RPM signatures](logs/fedora-copr-setup-retry.log)

## Commands and build inputs

The pull logs show the `df -h /` check and the exact `docker pull --platform linux/amd64` invocations. The stock container installed `dnf -y install python3.14 binutils` and was captured via `docker commit`. The COPR container started from that stock image, then ran the signed COPR `dnf -y --repo="$repo" --setopt=keepcache=True upgrade` transaction for the three exact NVRs. An initial stock setup was retried after the unavailable `python3.14-pip` RPM was dropped. The first COPR attempt verified hashes but failed local-package key lookup for `@commandline`. The repo transaction installed the same RPM hashes with signature verification. [Fedora pull](logs/fedora-pull.log) · [Builder pull](logs/manylinux-pull.log) · [Stock setup](logs/fedora-stock-setup-retry.log) · [COPR transaction](logs/fedora-copr-setup-retry.log)

The download manifest records exact PyPI URLs and SHA-256s verified against release metadata. The same published artifact bytes went into both images. The runner installed by pathname with pip 26.3 using `--no-index --no-deps --no-compile --target`. Each runtime container used `--network none`, dropped all capabilities, disabled core dumps and mounted inputs read-only. [Input manifest](logs/pypi-inputs.tsv)

The msgpack pair used main commit `e3a7160bfa8b91591dd27d7b2fb1301001876360` (version 1.2.4), `make cython`, Cython 3.3.0, cibuildwheel 4.3.5, setuptools 84.2.1, Python 3.14.10, GCC 14.2.1, GNU ld 2.41-4.el8_10.1 and auditwheel 6.8.2. A local adapter ran cibuildwheel's container commands in the pinned throwaway Docker container without the Docker socket or host root mount. Its project copy, build selection, isolated build, repair and installed-wheel tests ran there. Both wheels passed 179 existing tests (1 skipped), with explicit native import. The final `IBT, SHSTK` property came from the compiled object and four marked CRT objects. The transcript includes exact compiler and linker-driver argv.  · [Build transcript](logs/msgpack-build-complete.log) · [One-file patch](logs/msgpack-cet.patch)

The msgpack commit archive SHA-256 was `abe91221f166b0313c13f73c9abc6424df01d4af7759b67769315c0857aa0d38`. [Commit archive](https://codeload.github.com/msgpack/msgpack-python/tar.gz/e3a7160bfa8b91591dd27d7b2fb1301001876360)

The NumPy first-party build used 2.5.5, meson-python 0.22.1, vendored Meson 1.12.1, Cython 3.3.1 and Ninja 1.13.2 in the same builder. C and C++ used `-fcf-protection=full` and `-Ddisable-svml=true` excluded the prebuilt SVML assembly path. `auditwheel repair` grafted OpenBLAS from scipy-openblas64 0.3.34.237.2. Its bytes matched the published graft exactly. The dependency build used upstream OpenBLAS v0.3.34 with the SciPy ILP64 symbol prefix and suffix, Haswell kernels, C LAPACK and `-fcf-protection=full`. The DSO had the property before its SONAME was adjusted. Auditwheel 6.8.2 with patchelf 0.19.3 repaired the same raw NumPy wheel with the new OpenBLAS in a Fedora 45 Bubblewrap container. This variant targets the host's CPU and this workload. [NumPy build](logs/numpy-build-complete.log) · [OpenBLAS build commands](logs/openblas-build-retry.log) · [OpenBLAS ELF](logs/openblas-source-elf.log) · [Dependency repair](logs/numpy-export-bwrap-repair.log)

## How rows were measured

Each row ran `/usr/bin/python3.14 -IS` in a fresh process. A second Python thread announced readiness and waited until the operation ended. BLAS and OpenMP thread counts were limited to one. The probe recorded each task's `x86_Thread_features` and `x86_Thread_features_locked` at startup, before native import, after import and after the operation or Python exception. Executable mappings were read at the same points and their files were hashed. A signal leaves the last flushed snapshot. The original raw rows recorded the exact tunable, argv, wheel filename and hash, mapped paths and hashes, exception, signal, and stderr. This archive has the aggregate matrix, control comparisons and command logs. The original drivers and per-process JSONL are unavailable.

The published cases ran in Docker. Shared-host I/O stalled later Docker launches. The rebuilt cases ran in throwaway Bubblewrap containers on the same kernel, using a tmpfs root hydrated from the stock Docker export. The timed export ended in the locale tree. The runtime binaries and Python standard library extracted before that point. For the COPR runtime, the fallback applied the three signature-verified RPM payloads and refreshed the loader cache. Python, libpython, libc, libm and ld.so hashes matched the respective Docker runtimes, as did all mapped system files common to both sets of runs.  · [Stock runtime hashes](logs/stock-export-rebuilt-command.log) · [COPR runtime hashes and signatures](logs/copr-export-allrebuilds-command.log) · [Mapped-system-file comparison](logs/checked-system-mappings.tsv)

Msgpack ran a native pack/unpack round trip, MarkupSafe escaped HTML via `_speedups`, and greenlet switched to a new greenlet. NumPy multiplied two 192×192 double matrices and solved the resulting linear system. The direct control loaded the wheel's grafted OpenBLAS DSO and called its exported ILP64 `scipy_cblas_dgemm64_` for a 64×64 multiply, checking both endpoints.

`unset` removes `GLIBC_TUNABLES` from the child environment. Literal `off`, `permissive`, and `on` set only `glibc.cpu.x86_shstk`. The Esler lane prepends `glibc.cpu.hwcaps=SHSTK` to those explicit modes. Stock literal permissive started without `shstk`, so those rows are invalid. The Esler lane supplies valid stock permissive rows. COPR started with SHSTK in both permissive lanes and at its default. [Esler's post](https://discuss.python.org/t/108354/21) · [Esler's methods](https://github.com/hexproofdev/python-shadow-stacks#shadow-stacks-and-python-extensions-shstk)

## Results

**308 fresh processes** across the two runtimes, including interpreter-only checks and direct OpenBLAS controls. The **22** stock literal permissive rows were invalid. The other **286** rows had the expected startup state for their mode and recorded a workload result, exception or signal. [Full result matrix](logs/matrix.md) · [Recorded-run checks](logs/run-verification.tsv)

The entries below show one thread / two threads. `Off` means successful with SHSTK off throughout. `Drop` means successful after SHSTK switched off at import. `Keep` means successful with SHSTK still on. `Refuse` means the loader raised the SHSTK error and existing threads retained their protection. `SEGV` means native import completed with SHSTK on and the workload was killed by SIGSEGV.

| Wheel | Stock unset | Stock off | Stock permissive +hwcaps | Stock on +hwcaps | COPR unset | COPR off | COPR permissive | COPR on |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| msgpack 1.2.4 PyPI | Off / Off | Off / Off | Drop / Refuse | Keep / Keep | Drop / Refuse | Off / Off | Drop / Refuse | Keep / Keep |
| msgpack 1.2.4 matched rebuild | Off / Off | Off / Off | Drop / Refuse | Keep / Keep | Drop / Refuse | Off / Off | Drop / Refuse | Keep / Keep |
| msgpack 1.2.4 CET | Off / Off | Off / Off | Keep / Keep | Keep / Keep | Keep / Keep | Off / Off | Keep / Keep | Keep / Keep |
| MarkupSafe 3.0.4 PyPI | Off / Off | Off / Off | Drop / Refuse | Keep / Keep | Drop / Refuse | Off / Off | Drop / Refuse | Keep / Keep |
| greenlet 3.5.6 PyPI | Off / Off | Off / Off | Drop / Refuse | SEGV / SEGV | Drop / Refuse | Off / Off | Drop / Refuse | SEGV / SEGV |
| NumPy 2.5.5 PyPI | Off / Off | Off / Off | Drop / Refuse | Keep / Keep | Drop / Refuse | Off / Off | Drop / Refuse | Keep / Keep |
| NumPy 2.5.5 first-party CET | Off / Off | Off / Off | Drop / Refuse | Keep / Keep | Drop / Refuse | Off / Off | Drop / Refuse | Keep / Keep |
| NumPy 2.5.5 first-party and OpenBLAS CET | Off / Off | Off / Off | Keep / Keep | Keep / Keep | Keep / Keep | Off / Off | Keep / Keep | Keep / Keep |

Stock literal `on` also started off and all its workflows completed. The COPR results agreed between literal and Esler explicit settings. The direct OpenBLAS call matched the corresponding NumPy row, with `OSError` for a refused direct load and `ImportError` for NumPy. Published msgpack, MarkupSafe and greenlet matched all 48 corresponding Esler exit and enforcement outcomes across the two runtimes. [Esler stock rows](logs/esler-fedora45-stock-on-ubuntu-24.04-results.tsv) · [Esler COPR rows](logs/esler-fedora45-copr-on-ubuntu-24.04-results.tsv) · [Control comparison](logs/esler-control-verification.tsv)

| Binary | Final ELF evidence |
| --- | --- |
| Published and matched stock `_cmsgpack` | No GNU property or `endbr64` at `PyInit__cmsgpack`. |
| CET `_cmsgpack` | `x86 feature: IBT, SHSTK` and `endbr64` at `PyInit__cmsgpack`. The tags, GLIBC_2.14 symbol ceiling and two `DT_NEEDED` entries match the stock pair. |
| Published NumPy `_multiarray_umath` | No GNU property. `DT_NEEDED` requests `libscipy_openblas64_-4b78795a.so`. |
| First-party CET NumPy `_multiarray_umath` | `IBT, SHSTK` and `endbr64` at `PyInit__multiarray_umath`. Original OpenBLAS graft SHA-256 `ad494a874a8241624183202c0313c67605d648c3b3d6807d899bd6b350347472`. |
| Rebuilt OpenBLAS graft `libscipy_openblas64_-dd505591.so` | `IBT, SHSTK` and `endbr64` at `scipy_cblas_dgemm64_`. Graft SHA-256 `3105542348c7d21583316ea8e7ce1803f4bd2da660c6a5f2ef7e442455b3698b`. |

[All eight wheel SHA-256s](artifacts/SHA256SUMS) · [Per-member SHA-256s, readelf and objdump](logs/wheel-elf.txt) · [Stock OpenBLAS control command](logs/stock-export-dependency-command.log)

## Cost

The CET msgpack wheel added 651 bytes (+0.14%) over the paired build, 466,416 vs. 465,765 bytes. The unpacked extension added 4,512 bytes (+0.29%), 1,552,624 vs. 1,548,112 bytes. The OpenBLAS dependency build took 208.89 s wall time in the shared host's build environment. The Haswell/C LAPACK variant and the portable published DSO use different kernels and LAPACK builds, so their file sizes and workload times do not isolate CET overhead.

The msgpack microbenchmark took 40 interleaved samples per cell, pinned to CPU 0, after one warm-up per cell. Each process imported the native extension from a cold interpreter with warm filesystem caches and timed 40,000 round trips. The probe confirmed enforcement for each `on` row. The archive contains the benchmark command and aggregate timings. These shared-host measurements had overlapping interquartile ranges and do not resolve a precise performance delta.

| Artifact | Tunable | Import median (IQR), µs | Round trip median (IQR), ns |
| --- | --- | ---: | ---: |
| Matched stock | off | 3567.60 (3210.06–4133.01) | 1424.49 (1286.68–1625.55) |
| CET | off | 3529.09 (3229.31–4087.98) | 1474.66 (1264.20–1694.65) |
| Matched stock | on | 3693.70 (3255.84–4167.12) | 1657.36 (1484.12–1889.71) |
| CET | on | 3655.08 (3350.90–4105.55) | 1605.24 (1441.42–1751.95) |

[Benchmark command](logs/msgpack-benchmark-command.log)

## Cleanup

All pulls and builds passed a disk check before launch. Shared-host free space briefly reached 89.0 GiB during runtime and cleanup work, after the final build. The scratch directory is empty and the final eight wheels passed `sha256sum -c`. Docker removed the Fedora base and stock images and untagged the COPR image. At the final check, three pilot containers had PID 0 and were stuck in Docker's `removing` state after repeated removal attempts. The manylinux image remained referenced by those build containers and two containers outside this pilot. Free space was 110 GiB.
