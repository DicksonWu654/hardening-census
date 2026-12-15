# Default hardening in x86-64 native build toolchains

Measured on 2026-12-10. The Python wheel tests used CPython 3.13.18. The image survey captured all nine matching Python interpreters per PyPA image, including the free-threaded 3.14 and 3.15 builds. The inputs were locally written extensions. Each successful build was run with the input `hello`, which produces `10`.

- All 27 default linked extensions had RELRO and NX. Five had a canary, one had FORTIFY, seven used immediate binding, and zero had a CET property. All 25 successful exact-flag rebuilds had canaries and immediate binding. Of those, 21 had FORTIFY and 13 had a CET property.
- Across the three glibc manylinux images, the four default wheel builds per image had RELRO and a non-executable stack. They had no canary reference, checked libc call, immediate binding, CET property, or stack probe. Explicit flags added all of those except the linked CET property on manylinux2014. The manylinux2014 code still gained `endbr64`.
- All four musllinux defaults had canaries, RELRO, immediate binding, and a non-executable stack. Alpine GCC predefined `_FORTIFY_SOURCE=2` and accepted `=3`, but these image headers still produced direct `memcpy` and `snprintf` calls. Explicit flags added ENDBR and stack probes. The linked ELF had no CET property.
- The conda-forge C extension was the only default linked probe with checked libc calls. Default builds also had canaries and immediate binding in conda-forge, and immediate binding in both maturin flows. The four default C++ wheel builds across the direct PyPA images lacked vector bounds assertions. Every hardened C++ build exercised a bounds assertion.

## ELF measurements

Cells are **default / with flags**. **Yes** means the scan found the marker. **No** means the scan found the relevant ELF or function and the marker was absent. **—** indicates an inapplicable check, an unavailable function symbol, or a build failure. NX is the stack permission from `PT_GNU_STACK`. CET is the linked GNU property with IBT or SHSTK. ENDBR is the instruction in `census_copy`. Stack probes are page-sized touches in `census_large_frame`. RELRO plus NOW is full RELRO. FORTIFY detects checked libc calls in this fixture. The canary marker is `__stack_chk_fail`.

| Toolchain | Canary | FORTIFY | RELRO | NOW | NX | CET property | ENDBR | Stack probes | Vector assertions |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| manylinux2014 / setuptools C | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / no | no / yes | no / yes | — / — |
| manylinux2014 / meson-python | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / no | no / yes | no / yes | — / — |
| manylinux2014 / scikit-build-core Release | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / no | no / yes | no / yes | — / — |
| manylinux2014 / setuptools C++ | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / no | no / yes | no / yes | no / yes |
| manylinux 2.28 / setuptools C | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |
| manylinux 2.28 / meson-python | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |
| manylinux 2.28 / scikit-build-core Release | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |
| manylinux 2.28 / setuptools C++ | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | no / yes |
| manylinux 2.34 / setuptools C | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |
| manylinux 2.34 / meson-python | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |
| manylinux 2.34 / scikit-build-core Release | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |
| manylinux 2.34 / setuptools C++ | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | no / yes |
| musllinux 1.2 / setuptools C | yes / yes | no / no | yes / yes | yes / yes | yes / yes | no / no | no / yes | no / yes | — / — |
| musllinux 1.2 / meson-python | yes / yes | no / no | yes / yes | yes / yes | yes / yes | no / no | no / yes | no / yes | — / — |
| musllinux 1.2 / scikit-build-core Release | yes / yes | no / no | yes / yes | yes / yes | yes / yes | no / no | no / yes | no / yes | — / — |
| musllinux 1.2 / setuptools C++ | yes / yes | no / no | yes / yes | yes / yes | yes / yes | no / no | no / yes | no / yes | no / yes |
| cibuildwheel / manylinux 2.28 / setuptools C | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |
| cibuildwheel / manylinux 2.28 / meson-python | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |
| cibuildwheel / manylinux 2.28 / scikit-build-core Release | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |
| cibuildwheel / manylinux 2.28 / setuptools C++ | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | no / yes |
| maturin native / extension | no / yes | no / yes | yes / yes | yes / yes | yes / yes | no / no | no / yes | no / yes | — / — |
| maturin native / cc-rs object | no / yes | no / yes | — / — | — / — | — / — | no / IBT, SHSTK | no / yes | no / yes | — / — |
| maturin zig / extension | no / yes | no / yes | yes / yes | yes / yes | yes / yes | no / no | — / — | — / — | — / — |
| maturin zig / cc-rs object | no / yes | no / yes | — / — | — / — | — / — | no / IBT, SHSTK | no / yes | no / no | — / — |
| Node 22 / Bookworm / node-gyp | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / no | no / yes | no / yes | — / — |
| Node 22 / Bookworm / prebuildify | no / yes | no / yes | yes / yes | no / yes | yes / yes | no / no | no / yes | no / yes | — / — |
| Node 16 / CentOS 7 / node-gyp | no / — | no / — | yes / — | no / — | yes / — | no / — | no / — | no / — | — / — |
| Node 16 / CentOS 7 / prebuildify | no / — | no / — | yes / — | no / — | yes / — | no / — | no / — | no / — | — / — |
| conda-forge / setuptools C | yes / yes | yes / yes | yes / yes | yes / yes | yes / yes | no / IBT, SHSTK | no / yes | no / yes | — / — |

The original and repaired wheels agreed on every reported extension measurement. Auditwheel also bundled Alpine's `libgcc_s` and `libstdc++` into both musllinux C++ wheels. Both bundled libraries had full RELRO and NX in both repairs. Default bundled libgcc scan · Default bundled libstdc++ scan · Hardened repaired wheel scans

Both exact CentOS hardened builds failed when devtoolset GCC 7.3.1 rejected `-fcf-protection=full`. A diagnostic rerun omitted only that compiler option. Both addons then gained a canary, checked libc calls, immediate binding, and stack probes. The node-gyp release in that image was 9.4.1 so it could run under the image's Python 3.6.8. Bookworm used node-gyp 10.3.1. Both used prebuildify 6.0.1 and their image's installed Node and matching Node headers. CentOS node-gyp diagnostic scan · CentOS prebuildify diagnostic scan · CentOS build tools · Bookworm build tools

## User flag propagation

- **maturin / Cargo ignores `LDFLAGS` at the Rust link step.** Both native and Zig built importable wheels even when `LDFLAGS` contained the deliberately invalid `-Wl,--census-linker-flag-probe`. Both already had RELRO and NOW with the default environment. The cc-rs objects gained canaries, checked libc calls, and the IBT and SHSTK property with `CFLAGS`. The final Rust ELFs lack that property. The traced cc-rs command includes every requested flag, including `-fstack-clash-protection`. Zig scalarized the large local array into two single-byte slots, leaving no page-sized frame to probe. The final Zig ELF has no symbol names for the two local C probes. Native linker control · Zig compiler and linker control
- **Conda activation's `CPPFLAGS` overrides the requested FORTIFY level.** The C compile command has `-D_FORTIFY_SOURCE=3` from user `CFLAGS` followed by `-D_FORTIFY_SOURCE=2` from the activated `CPPFLAGS`. Both builds have checked calls. The hardened build also shows ENDBR and stack probes, and its link command includes the requested `LDFLAGS`. The environment used conda-forge Python, compilers, and sysroot with `CONDA_BUILD=1` and the prefix variables set. Activated environment · Hardened compile and link
- Setuptools C, meson-python, scikit-build-core Release, and the C++ setuptools build passed the relevant user flags to the compile and link commands. The C++ fixture compiles the common code and vector probe as one C++ translation unit, so the test exercises `CXXFLAGS`. Cibuildwheel passed the requested variables through `CIBW_ENVIRONMENT` and used the manylinux 2.28 image it selected by default. Both Node paths also passed `CFLAGS` and `LDFLAGS` through the generated Makefiles. CentOS's compiler rejection and musllinux's unchecked libc calls occurred after flag propagation. Direct Python build logs · cibuildwheel build logs · Bookworm node-gyp link · Bookworm prebuildify link
- CMake's Release `-O3` followed the user-supplied `-O2` and took precedence. Meson placed the same two options in the opposite order, so user `-O2` took precedence there. CMake compile command · Meson compile command

## glibc symbol requirements and wheel policy

All fortified glibc variants used `__memcpy_chk@GLIBC_2.3.4`, `__snprintf_chk@GLIBC_2.3.4` and `__stack_chk_fail@GLIBC_2.4`. Zig used `__vsnprintf_chk@GLIBC_2.3.4` for the formatted call. These versions include the CentOS diagnostic and the hardened Bookworm and conda extensions. Native maturin also imported glibc symbols through `GLIBC_2.28`, while its Zig build's highest glibc symbol version was `GLIBC_2.14`. The policy check covers all wheel dependencies, including C++ runtime symbols. Musl's symbols are unversioned in these scans. All four musl wheels in both modes passed the in-image `musllinux_1_2_x86_64` auditwheel repair. Native maturin policy and import smoke · Zig policy and import smoke · Musl repair logs

The following results come from running `auditwheel repair --plat` for each hardened glibc wheel in the manylinux 2.34 image. Manylinux 2.28 and 2.34 each accepted 19 of 19. Manylinux2014 accepted 15 of 19. The three rejected C++ wheels required `CXXABI_1.3.9`. The native Rust wheel required newer glibc symbols. C++ ABI evidence · Native Rust ABI evidence

| Hardened wheel | manylinux2014 | manylinux 2.28 | manylinux 2.34 |
| --- | --- | --- | --- |
| cibuildwheel/cmake | accepted | accepted | accepted |
| cibuildwheel/cpp | rejected | accepted | accepted |
| cibuildwheel/meson | accepted | accepted | accepted |
| cibuildwheel/setuptools | accepted | accepted | accepted |
| conda | accepted | accepted | accepted |
| manylinux2014/cmake | accepted | accepted | accepted |
| manylinux2014/cpp | accepted | accepted | accepted |
| manylinux2014/meson | accepted | accepted | accepted |
| manylinux2014/setuptools | accepted | accepted | accepted |
| manylinux_2_28/cmake | accepted | accepted | accepted |
| manylinux_2_28/cpp | rejected | accepted | accepted |
| manylinux_2_28/meson | accepted | accepted | accepted |
| manylinux_2_28/setuptools | accepted | accepted | accepted |
| manylinux_2_34/cmake | accepted | accepted | accepted |
| manylinux_2_34/cpp | rejected | accepted | accepted |
| manylinux_2_34/meson | accepted | accepted | accepted |
| manylinux_2_34/setuptools | accepted | accepted | accepted |
| maturin/native | rejected | accepted | accepted |
| maturin/zig | accepted | accepted | accepted |

## Appendix A. Toolchain and build evidence

GCC and ld versions, GCC option states, preprocessor macros, filtered specs, a fresh GCC-linked executable, and all 36 interpreter configurations are in the four image logs. The GCC-linked executable had RELRO in all four images. Only the musllinux executable had immediate binding. Manylinux GCC enabled neither SSP nor FORTIFY at `-O2`. The musllinux driver defined `__SSP_STRONG__=3` and `_FORTIFY_SOURCE=2`. With the requested FORTIFY definition, the installed headers reported effective `__USE_FORTIFY_LEVEL` of 2 on manylinux2014 and 3 on manylinux 2.28 and 2.34. manylinux2014 image · manylinux 2.28 image · manylinux 2.34 image · musllinux 1.2 image · 2014 header macros · 2.28 header macros · 2.34 header macros · musl header macros

Representative CPython and linker output follows. The image logs preserve all eight requested sysconfig fields verbatim. `PY_CFLAGS_NODIST` includes interpreter build hardening that is absent from the default extension compile commands. manylinux 2.28 setuptools default build

```text
gcc (GCC) 14.2.1 20250110 (Red Hat 14.2.1-11)
GNU ld version 2.41-4.el8_10.1
/opt/python/cp313-cp313/bin/python
CFLAGS='-fno-strict-overflow -Wsign-compare -DNDEBUG -g -O3 -Wall'
CCSHARED='-fPIC'
LDSHARED='gcc -pthread -shared'
LDFLAGS=''
BLDSHARED='gcc -pthread -shared'
OPT='-DNDEBUG -g -O3 -Wall'

0000000000000000      DF *UND*  0000000000000000 (GLIBC_2.3.4) __memcpy_chk
0000000000000000      DF *UND*  0000000000000000 (GLIBC_2.4)   __stack_chk_fail
0000000000000000      DF *UND*  0000000000000000 (GLIBC_2.3.4) __snprintf_chk
0x000000000000001e (FLAGS)              BIND_NOW
Properties: x86 feature: IBT, SHSTK
```

The node-gyp `config.gypi`, Node header `common.gypi`, generated `Makefile`, and `probe.target.mk` are alongside each build log. The actual compile command is authoritative where values are inherited from Make. Bookworm's default C invocation included `-fPIC -pthread -Wall -Wextra -Wno-unused-parameter -m64 -O3 -fno-omit-frame-pointer`. Hardened builds appended user CFLAGS after the generated profile. The shared link command appended user LDFLAGS after the generated `-shared -pthread -rdynamic -m64`. config.gypi · common.gypi · Makefile · Target settings · Full command

The cibuildwheel 4.4.0 pre-build hook recorded the build environment for each execution. The default hook showed `CFLAGS`, `CXXFLAGS`, `CPPFLAGS` and `LDFLAGS` unset and `AUDITWHEEL_PLAT=manylinux_2_28_x86_64`. Its `PATH` began with `/opt/python/cp313-cp313/bin`, followed by `/opt/clang/bin` and the GCC Toolset 14 binary directory. The hardened hook printed the exact supplied variables. The repair hook added a copy of the original wheel for scanning and retained cibuildwheel's `auditwheel repair -w {dest_dir} {wheel}` invocation. Default hook · Hardened hook

The pull logs record the image digests. The raw scans cover the original wheels, the repaired wheels, the `.node` files, and the cc-rs objects. Wheel `elf/` directories hold the extracted ELF inputs passed to binutils. Image pulls, builds, scans, and diagnostics · Reusable toy projects and drivers

## Appendix B. Commands

The drivers stage a fresh copy of the specified project for each build and emit the full compile and link commands to the evidence directories. Use the image digests recorded in the pull logs to repeat the same toolchain selection.

```bash
out="$PWD/logs/defaults-evidence"
for image in manylinux2014 manylinux_2_28 manylinux_2_34 musllinux_1_2; do
    docker pull --platform linux/amd64 "quay.io/pypa/${image}_x86_64"
    toy/run-image.sh "quay.io/pypa/${image}_x86_64" "$out/$image" wheels
    docker run --rm --pull=never -v "$PWD/toy:/toy:ro" \
        "quay.io/pypa/${image}_x86_64" bash /toy/fortify-evidence.sh > "$out/$image/fortify.log"
done

gcc --version
gcc -O2 -Q --help=common | grep -E 'stack-protector|cf-protection|stack-clash|trivial-auto'
printf '\n' | gcc -O2 -dM -E - | grep -E 'FORTIFY|SSP'
gcc -dumpspecs | grep -Ei 'ssp|relro|\bnow\b|fortify'
ld --version
printf 'int main(void) { return 0; }\n' | gcc -O2 -x c - -o ./link-probe
readelf -W -l -d -n ./link-probe
for python in /opt/python/cp3*-cp3*/bin/python; do
    "$python" -I /toy/sysconfig-evidence.py
done

export CFLAGS="-O2 -fstack-protector-strong -D_FORTIFY_SOURCE=3 -fcf-protection=full -fstack-clash-protection"
export CXXFLAGS="$CFLAGS -D_GLIBCXX_ASSERTIONS"
export LDFLAGS="-Wl,-z,relro,-z,now"
python -m pip wheel . --no-deps -v -w "$result/original"
auditwheel show "$wheel"
auditwheel repair --plat "$AUDITWHEEL_PLAT" -w "$result/repaired" "$wheel"
```

These commands cover the other build drivers. The `cibuildwheel` loop uses the build filter on each of the four staged Python projects. The other driver commands run inside their respective containers.

```bash
UV_CACHE_DIR="$out/cib-tool/cache" uv venv "$out/cib-tool/venv"
UV_CACHE_DIR="$out/cib-tool/cache" uv pip install --python "$out/cib-tool/venv/bin/python" cibuildwheel==4.4.0
toy/cibuildwheel.sh "$out/cib-tool/venv/bin/cibuildwheel" "$out/cibuildwheel"
CIBW_BUILD=cp313-manylinux_x86_64 cibuildwheel --platform linux --output-dir "$result/repaired"

toy/run-image.sh quay.io/pypa/manylinux_2_28_x86_64 "$out/maturin" maturin
CENSUS_MATURIN_MODES=linker-diagnostic toy/run-image.sh \
    quay.io/pypa/manylinux_2_28_x86_64 "$out/maturin-diagnostic" maturin
CENSUS_MATURIN_KINDS=zig CENSUS_MATURIN_MODES=linker-diagnostic toy/run-image.sh \
    quay.io/pypa/manylinux_2_28_x86_64 "$out/maturin-zig-trace" maturin
python -m maturin build --release --interpreter "$python" -vv --out "$result/original"
python -m maturin build --release --zig --interpreter "$python" -vv --out "$result/original"

docker pull --platform linux/amd64 node:22-bookworm
docker pull --platform linux/amd64 ghcr.io/prebuild/centos7-devtoolset7:2
toy/run-image.sh node:22-bookworm "$out/npm-debian" npm
toy/run-image.sh ghcr.io/prebuild/centos7-devtoolset7:2 "$out/npm-centos7" npm
CENSUS_NPM_MODES=hardened-without-cet toy/run-image.sh \
    ghcr.io/prebuild/centos7-devtoolset7:2 "$out/npm-centos7-diagnostic" npm
npm install --ignore-scripts
V=1 npx --no-install node-gyp rebuild --verbose --devdir "$PWD/node-headers"
V=1 npx --no-install prebuildify --napi --target "$(node -p 'process.versions.node')" --verbose

docker pull --platform linux/amd64 condaforge/miniforge3
toy/run-image.sh condaforge/miniforge3 "$out/conda" conda
conda create --yes --override-channels -c conda-forge \
    -p /opt/census-env python=3.13 pip gcc_linux-64 gxx_linux-64
conda activate /opt/census-env

docker run --rm --pull=never --user 0 -e CENSUS_UID="$(id -u)" -e CENSUS_GID="$(id -g)" \
    -v "$PWD/toy:/toy:ro" -v "$out:/evidence" quay.io/pypa/manylinux_2_34_x86_64 \
    bash /toy/policies.sh /evidence
python3 -I toy/scan-artifacts.py "$out"
python3 -I toy/read-results.py logs/defaults-evidence verify

readelf -W -s -d -l -n -S "$elf"
nm -D "$elf"
objdump -T "$elf"
objdump -T "$elf" | grep _chk
objdump -dr --disassemble=census_copy "$elf"
objdump -dr --disassemble=census_large_frame "$elf"
objdump -dr --disassemble=census_vector_index "$elf"
```
