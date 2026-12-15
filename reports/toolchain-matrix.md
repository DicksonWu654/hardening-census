# Default native hardening on Linux x86-64

Measured on 2026-12-11 using locally written probes and amd64 toolchains. The C fixture is the same probe used for the wheel and Node measurements. It leaves two observable local arrays and runtime-sized calls to `memcpy` and `snprintf`. The larger frame check includes the original function and a companion that forces the array to remain addressable. The C++ check uses `std::vector::operator[]` with a runtime index. Language-only probes use a 12 KiB frame and a runtime index where the toolchain permits.

## Measured matrix

Across 34 build paths, the scan covered 75 linked ELFs and 2 cc-rs objects. All 75 linked ELFs requested a non-executable stack. 73 had RELRO and 23 had full RELRO. Of 47 linked C probes, 25 had a canary and 20 called checked libc symbols. Both Alpine outputs also had inline fortification. 2 of 19 libstdc++ vector probes had bounds assertions. Per-ELF data

| Toolchain or build path | Canary | FORTIFY | RELRO | NOW | NX | PIE (E) | CET note | Stack probes | C++ vector assertion |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Ubuntu 24.04 GCC 13.3, plain | Yes, GCC strong SSP | Both `*_chk`, GCC F3 | Yes, GCC/ld | E yes from GCC specs / S no | Yes, GNU stack | Yes, GCC `-pie` | IBT + SHSTK, GCC CF | Yes, GCC SC | No, macro unset |
| Ubuntu 24.04, dpkg flags | Yes, dpkg SSP | Both, dpkg F3 | Yes, dpkg `-z relro` | E yes from GCC specs / S no | Yes, GNU stack | Yes, GCC `-pie` | IBT + SHSTK, dpkg CF | Yes, dpkg SC | No, macro unset |
| Ubuntu 24.04 Clang 18.1, plain | No, Clang default | No, F0 | Yes, GNU ld default | No, lazy | Yes, GNU stack | Yes, Clang `-pie` | None, CF off | No, SC off | No, macro unset |
| Ubuntu 22.04 GCC 11.4, plain | Yes, GCC strong SSP | Both, GCC F2 | Yes, GCC/ld | E yes from GCC specs / S no | Yes, GNU stack | Yes, GCC `-pie` | IBT + SHSTK, GCC CF | Yes, GCC SC | No, macro unset |
| Ubuntu 22.04, dpkg flags | Yes, dpkg SSP | Both, dpkg F2 | Yes, dpkg `-z relro` | E yes from GCC specs / S no | Yes, GNU stack | Yes, GCC `-pie` | IBT + SHSTK, dpkg CF | Yes, dpkg SC | No, macro unset |
| Debian 12 GCC 12.2, plain | No, SSP off | No, F0 | Yes, GNU ld default | No, lazy | Yes, GNU stack | Yes, GCC `-pie` | None, CF off | No, SC off | No, macro unset |
| Debian 12, dpkg flags | Yes, dpkg SSP | Both, dpkg F2 | Yes, dpkg `-z relro` | No, dpkg bindnow off | Yes, GNU stack | Yes, GCC `-pie` | None, CF off | No, SC off | No, macro unset |
| Debian 13 GCC 14.2, plain | No, SSP off | No, F0 | Yes, GNU ld default | No, lazy | Yes, GNU stack | Yes, GCC `-pie` | None, CF off | No, SC off | No, macro unset |
| Debian 13, dpkg flags | Yes, dpkg SSP | Both, dpkg F2 | Yes, dpkg `-z relro` | No, dpkg bindnow off | Yes, GNU stack | Yes, GCC `-pie` | No note / ENDBR from dpkg CF | Yes, dpkg SC | No, macro unset |
| Fedora 45 GCC 16.2, plain | No, SSP off | No, F0 | Yes, GNU ld default | No, lazy | Yes, GNU stack | No, GCC links ET_EXEC | None, CF off | No, SC off | No, macro unset |
| Fedora 45, rpmbuild | Yes, RPM SSP | Both, RPM F3 | Yes, RPM `-z relro` | Yes, RPM `-z now` | Yes, GNU stack | Yes, hardened GCC specs | IBT + SHSTK, RPM CF | Yes, RPM SC | Yes, RPM `_GLIBCXX_ASSERTIONS` |
| Fedora 45 Clang 23.1, plain | No, Clang default | No, F0 | Yes, GNU ld default | No, lazy | Yes, GNU stack | No, Clang links ET_EXEC | None, CF off | No, SC off | No, macro unset |
| AlmaLinux 9 GCC 11.5, plain | No, SSP off | No, F0 | Yes, GNU ld default | No, lazy | Yes, GNU stack | No, GCC links ET_EXEC | None, CF off | No, SC off | No, macro unset |
| AlmaLinux 9 GCC Toolset 14.2, plain | No, SSP off | No, F0 | Yes, GNU ld default | No, lazy | Yes, GNU stack | No, GCC links ET_EXEC | None, CF off | No, SC off | No, macro unset |
| Arch GCC 16.2, plain | Yes, GCC strong SSP | No, F0 | Yes, GNU ld default | No, lazy | Yes, GNU stack | Yes, GCC `-pie` | None, CF off | No, SC off | No, macro unset |
| Arch, makepkg.conf flags | Yes, GCC strong SSP | Both, makepkg F3 | Yes, makepkg `-z relro` | Yes, makepkg `-z now` | Yes, GNU stack | Yes, GCC `-pie` | IBT + SHSTK, makepkg CF | Yes, makepkg SC | Yes, makepkg `_GLIBCXX_ASSERTIONS` |
| Alpine 3.25 GCC 15.2, plain | Yes, GCC strong SSP | No `*_chk` / yes, F2 inline traps | Yes, GNU ld default | Yes, GCC `-z now` | Yes, GNU stack | Yes, GCC `-pie` | None, CF off | No, SC off | No, macro unset |
| openSUSE Tumbleweed GCC 16.2, plain | No, SSP off | No, F0 | Yes, GNU ld default | No, lazy | Yes, GNU stack | No, GCC links ET_EXEC | None, CF off | No, SC off | No, macro unset |
| Rust 1.100.1, release executable and cdylib | No, rustc default | — | Yes, rustc full RELRO | Yes, rustc full RELRO | Yes, GNU stack | Yes, Rust target | None, rustc default | Yes, rustc inline page touches | — |
| Rust, cc-rs objects | No, Debian GCC SSP off | No, F0 | — | — | — | — | None, GCC CF off | No, GCC SC off | — |
| Rust, cdylib linking cc-rs | No, Debian GCC SSP off | No, F0 | Yes, rustc full RELRO | Yes, rustc full RELRO | Yes, GNU stack | — | None, Rust and GCC defaults | C no / Rust yes, inline page touches | — |
| Go 1.27.5, pure executable | No, Go codegen | — | No, internal static link | No, no dynamic section | Yes, Go ELF stack | No, default `exe` | None, Go default | Go stack check and `runtime.morestack` | — |
| Go, cgo executable | No, Debian GCC SSP off | No, F0 with `-O2 -g` | Yes, external GNU link | No, lazy | Yes, GNU stack | No, default `exe` | None, GCC CF off | No in C, GCC SC off | — |
| Go, cgo c-shared | No, Debian GCC SSP off | No, F0 with `-O2 -g` | Yes, external GNU link | No, lazy | Yes, GNU stack | — | None, GCC CF off | No in C, GCC SC off | — |
| Zig 0.17.1, zig cc | No, Zig Clang default | No, F0 | Yes, Zig linker default | Yes, Zig linker default | Yes, GNU stack | No, Zig cc links ET_EXEC | None, CF off | No in C, compiler default | —, Zig uses libc++ |
| Zig, build-lib Debug | No in probe / runtime has SSP symbol | — | No, Debug link default | Yes, Zig linker default | Yes, GNU stack | — | None, Zig default | Yes, inline page tests | — |
| Zig, build-lib ReleaseSafe | No in probe | — | Yes, optimized link | Yes, Zig linker default | Yes, GNU stack | — | None, Zig default | Yes, `__zig_probe_stack` | — |
| Swift 6.4.3, swiftc default and -O | No symbol, Swift codegen | — | Yes, gold default | No, lazy | Yes, GNU stack | Yes, Swift passes `-pie` | None, Swift linker defaults | —, 12 KiB buffer uses `swift_slowAlloc` | — |
| .NET 10.0.405 SDK / NativeAOT 10.0.16 | Yes, ILCompiler `__security_cookie` | — | Yes, SDK `-z relro` | Yes, SDK `-z now` | Yes, GNU stack | Yes, SDK `-pie` | None, NativeAOT link defaults | Yes, ILCompiler page-touch loop | — |
| JNI, Temurin 25 / CMake default | Yes, Ubuntu GCC strong SSP | No `*_chk`, optimization off | Yes, GCC/ld | No, shared link lazy | Yes, GNU stack | — | IBT + SHSTK, GCC CF | Yes, GCC SC | — |
| JNI, Temurin 25 / CMake Release | Yes, Ubuntu GCC strong SSP | Both, GCC F3 and CMake `-O3` | Yes, GCC/ld | No, shared link lazy | Yes, GNU stack | — | IBT + SHSTK, GCC CF | Yes, GCC SC | — |
| Ruby source gem, Ruby 4.0.10 | No, mkmf C compile omits SSP | No, mkmf omits the RbConfig macro | Yes, mkmf `-z relro` | Yes, mkmf `-z now` | Yes, GNU stack | — | None, GCC CF off | No, GCC SC off | — |
| rake-compiler-dock 1.12.0, Ruby 4.0.2 GNU gem | Yes, cross-RbConfig SSP | Both, cross GCC defaults | Yes, GNU ld | No, shared link lazy | Yes, GNU stack | — | IBT + SHSTK, cross GCC CF | Yes, cross GCC SC | — |
| Homebrew 4.6.20, brew sh superenv | Yes, Ubuntu GCC strong SSP | Both, Ubuntu GCC F2 | Yes, GCC/ld | E yes from GCC specs / S no | Yes, GNU stack | Yes, GCC `-pie` | IBT + SHSTK, GCC CF | Yes, GCC SC | No, macro unset |

`E/S` denotes executable/shared object where the results differ. `—` denotes an inapplicable check. Canary and FORTIFY are checks on the C fixture when present. FORTIFY counts checked libc calls in that fixture. A macro can be defined while the libc headers implement checks by another mechanism. RELRO is `PT_GNU_RELRO`. NOW is `DT_BIND_NOW`, `DF_BIND_NOW` or `DF_1_NOW`. Both markers together indicate full RELRO. NX is a `PT_GNU_STACK` without execute permission. PIE is an executable of ELF type `ET_DYN`. CET lists the final ELF's GNU IBT and SHSTK properties. ENDBR in code and hardware enforcement are separate measurements. `SSP` is `-fstack-protector-strong`, `F2` and `F3` are `_FORTIFY_SOURCE` levels 2 and 3, and `F0` means fortification was off. `CF` is `-fcf-protection` and `SC` is `-fstack-clash-protection`. “Both” denotes `__memcpy_chk` and `__snprintf_chk`. The stack column records page touches, compiler helpers or a managed stack-growth check as observed.

Fedora RPM and Arch makepkg are the two measured paths that produce every applicable marker, including the C++ assertion. Both add hardening through the package profile. The Arch compiler also enables SSP in plain builds. The Fedora compiler leaves it disabled. The vector probe confirms the profile change by branching to a cold assertion handler when the index is outside the vector. Fedora RPM ELF · Arch makepkg ELF

Both Ubuntu GCC versions pass `-z now` on executable links. Their shared links have RELRO and lazy binding. Debian Trixie's dpkg flags add ENDBR and probing, but the final ELF omits IBT and SHSTK. This is consistent with GNU linkers merging input properties across objects. Code instrumentation can survive when the final note is absent. The RPM and dpkg macro logs record configured packaging flags even for distros where only plain compiler paths were requested. Ubuntu link driver · Trixie flag and ELF evidence

Safe Rust prevents out-of-bounds writes through bounds-checked array access and ownership, so this safe frame does not need a C-style canary to guard such writes. Its page touches handle stack growth across guard pages. Native code through FFI remains subject to C's memory rules and the C compiler's defaults. The cc-rs build used `-O3 -ffunction-sections -fdata-sections -fPIC -m64 -Wall -Wextra` with Debian GCC 14.2. The Go native runtime grows goroutine stacks independently of stack-clash probing in C. Both selected cgo modes used `CGO_CFLAGS=-O2 -g`. Rust compiler and cc-rs trace · Go build trace

The NativeAOT build protects the managed `stackalloc` probe with a runtime security cookie, an index bounds check and a page-touch loop. Its publish log shows Clang driving GNU bfd with `-pie -Wl,-pie -Wl,-z,relro -Wl,-z,now`. The Swift fixture uses a heap allocation for its 12 KiB buffer in both modes. NativeAOT build and scan · Swift probe scans

The two Ruby paths demonstrate distinct build ownership. The source-gem process printed an interpreter `RbConfig::CONFIG["CFLAGS"]` containing SSP and F2, but mkmf's generated Makefile referred to an unset `$(hardenflags)`. Its `ldflags` and `dldflags` retained RELRO and NOW. The dock gem's selected ABI was Ruby 4.0, built against Ruby 4.0.2 headers. The platform gem also contained five other Ruby ABI builds. Homebrew set `HOMEBREW_ENV=super`, `HOMEBREW_CC=gcc`, `HOMEBREW_CXX=g++`, `HOMEBREW_OPTFLAGS=-march=native`, optimization O2 and Homebrew library search and runtime paths. Its underlying Ubuntu 22.04 GCC supplied the hardening seen in both Homebrew and plain Ubuntu builds. Source gem Makefile · Dock platform gem trace · Brew shim and driver trace

## Who controls the defaults

| Ecosystem | Standard native build path | Who controls the defaults |
| --- | --- | --- |
| Raw C or C++ | Project invokes `cc` or `c++` and the compiler driver invokes the linker | Distro or image maintainers configure the compiler and linker. The project selects the compiler, options and link mode. The libc and C++ headers determine what source hardening macros emit. |
| Debian and Ubuntu packages | `dpkg-buildpackage` with `dpkg-buildflags` exported or passed by package rules | Distro defines both driver configuration and the profile. Package rules decide whether and how to propagate the flags. |
| Fedora and AlmaLinux RPM | `rpmbuild` with distro macros such as `%{optflags}` and `%{build_ldflags}` | Distro macros and GCC spec files supply the profile. The spec and build system control propagation. AlmaLinux's optional GCC Toolset can change the compiler independently. |
| Arch packages | `makepkg` exports `/etc/makepkg.conf` defaults to the PKGBUILD | Distro supplies the initial flags. Host configuration, the PKGBUILD and the build system can alter them. |
| Alpine packages | `abuild` and APKBUILD on the musl toolchain | Alpine controls driver specs, musl and fortify headers, and package configuration. The APKBUILD can override the flags. |
| openSUSE packages | `rpmbuild` and openSUSE macros on the system GCC | Distro provides macro and driver policy. The spec decides what to propagate. |
| Python native wheels | Backend such as setuptools, meson-python, scikit-build-core or maturin, often under cibuildwheel | Backend and project select and propagate flags. Build image sets compiler, libc, sysroot and Python configuration. PyPI distributes the resulting files. The manylinux tag constrains ABI compatibility. |
| npm native addons | node-gyp or a project build invoked through tools such as prebuildify | Project, node-gyp/Node headers and build image supply flags. npm distributes the archives and packages. |
| conda-forge | Feedstock builds in an activated compiler and sysroot environment | Conda-forge compiler packages and activation scripts provide flags. The recipe or backend drives the build and can override the environment. |
| Rust | Cargo release build of a binary or `cdylib` | rustc's target and linker driver supply Rust link defaults and stack probes. Cargo selects profile and target. A project build script using cc-rs calls the target C compiler with cc-rs and environment flags. crates.io distributes sources. |
| Go | `go build`, optionally with cgo or `-buildmode=c-shared` | The Go compiler and runtime implement stack checks. The Go command chooses link mode and cgo defaults. The image and project control the external C compiler and any CGO or linker overrides. |
| Zig | `zig cc` or `zig build-lib` | Zig's driver, target libc, code generator and linker supply defaults. The project chooses target and optimization/safety mode, and may use the Zig build system to change flags. |
| Swift on Linux | `swiftc` or a SwiftPM build invoking the compiler | Swift driver selects the linker and compilation flags. The Linux SDK, distro and project determine target, dependencies and optimization mode. |
| .NET NativeAOT | `dotnet publish` with `PublishAot=true` | SDK/MSBuild and ILCompiler choose codegen and pass native linker flags. The SDK image, system linker and project properties affect final ELF. NuGet delivers toolchain packages and dependencies. |
| JNI | Native project build such as CMake using JDK headers | JDK provides the ABI and headers. CMake and project select profile and compiler, with distro/compiler/linker defaults from the image. A Maven or Gradle plugin can drive this external build. |
| Ruby source gem | RubyGems runs extconf/mkmf and make at install time | The installed Ruby's `RbConfig`, mkmf, native compiler and gem recipe select flags locally. RubyGems distributes the source gem. |
| Ruby platform gem | rake-compiler native gem tasks inside rake-compiler-dock | Image maintainers select target toolchain and cross-Ruby RbConfig. The project's Rakefile and extension build propagate or override those options. RubyGems distributes the already-linked gem. |
| Homebrew on Linux | Formula builds under Homebrew superenv compiler shims | Homebrew selects the shim and derives its flags from the build environment. The formula can set dependencies and choose compiler or standard environment. The system or brewed compiler and linker supply their own defaults. The bottle preserves the build's ELF. |

The Python, Node and conda rows describe build ownership. The corresponding measured baseline and flag-propagation experiments are in the earlier report. [Wheel and Node default hardening](../reports/defaults.md)

## Appendix A. Recorded build commands

Run from the project root. The build scripts trace commands and use `hello` for the local smoke checks. Package manager output records distro package versions. The image digest identifies the base image, while unpinned distro repositories can supply newer packages during a rerun. Zig ran from the upstream binary archive on the x86-64 host. Its version and SHA-256 are pinned in the driver. Record the Docker pull digest or use the recorded `name@sha256:…` reference with `run.sh` for an identical base image.

```bash
matrix/distros.sh ubuntu24 ubuntu22 debian12 trixie fedora alma arch alpine suse

matrix/run.sh rust rust:latest 'exec bash /matrix/language.sh "$@"' rust
matrix/run.sh go golang:latest 'exec bash /matrix/language.sh "$@"' go
matrix_root="$PWD"
mkdir -p matrix/tmp/zig-run matrix/evidence/zig
(
  cd matrix/tmp/zig-run
  bash "$matrix_root/matrix/zig.sh" "$matrix_root/matrix/evidence/zig" \
    "$matrix_root/toy/common" "$matrix_root/matrix/src"
) > matrix/evidence/zig/container.log 2>&1
matrix/run.sh jni eclipse-temurin:25-jdk 'exec bash /matrix/language.sh "$@"' jni
matrix/run.sh ruby ruby:latest 'exec bash /matrix/ruby.sh ruby'
matrix/run.sh rubydock ghcr.io/rake-compiler/rake-compiler-dock-image:1.12.0-mri-x86_64-linux-gnu \
  'exec env UID=1000 GID=1000 USER=census GROUP=census runas sigfw bash /matrix/ruby.sh rubydock'
matrix/run.sh brew homebrew/brew:latest 'exec bash /matrix/brew.sh'
matrix/run.sh swift swift:latest 'exec bash /matrix/language.sh "$@"' swift
matrix/run.sh dotnet mcr.microsoft.com/dotnet/sdk:10.0 'exec bash /matrix/language.sh "$@"' dotnet

find matrix/evidence -type f \( -name '*.exe' -o -name '*.so' -o -name '*.o' \) \
  -print0 | xargs -0 -r -n1 matrix/scan.sh
python3 -I matrix/results.py matrix/evidence > matrix/evidence/measurements.tsv
```

The report records the image digests needed for reruns. Docker images pulled for the study were removed after measurement. The host binutils scan is based on the earlier ELF procedure and adds the executable header and language symbols. The scripts save the traced commands. These are the build entry points inside each environment.

```bash
cc -O2 -I/toy/common /matrix/src/main.c /toy/common/probe.c /matrix/src/stack.c -o probe.exe
cc -O2 -fPIC -shared -I/toy/common /toy/common/probe.c /matrix/src/stack.c -o probe.so
c++ -O2 -fPIC -shared /matrix/src/vector.cpp -o vector.so
rpmbuild -bc --nodeps --define "_topdir $PWD/rpmbuild" /matrix/src/census.spec

cargo build --release -vv
CC_ENABLE_DEBUG_OUTPUT=1 cargo build --release --features native -vv
CGO_ENABLED=0 go build -x -o probe.exe main.go
GO111MODULE=off go build -x -o probe.exe .
GO111MODULE=off go build -x -buildmode=c-shared -o probe.so .
zig build-lib -dynamic -femit-bin=probe.so /matrix/src/probe.zig
zig build-lib -dynamic -O ReleaseSafe -femit-bin=probe.so /matrix/src/probe.zig
swiftc -v /matrix/src/probe.swift -o probe.exe
swiftc -v -O /matrix/src/probe.swift -o probe.exe
dotnet publish -c Release -o publish -v diagnostic
cmake -S project -B release -DCMAKE_BUILD_TYPE=Release
cmake --build release --verbose
gem build census_probe.gemspec
gem install --local --install-dir "$work/gems" --no-document --verbose census_probe-0.0.1.gem
rake cross native gem --trace
brew sh --env=super --cmd='bash /matrix/brew.sh superenv'
```

```bash
cc -O2 -Q --help=common -x c -c /dev/null -o /dev/null
cc -O2 -dM -E -x c /dev/null
cc -O2 -dM -E -x c -include stdio.h /dev/null
c++ -O2 -dM -E -x c++ -include vector /dev/null
cc -dumpspecs
dpkg-buildflags --status
rpm --eval $'%{optflags}\n%{?build_cflags}\n%{?build_cxxflags}\n%{?build_ldflags}'
cat /etc/makepkg.conf
cat /etc/abuild.conf

readelf -W -h -l -d -n -S "$elf"
readelf -W -s "$elf"
nm -D "$elf"
objdump -T "$elf"
objdump -dr --disassemble=census_copy "$elf"
objdump -dr --disassemble=census_large_frame "$elf"
objdump -dr --disassemble=census_observable_frame "$elf"
objdump -dr --disassemble=census_vector_index "$elf"
objdump -dr --disassemble=census_vector_index.cold "$elf"
```

## Appendix B. Build inputs and recorded output

The full compiler option dumps, preprocessor macros, linker traces, package configuration, smoke output and ELF scans are linked below. Clang and Zig cc reject GCC's `-Q --help=common`. Their macro dumps and driver traces are included. Alpine 3.25's `abuild` package supplies its defaults in `/etc/abuild.conf`, captured in the container log. The Arch row applies `CFLAGS`, `CXXFLAGS` and `LDFLAGS` from `/etc/makepkg.conf`. Its logged configuration also records flags that makepkg applies conditionally, such as LTO, outside this direct invocation.

- Ubuntu 24.04 · Plain GCC, Clang and dpkg-buildflags. Build log · Artifact scans · Image digest
- Ubuntu 22.04 · Plain GCC and dpkg-buildflags. Build log · Artifact scans · Image digest
- Debian 12 · Plain GCC and dpkg-buildflags. Build log · Artifact scans · Image digest
- Debian Trixie · Plain GCC and dpkg-buildflags. Build log · Artifact scans · Image digest
- Fedora 45 · Plain GCC/Clang and RPM macro evaluations. Build log · Artifact scans · Image digest
- Fedora rpmbuild · Actual spec build, expanded flags and ELF. Build log · Artifact scans · Image digest
- AlmaLinux 9 · System GCC, Toolset 14 and RPM macro evaluations. Build log · Artifact scans · Image digest
- Arch · Plain GCC and makepkg configuration. Build log · Artifact scans · Image digest
- Alpine · Plain GCC, musl FORTIFY and abuild.conf. Build log · Artifact scans · Image digest
- openSUSE Tumbleweed · Plain GCC and RPM macro evaluations. Build log · Artifact scans · Image digest
- Rust · Cargo release, cc-rs compiler trace, ELF and relocatable objects. Build log · Artifact scans · Image digest
- Go · go env, traced builds, and three ELF outputs. Build log · Artifact scans · Image digest
- Zig · Archive checksum, driver trace and five ELF outputs. Build log · Artifact scans
- Swift · Default and optimized driver trace and ELF. Build log · Artifact scans · Image digest
- .NET NativeAOT · SDK/MSBuild diagnostics, split symbols and ELF. Build log · Artifact scans · Image digest
- Temurin JNI · Verbose CMake builds and Java smoke output. Build log · Artifact scans · Image digest
- Ruby source gem · RbConfig, gem install, generated Makefile and ELF. Build log · Artifact scans · Image digest
- Ruby platform gem · Cross-RbConfig paths, native gem build and ELF. Build log · Artifact scans · Image digest
- Homebrew · Superenv, underlying GCC command and ELF. Build log · Artifact scans · Image digest

```text
ubuntu@sha256:168a88cc61bdd95c8f871e3903d4e0a525e340c2b28a70dadd6d1503ecc7c391
ubuntu@sha256:b000e69a50ff940390233025e7a337fb8469b509e2334fa4d018ac30f3e18cdb
debian@sha256:1d04200c2ece1d4d75a2a6f8e11ebce7d86a2ae28b34bb2c9cbb3ee9f4953e75
debian@sha256:3cda3ca472ce45507a5109c6a3907093e24d9ae67d55954c9a07a45665dafba2
fedora@sha256:a7d72ba2745b100a3351087472e5ee7b2450af7cf331e7673007e3817612839c
almalinux@sha256:02df05719ef287ebd0df0a1eedb9172a00bd70703aed7b25660e426b8e0d6047
archlinux@sha256:7ce4d7b3fadf988721f261c0905557907eaa30f6edc3ada279b0515cdfe567bc
alpine@sha256:69447917796609cfd4bc55d0e4989e311549510ca3c5ee4eb768e25dce5f78bc
opensuse/tumbleweed@sha256:28728c330a3aa94e5ad6cd5db3c1958b558203c96f33c8bc8051df378311c735
rust@sha256:df62ac7989cb1de3fe91497ed50fdb5148534baafcb75bdabef0a5f7b965f7a2
golang@sha256:7e640138cb2c2135ae4b584f492baf015bcb1430e1442a115ea4cb88fa6e6e43
swift@sha256:10df901a5bd38aaffcf9e321bf7370b7cba12dc1d7c4e878bc79f3b074b79ca7
mcr.microsoft.com/dotnet/sdk@sha256:aff8e56307cc2389d1b07d60a2d9512402361d445be6e24630e1edf89ae50bcd
eclipse-temurin@sha256:a3004be8af9de358fb952d3535a3c3475d16d32430b9dff29f91a6fb8f9c8677
ruby@sha256:d5115d88dd8b35eaea515d02f12c29aba5d2c4db287016914201b2f008a76476
ghcr.io/rake-compiler/rake-compiler-dock-image@sha256:2f7eabb005362054f71343bce19534a9c6f9d1ed085c66d773bb8fb67935703c
homebrew/brew@sha256:b0072bfdebf5934ae24b93b44a1928a88057399b3283ffa0177bb86084fdedfd
```

### Representative compiler, linker and ELF output

Ubuntu 24.04's plain GCC supplies SSP, F3 and CET. The plain compiler links the executable with NOW and the shared library without NOW. Compiler options and link trace · Executable scan · Shared scan

```text
  -fstack-clash-protection      [enabled]
  -fstack-protector-strong      [enabled]
#define _FORTIFY_SOURCE 3
#define __CET__ 3
#define __SSP_STRONG__ 3
0x000000000000001e (FLAGS)              BIND_NOW
0x000000006ffffffb (FLAGS_1)            Flags: NOW PIE
Properties: x86 feature: IBT, SHSTK
```

Alpine uses inline size checks. The conditional branch below reaches `ud2`, and the ordinary `snprintf` call remains on the valid branch. The `memcpy` path uses a similar bound and checks for overlapping buffers. Alpine shared scan

```text
120a: 48 81 fe 80 00 00 00  cmp    $0x80,%rsi
1211: 0f 87 59 fe ff ff     ja     1070 <census_copy.cold>
1228: e8 f3 fd ff ff        call   1020 <snprintf@plt>
1070: 0f 0b                 ud2
```

Rust uses adjacent page touches in its own function. Its C object is compiled by a separate driver. Rust shared scan · cc-rs verbose Cargo log

```text
12b24: 48 81 ec 00 10 00 00  sub $0x1000,%rsp
12b2b: 48 c7 04 24 00 00 00  movq $0x0,(%rsp)
```

Zig Debug touches three pages before adjusting the stack pointer. ReleaseSafe calls its page-probe helper. The compiled C companion reserves its frame without page touches under `zig cc -O2`. Debug scan · ReleaseSafe scan · Zig C scan

```text
1f9909: 85 a4 24 00 f0 ff ff  test %esp,-0x1000(%rsp)
1f9910: 85 a4 24 00 e0 ff ff  test %esp,-0x2000(%rsp)
1f9917: 85 a4 24 00 d0 ff ff  test %esp,-0x3000(%rsp)
134c: e8 ff 01 00 00         call 1550 <__zig_probe_stack>
```

