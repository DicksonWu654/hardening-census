# msgpack-python manylinux x86-64 release-wheel pilot

## Inputs and toolchain

| Input | Version or immutable reference |
| --- | --- |
| msgpack-python `main` | `e3a7160bfa8b91591dd27d7b2fb1301001876360` |
| Published source tag `v1.2.4` | `a284599c6e2ddb71459f3457a846022d3774ac30` |
| Local Cython and cibuildwheel launcher | `python:3.14-bookworm@sha256:79db614891363dab29381bf6fd091cad93450a35e6dc2305465e327d7796bb0d`, Python 3.14.11, GNU Make 4.3 |
| cibuildwheel | 4.3.5, wheel SHA-256 `2297362cb7a0a12cd681788197811e1f3d700bd31f6decaab051837c90d4e3ba` |
| Build image selected by cibuildwheel | `quay.io/pypa/manylinux_2_28_x86_64@sha256:e0adf18521ad35192df733a6c62d35df7801957d24e0470238aacecfab2188a3`, image revision 2026.10.26-1 |
| Oldest-tag runtime | `quay.io/pypa/manylinux2014_x86_64@sha256:296069bc05d85275248f168f6e3b34ba8aa06181b67e40cd7447c64d56d3a851`, CentOS 7, glibc RPM `2.17-326.el7_9.3.x86_64` |
| Cython | 3.3.0 |
| Setuptools | 78.1.1 on the Cython runner per `requirements.txt`, 84.2.1 in the isolated wheel builds |
| Build and repair | `build` 1.6.1, GCC 14.2.1 20250110 (Red Hat 14.2.1-11), GNU ld 2.41-4.el8_10.1, auditwheel 6.8.2, glibc 2.28 |
| Runtime verification tools | Docker 29.8.1, Ubuntu build of GNU readelf and objdump 2.42, pytest 9.2.0 |
| Generated C | SHA-256 `a83a27e86ef21d84a58fe31061b5ceacfffdd4dc68bf972a304856ff6bc02f77` |

Source workflow, action, dependency and release references. [wheel.yml](https://github.com/msgpack/msgpack-python/blob/e3a7160bfa8b91591dd27d7b2fb1301001876360/.github/workflows/wheel.yml) · [cibuildwheel v4.3.5](https://github.com/pypa/cibuildwheel/tree/v4.3.5) · [PyPI msgpack 1.2.4 record](https://pypi.org/pypi/msgpack/1.2.4/json)

[Source and tool hashes](logs/msgpack-evidence/source-tool-sha256.txt) · [Build image pulls](logs/msgpack-evidence/pull-build-images.log) · [Runtime image pull](logs/msgpack-evidence/pull-runtime-image.log) · [Oldest runtime versions](logs/msgpack-evidence/oldest-runtime-image.log) · [Cython output](logs/msgpack-evidence/cython.log) · [Cython 3.15 cross-check](logs/msgpack-evidence/cython315-cross-check.log)

## Build commands and controls

The original helper scripts and generated JSONL indexes are unavailable in this archive. The build and runtime transcripts preserve the captured commands, and the ELF dumps and timing tables preserve the measured outputs.

The workflow uses `pip install -r requirements.txt` then `make cython`, which ran once for the shared input to all variants. The Docker runner substitutes for the hosted GitHub job, with the same cibuildwheel version, default Linux build frontend and pinned image, and the same `pytest {package}/test` step after checking the installed extension. The build adds diagnostics and container isolation. The launcher's cache uses a writable container-local directory. Only the launcher has the Docker socket. Cibuildwheel's wheel-building containers have no host-root mount and no Docker socket. All package execution occurred in disposable containers, with no network during the glibc 2.17 runtime runs.

```sh
git ls-remote https://github.com/msgpack/msgpack-python.git refs/heads/main
git ls-remote https://github.com/msgpack/msgpack-python.git 'refs/tags/v1.2.4*' 'refs/tags/1.2.4*'
curl -fsSL --retry 2 https://codeload.github.com/msgpack/msgpack-python/tar.gz/e3a7160bfa8b91591dd27d7b2fb1301001876360 -o tmp/msgpack-source.tar.gz
tar --no-same-owner -xzf tmp/msgpack-source.tar.gz --strip-components=1 -C tmp/source
curl -fsSL --retry 2 https://pypi.org/pypi/msgpack/1.2.4/json -o tmp/pypi-msgpack-1.2.4.json
curl -fsSL --retry 2 https://files.pythonhosted.org/packages/39/8f/bf975b5d2111e4954a0f8567fc6b60bab22c8766dd4fa509af1334c91a4f/msgpack-1.2.4-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl -o artifacts/published/msgpack-1.2.4-cp314-cp314-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl
curl -fsSL --retry 2 https://files.pythonhosted.org/packages/c9/ad/ebdaf81b0f29b86906a6c4ad0253796204853111fdd3a1d041d7b1bf92d0/cibuildwheel-4.3.5-py3-none-any.whl -o tmp/cibuildwheel-4.3.5-py3-none-any.whl
docker image inspect --format '{{.Id}}' python:3.14-bookworm > tmp/runner-id
```

The build selector starts at `cp314-manylinux_x86_64`. The remaining selection comes from cibuildwheel's `--print-build-identifiers` with the workflow's `CIBW_SKIP='cp38-* cp39-* cp310-win_arm64'`. It includes the two free-threaded targets. Stock, stack-only, NOW-only and combined use byte-identical inputs apart from `setup.py`. Cython generation, wheel repair and isolated setuptools resolution use the workflow's entry points. Regenerating with CPython 3.15.2 produced byte-identical C, verified with `cmp`. The separate CET comparison adds `-fcf-protection=full` only in the compile arguments. No linker option requested a GNU property.

[Build identifiers](logs/msgpack-evidence/identifiers.log) · [Matrix completion log](logs/msgpack-evidence/matrix-status.log) · [Source tree differences](logs/msgpack-evidence/source-tree-diffs.txt) · [Stack-only diff](logs/msgpack-evidence/setup-stack.diff) · [NOW-only diff](logs/msgpack-evidence/setup-now.diff) · [Combined diff](logs/msgpack-evidence/setup-combined.diff) · [CET diff](logs/msgpack-evidence/setup-cet.diff)

The build logs show the GCC driver argv that setuptools used to compile and link `msgpack._cmsgpack`. On CPython 3.14 those commands have this form, with the run-specific include path and the relevant variant flags shown in the logs. `-O3` appears in the actual compile line. The interpreter's configured `CFLAGS_NODIST` and `LDFLAGS_NODIST` apply when building the interpreter, so their hardening flags did not carry over into the stock extension command.

```sh
gcc -pthread -fno-strict-overflow -Wsign-compare -DNDEBUG -g -O3 -Wall -fPIC -I. -I/tmp/build-env-b4_bc8aa/include -I/opt/_internal/cpython-3.14.10/include/python3.14 -c msgpack/_cmsgpack.c -o build/temp.linux-x86_64-cpython-314/msgpack/_cmsgpack.o
gcc -pthread -shared build/temp.linux-x86_64-cpython-314/msgpack/_cmsgpack.o -o build/lib.linux-x86_64-cpython-314/msgpack/_cmsgpack.cpython-314-x86_64-linux-gnu.so
```

Replaying the captured compile flags in preprocessor mode gave `__OPTIMIZE__=1` and `__USE_FORTIFY_LEVEL=0` in all five CPython 3.14 builds. `__SSP_STRONG__=3` appeared on stack-only, combined and CET, and `__CET__=3` on the CET variant. GCC `-###` recorded expanded collect2 commands. [Compiler macro and linker probes](logs/msgpack-evidence/compiler-probes.log)

[Stock CPython 3.14 build argv and suite log](logs/msgpack-evidence/build-cp314-stock.log) · [Stack-only build log](logs/msgpack-evidence/build-cp314-stack.log) · [NOW-only build log](logs/msgpack-evidence/build-cp314-now.log) · [Combined build log](logs/msgpack-evidence/build-cp314-combined.log) · [CET build log](logs/msgpack-evidence/build-cp314-cet.log)

## Runner recovery

The CPython 3.14 variants were built, repaired and tested with the normal Docker backend. The shared Docker daemon stalled during the CET test file copy and follow-on requests to start containers. The CET suite completed after the pending exec returned. The repaired CET wheel had already been copied and checked when the daemon's archive endpoint responded. The normal Docker launch of the remaining matrix stalled before cibuildwheel started. Its runner was replaced with an isolated Bubblewrap 0.9.0 runner using the same pinned manylinux filesystem.  · [CET build and suite](logs/msgpack-evidence/build-cp314-cet.log)

The recovery launcher runs the installed cibuildwheel 4.3.5 code with an alternate implementation of its Linux container start and file-copy operations. The rest of cibuildwheel invokes the normal package copy, isolated build frontend, auditwheel repair, wheel install, pytest and final copy logic. The launcher's Python is Ubuntu CPython 3.12.3. The wheel jobs use the corresponding interpreter builds from the release image. The replacement verifies the OCI manifest and each image layer and extracts them into private tmpfs. The chrooted build shell drops capabilities and uses an offline wheelhouse with recorded package hashes. The image includes all requested interpreters. The replacement checks they already exist instead of requesting installs. The seccomp filter denies socket syscalls, and no Docker socket is exposed to the build. The available space guard checks the host filesystem before each sandbox launch and each package build. [Recorded Bubblewrap launch and stock build](logs/msgpack-evidence/rootfs-matrix-stock.log) · [Extracted image provenance](logs/msgpack-evidence/export-build-image.log) · [Offline wheel hashes](logs/msgpack-evidence/build-dependency-hashes.txt)

[Remaining stock](logs/msgpack-evidence/rootfs-matrix-stock.log) · [Remaining stack-only](logs/msgpack-evidence/rootfs-matrix-stack.log) · [Remaining NOW-only](logs/msgpack-evidence/rootfs-matrix-now.log) · [Remaining combined](logs/msgpack-evidence/rootfs-matrix-combined.log)

## Published baseline

The published CPython 3.14 wheel matched the expected PyPI SHA-256 `5d65b791ce4283e02b6267742ad540899155e1b32887b9cbdda47f38f5a076b5`. Its tags, GLIBC version set (`2.2.5`, `2.14`), `DT_NEEDED` entries (`libpthread.so.0`, `libc.so.6`), lack of canary and NOW, GNU_RELRO segment and four `endbr64` instructions matched rebuilt stock. Their wheel and ELF hashes differ. One of four packaged Python files differs. Main's `fallback.py` adds a negative-length check. The two wheels name the same setuptools generator and GCC version.

The published wheel passed its tag's suite on actual glibc 2.17 with **160 passed, 1 skipped**. It loaded its native extension and made a 51-byte message round trip. Running main's newer suite against the published wheel gave **9 failed, 170 passed, 1 skipped**. The paired hardening analysis uses a same-source stock rebuild. [Published ELF](logs/msgpack-evidence/elf/published-cp314.txt) · [Rebuilt stock ELF](logs/msgpack-evidence/elf/stock-cp314.txt) · [Published release-tag suite](logs/msgpack-evidence/runtime-published-release-suite.log) · [Published wheel with current-main suite](logs/msgpack-evidence/runtime-published.log)

## ELF inspection and runtime checks

The inspector checks wheel ZIP CRCs and the extension's size and SHA-256 against `RECORD`. It parses wheel tags and uses `readelf -W -h -l -d -n -V -S -p .comment`, `readelf -W -r`, `objdump -T` and `objdump -d` on the extracted ELF. Runtime smoke checks install each wheel without dependencies on the interpreter for its ABI, import `msgpack._cmsgpack`, verify the package API selects that extension, compare the loaded module's SHA-256 with the wheel member, and exercise pack/unpack. Each smoke check records actual mapped glibc and libpthread paths.

[Raw readelf and objdump evidence](logs/msgpack-evidence/elf) · [Oldest-glibc full suite for stock and combined](logs/msgpack-evidence/runtime-cp314-suite.log) · [Oldest-glibc results for 33 rebuilt wheels](logs/msgpack-evidence/runtime-all-wheels.log)

## Performance method

The benchmark runs CPython 3.14.10 on glibc 2.17 in one container with CPU affinity. Each of 30 stock/combined pairs uses fresh processes, with order balanced and shuffled. The import timer surrounds `import msgpack` and the explicit native import, with package identity verified afterward. The filesystem cache is warm. Subprocess wall time includes startup and exit. A second measurement times 3,000 pack/unpack round trips after a 200-iteration warm-up in each of 30 fresh processes per variant. The payload contains 32 structured records with floats, bytes, booleans, nested arrays and nulls. The script reports median, interquartile interval and extrema, and records process CPU times alongside wall times to show scheduler effects.

[Docker benchmark command and raw samples](logs/msgpack-evidence/benchmark.log) · [Isolated image-root benchmark](logs/msgpack-evidence/runtime-rootfs.log)

| CPython 3.14 metric, 30 per variant | Stock median [Q1, Q3], min–max | Combined median [Q1, Q3], min–max | Change in medians |
| --- | --- | --- | --- |
| Import wall time (ms) | 3.663 [3.532, 3.778], 3.287–4.017 | 3.643 [3.535, 3.707], 3.328–3.954 | −0.57% |
| Fresh subprocess wall time (ms) | 17.310 [17.000, 17.654], 16.101–20.377 | 17.167 [16.902, 17.379], 16.376–18.686 | −0.83% |
| Pack/unpack wall time (µs per round trip) | 48.512 [47.504, 49.554], 45.840–51.253 | 50.623 [49.378, 51.298], 47.177–53.493 | +4.35% |
| Pack/unpack process CPU time (µs per round trip) | 48.498 [47.488, 49.517], 45.838–51.241 | 50.619 [49.372, 51.183], 47.164–53.486 | +4.37% |

Each pack/unpack round trip handles 3,119 serialized bytes. The benchmark used logical CPU 3 of an AMD Ryzen 9 7950X3D on a heavily loaded shared host. In Docker, the paired differences had a median of +0.03% with an interquartile interval of −3.56% to +5.36% for imports, and a median of +4.35% with an interquartile interval of +2.16% to +6.66% for pack/unpack. In a second run using the same verified image root in a Bubblewrap container, import medians were 2.348 ms and 2.336 ms, and pack/unpack medians were 28.778 µs and 29.808 µs (+3.58%). The absolute timings varied with host conditions. [Docker samples](logs/msgpack-evidence/benchmark.log) · [Isolated image-root samples](logs/msgpack-evidence/runtime-rootfs.log)

## CPython 3.14 artifact comparison

| Repaired artifact | Wheel bytes | ELF bytes | GNU_RELRO | BIND_NOW / DF_1_NOW | Canary import / disassembled calls | `endbr64` | Final GNU property |
| --- | ---: | ---: | --- | --- | --- | ---: | --- |
| PyPI 1.2.4 | 465,078 | 1,545,024 | yes | no | absent / 0 | 4 | — |
| Stock | 465,765 | 1,548,112 | yes | no | absent / 0 | 4 | — |
| Stack protector | 466,651 | 1,550,408 | yes | no | GLIBC_2.4 / 45 | 4 | — |
| NOW | 465,738 | 1,546,696 | yes | yes | absent / 0 | 4 | — |
| Combined | 466,627 | 1,548,960 | yes | yes | GLIBC_2.4 / 45 | 4 | — |
| CET + combined | 467,287 | 1,553,400 | yes | yes | GLIBC_2.4 / 45 | 429 | IBT, SHSTK |

The combined wheel adds 862 bytes (+0.185%) and its extension adds 848 bytes (+0.055%) versus stock. Both NOW variants put the GOT in the GNU_RELRO segment and set `FLAGS BIND_NOW` and `FLAGS_1 NOW`. The stack-only, combined and CET builds contain 99 `%fs:0x28` references and install one more jump-slot relocation than stock. The one extra required GLIBC version on stack-protected builds is GLIBC_2.4 from `__stack_chk_fail`. CPython 3.14 requirements top out at GLIBC_2.14 and retain `manylinux2014_x86_64`, `manylinux_2_17_x86_64`, and `manylinux_2_28_x86_64`.

The toolchain’s `crti.o`, `crtbeginS.o`, `crtendS.o` and `crtn.o` all carry the IBT and SHSTK feature bits. The CET compiler option resulted in a final `.note.gnu.property` in the repaired ELF. That ELF's SHA-256 is `674c0ddab6b98ae46dcfd5f92b69d50842b7c6929271b2d6b5f3b79c7cd68e`. Its wheel SHA-256 is `54aa56d1d1d8114b0d61b85466013861c53c847fcd401500cfe542fd030dccda`. The candidate is for the separate Fedora test. [CRT notes](logs/msgpack-evidence/cet-default-crt.log) · [Repaired CET evidence](logs/msgpack-evidence/cet-early-handoff.log) · [Wheel checksums](artifacts/SHA256SUMS)

## Release matrix

The 32 production-comparison wheels and separate CET wheel passed the upstream suite with the repaired native artifact installed. Counts were identical across variants for each ABI. All 33 rebuilt wheels were installed, loaded and exercised on the CentOS 7 image's glibc 2.17. CPython 3.14 stock and combined also passed the full suite in that image. Every wheel retained the glibc 2.17 tag and max GLIBC_2.14 requirement. Setuptools was 84.2.1 throughout.

| Lane | Python | Passed | Skipped | Stock bytes | Stack-only bytes | NOW-only bytes | Combined bytes | Combined delta |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| cp310 | 3.10.22 | 179 | 1 | 461,703 | 462,804 | 461,672 | 462,804 | +0.24% |
| cp311 | 3.11.18 | 179 | 1 | 480,394 | 480,779 | 480,350 | 480,736 | +0.07% |
| cp312 | 3.12.16 | 179 | 1 | 476,204 | 477,428 | 476,165 | 477,386 | +0.25% |
| cp313 | 3.13.18 | 179 | 1 | 469,526 | 470,985 | 469,501 | 470,941 | +0.30% |
| cp314 | 3.14.10 | 179 | 1 | 465,765 | 466,651 | 465,738 | 466,627 | +0.19% |
| cp314t | 3.14.10 | 178 | 2 | 468,288 | 473,992 | 468,209 | 473,940 | +1.21% |
| cp315 | 3.15.2 | 180 | 0 | 466,911 | 467,746 | 466,920 | 467,709 | +0.17% |
| cp315t | 3.15.2 | 179 | 1 | 469,687 | 471,124 | 469,705 | 471,153 | +0.31% |

[Matrix cross-check](logs/msgpack-evidence/matrix-check.log) · [All four extended build transcripts](#runner-recovery)

## Retained artifacts

The following digests identify the original comparison wheels. The shared CET copy and the pilot copy had identical bytes. The ELF and runtime records include unpacked member digests.

| Variant | ABI lane | SHA-256 |
| --- | --- | --- |
| stock | `cp310` | `46863d08ae48baf1c06aa3f3d90e3bc0fcd3795faedbb5e510eac0ff519f3c27` |
| stock | `cp311` | `89fb7c8d8420a6479097cbb774a4ba2a124d1d0e99c838cd1ce081b28a558d53` |
| stock | `cp312` | `a9302e212fa5a4940d462eefff7a379bd5eff536d58d100bbdc3c038f0a1bc10` |
| stock | `cp313` | `7c9173e80987a5897557715fe7bb2f702190b8e88a451c446e0b79bacffadfb4` |
| stock | `cp314` | `aa73f084797b4518fa5f610600bbfe1ca5f88024fd6f8c88302e114230ea52c6` |
| stock | `cp314t` | `3f588939f5213018a4b7bf634223613e3b37307ee33ae9029a12fba629e2435a` |
| stock | `cp315` | `4bfe42ddbf46c14287bb31032e001163894907150dff367cc21af0001f3348d5` |
| stock | `cp315t` | `9faa0f356ad2416802b6ea74154864e8c121215fc972206d97916890b24f2a46` |
| stack | `cp310` | `69097d38800fa4141af01ca2e2357b20c8a05320ae68cbf97e752fb170cae3d8` |
| stack | `cp311` | `d86a29ae55a447765423c9fad09d73ae8458fd760706e622823338d2c829d858` |
| stack | `cp312` | `baea435f714b211bf45e0608c32bec407113329e51cc2d23d5ff70f5e897cec0` |
| stack | `cp313` | `3dd317af16ba816879db4d55aed18586e75b940487ce5b0e7fb37d825fe83184` |
| stack | `cp314` | `939320066fafdf9e8ab9a49db7eecfc3c83c3972d0ef4726039c65b947f1c468` |
| stack | `cp314t` | `cc6f3f4ec1a0c0c1b8cfda2064ecb9e57cbb8bd1d731db1c4d6ec5b78682fcb6` |
| stack | `cp315` | `7c7b9161425334311db6b1dfdf71585958857a87a938888777c91b91b6c7355f` |
| stack | `cp315t` | `26f668f3e54e98a8cae4be0fcbf497b8fcd53afb8b056bb2cefa528bc86cf12d` |
| now | `cp310` | `a81d57205b310c2713bcec4d5fc361558f4ca6b4598bb6a8b7b8369e030a666a` |
| now | `cp311` | `2ebda2706bb564a187f8609d51d68885eb9544ff186a585162ba8359e934afa3` |
| now | `cp312` | `dafbc4d8b283cd73ce2d59aa93bd6162637b487d0dc7f7a276348898e544fa09` |
| now | `cp313` | `01777a97f6e9b041a5c8775107376de5ba1624b90563b6bbec287c5aea8b4de2` |
| now | `cp314` | `954205aeace9a9a00d6eef7c6b18fa15c5428b5f3302ca23f593eb760c5cb34c` |
| now | `cp314t` | `c129eccccb60ac95a4752493ac4ad0a593c2bd7835eb19e9b6a76b7f34b94bb3` |
| now | `cp315` | `0bd82dc8dd0c3c47e4765896af234e137d7bc8eae55e789e70d784ae8a7f890f` |
| now | `cp315t` | `36d63f40195a2ba12a1d9f96dd0c463a7b59f1466746d6aa727f56edda1f420f` |
| combined | `cp310` | `9c2fbf93b53730bfe20622ef6d6bbd2df6efec4322b9ae8a6045ef78f439129b` |
| combined | `cp311` | `e3ff17d09f0107c1fc3341c64eb7d926e880fe527c5a3dd053416a46fb97351d` |
| combined | `cp312` | `a9064ceed9465fe50e61e640e09bb965b842a9eea464e507f81eda09722deeef` |
| combined | `cp313` | `1a89df9064ea81f66d3c70191268896740e59a542944d60d5092a3720822dcd4` |
| combined | `cp314` | `cdb870294271a89aefbdf7aa2a10ccb57a85830d5e259a1eae980c97b055fc36` |
| combined | `cp314t` | `ea282d801b65081ecb8b97bb855d7a6e04e90f294c0e852de6ec7040167a1873` |
| combined | `cp315` | `69d15e2b9eef49d7ea7c764cd4b65f13d1ed6ab04fdc87fce564b38b0660fc2e` |
| combined | `cp315t` | `1fcb708280e92934db2fa867e6d922235c088d1af223e2c5cdb38e858f11cefd` |
| cet | `cp314` | `54aa56d1d1d8114b0d61b85466013861c53c847fcd401500cfe542fd030dccda` |
| published | `cp314` | `5d65b791ce4283e02b6267742ad540899155e1b32887b9cbdda47f38f5a076b5` |

[Hash manifest](artifacts/SHA256SUMS)

## Final checks

The 33 loaded ELF digests matched the inspected wheel members. The 34 comparison artifact hashes and separate handoff checksum verified. The pilot's build trees, saved image archives and downloaded dependencies were removed. Docker removed the release builder image. The daemon continued listing a stale pilot runner, the launcher image and the glibc 2.17 image after targeted removals timed out.

## CPython 3.14 flag attribution

The timing matrix reuses the verified CPython 3.14 stock, stack-only, NOW-only and combined wheels. Two new wheels add CET-only and NOW+CET. The existing Fedora handoff wheel has all three flags and was outside this comparison. The new wheels use the same C source as the first matrix, confirmed by the generated C hash. They build through cibuildwheel 4.3.5 and the same pinned manylinux_2_28 image, with GCC 14.2.1, GNU ld 2.41 and setuptools 84.2.1. Docker stalled during launcher startup. The repeatable build command uses the verified builder image from Quay with the offline Bubblewrap transport.

Both new wheels passed the installed native pytest suite with 179 passed and 1 skipped, and their native module hashes matched on glibc 2.17. Both retained `-O3`, GNU_RELRO and the stock GLIBC version set. They have GNU `IBT, SHSTK` properties and 427 `endbr64` instructions each, up from four in stock. NOW+CET sets both BIND_NOW flags. The CET-only wheel is 466,416 bytes (+651 bytes), and NOW+CET is 466,375 bytes (+610 bytes) against stock. [CET-only patch](logs/msgpack-followup/setup-cet-only.diff) · [NOW+CET patch](logs/msgpack-followup/setup-now-cet.diff) · [CET-only build transcript](logs/msgpack-followup/build-cet-only.log) · [NOW+CET build transcript](logs/msgpack-followup/build-now-cet.log) · [CET-only ELF](logs/msgpack-evidence/elf/cet-only-cp314.txt) · [NOW+CET ELF](logs/msgpack-evidence/elf/now-cet-cp314.txt) · [Wheel hashes](logs/msgpack-followup/new-wheel-sha256.txt) · [Oldest runtime checks](logs/msgpack-followup/oldest-runtime.log) · [Verified builder layers](logs/msgpack-followup/registry-builder.log) · [Cython generation](logs/msgpack-followup/rootfs-cython.log) · [Offline build dependencies](logs/msgpack-followup/build-dependency-hashes.txt) · [Runner dependencies](logs/msgpack-followup/runner-dependency-hashes.txt)

The release source, cibuildwheel wheel, and offline dependencies are verified against the hashes in the build evidence. The runner uses the same CPython 3.14.10 and glibc 2.17 image and CPU 3 as the first comparison. Both repeats use five independently shuffled balanced Latin-square designs of six blocks each. Every variant runs in a fresh process once per block and occupies each position five times. The timers and 3,119-byte payload come directly from the first benchmark, with 200 untimed warm-up round trips and 3,000 timed round trips per process. Import timings use separate processes and a warm filesystem cache. Paired differences are the per-block percentage change from stock. The tables report medians and inclusive 25th–75th percentiles. CPython's import used `RTLD_NOW` by default, and the runtime had no active shadow stack, as indicated by an empty `x86_Thread_features` field.  · [Timing samples](logs/msgpack-followup/timing.log) · [All timing summaries, including process CPU time](logs/msgpack-followup/timing-summary.csv)

The performance-counter run uses six randomized blocks for stock, stack-only and NOW+CET. Each fresh process runs the same payload for 100,000 round trips after warm-up. Host perf 6.8.12 attaches to that process with `-D -1 -e '{instructions:u,cycles:u}' --control fifo:… --pid PID`. It enables counters after warm-up and disables them immediately after the loop, with a small shared-file handshake around the timed loop and FIFO acknowledgements from perf. The workload stays CPU-pinned and isolated. Passwordless sudo is used only for the perf attachment because `perf_event_paranoid=4` blocks unprivileged hardware counter access. [Perf command lines](logs/msgpack-followup/perf-commands.log) · [Counter samples](logs/msgpack-followup/perf.csv) · [Counter summaries](logs/msgpack-followup/perf-summary.csv)

### Pack/unpack

| Variant | Run 1 median [IQR] (µs/round trip) | Run 1 paired change [IQR] | Run 2 median [IQR] (µs/round trip) | Run 2 paired change [IQR] |
| --- | ---: | ---: | ---: | ---: |
| Stock | 26.498 [26.198, 28.259] | — | 31.533 [28.861, 35.286] | — |
| Stack-only | 27.374 [27.155, 28.548] | +3.97% [+2.06%, +6.16%] | 32.603 [31.441, 34.177] | +5.54% [-9.89%, +12.28%] |
| NOW-only | 26.528 [26.255, 28.206] | +0.10% [-3.31%, +3.16%] | 30.247 [27.670, 32.400] | -4.21% [-10.63%, +3.14%] |
| Stack + NOW | 27.869 [26.985, 29.454] | +4.70% [-0.14%, +8.43%] | 31.744 [29.309, 34.717] | -0.30% [-7.10%, +5.86%] |
| CET-only | 26.750 [26.566, 27.840] | +1.30% [-4.04%, +4.39%] | 31.511 [28.976, 35.006] | +1.67% [-7.98%, +10.87%] |
| NOW + CET | 27.241 [26.443, 28.859] | +1.21% [-0.78%, +5.61%] | 32.263 [29.382, 34.663] | +0.70% [-6.57%, +11.05%] |

### Native import

| Variant | Run 1 median [IQR] (ms) | Run 1 paired change [IQR] | Run 2 median [IQR] (ms) | Run 2 paired change [IQR] |
| --- | ---: | ---: | ---: | ---: |
| Stock | 2.198 [2.133, 2.267] | — | 2.293 [2.201, 2.530] | — |
| Stack-only | 2.219 [2.154, 2.293] | +0.70% [-2.25%, +3.16%] | 2.331 [2.237, 2.413] | +0.05% [-5.23%, +8.25%] |
| NOW-only | 2.200 [2.157, 2.249] | +0.86% [-2.53%, +4.54%] | 2.280 [2.216, 2.631] | +1.17% [-10.23%, +14.72%] |
| Stack + NOW | 2.203 [2.142, 2.284] | +1.01% [-2.56%, +3.99%] | 2.266 [2.218, 2.348] | -0.22% [-11.40%, +3.87%] |
| CET-only | 2.178 [2.115, 2.219] | -0.83% [-2.25%, +0.61%] | 2.288 [2.226, 2.401] | +0.04% [-9.28%, +7.87%] |
| NOW + CET | 2.184 [2.139, 2.265] | +0.41% [-1.62%, +3.27%] | 2.253 [2.207, 2.352] | -2.09% [-11.20%, +3.16%] |

### Hardware performance counters

| Variant | Instructions/round trip, median [IQR] | Paired instruction change [IQR] | Cycles/round trip, median [IQR] | Paired cycle change [IQR] |
| --- | ---: | ---: | ---: | ---: |
| Stock | 474,510 [474,433, 475,676] | — | 134,904 [132,653, 138,693] | — |
| Stack-only | 480,752 [479,597, 481,287] | +1.24% [+1.07%, +1.33%] | 143,195 [138,377, 145,167] | +6.93% [+3.67%, +9.90%] |
| NOW + CET | 479,245 [478,671, 479,725] | +0.99% [+0.68%, +1.06%] | 138,655 [133,234, 146,546] | +3.30% [-1.47%, +5.59%] |

All 18 samples reported 100% running time for both counters. Stack-only increased both retired instructions and cycles and raised the raw wall-time median by 3.31% and 3.39% in the two runs. It is the clearest source of the original combined slowdown. NOW-only showed no repeatable wall-time cost. CET-only and NOW+CET showed small positive paired wall-time medians with IQRs spanning zero. NOW+CET retired about 1% more instructions, with a paired cycle IQR that spans zero. Host load was high and the second timing run was noisier. These measurements support NOW as the default offer and CET as an x86-64 follow-up after Fedora confirms shadow-stack behavior. They support offering the canary separately with the measured cost.

All pilot containers, images and scratch trees were removed. Docker’s image-removal requests stalled, so the three pilot image references were removed through containerd after checking for dependent containers. Final Docker listings were empty for the pilot. `/` had 105,548,936 KiB available after cleanup and all 36 retained wheel hashes verified.  · [Updated wheel manifest](artifacts/SHA256SUMS)
