# Homebrew Linux bottle RELRO pilot

The target is the x86-64 hosted Linux bottle job. This pilot compares SQLite 3.55.0, Zstandard 1.6.0 and FFmpeg 9.1, using the x86_64_linux artifacts. The broader census figure of 628/858 bottles is an any-eligible-file result. These three formulae provide a mechanism check.

## Pins and inputs

| Input | Pin |
| --- | --- |
| Homebrew/brew latest release | `7.0.21` at `013bf00d550d9645bbbb3bc62071157d5069ec9f` |
| Current Homebrew/homebrew-core at resolution | `2885c0b01d5df0145ead63a1745dadf3fdf8e5f1` |
| Hosted Linux OCI index | `ghcr.io/homebrew/brew:main@sha256:e1aa3634ecb35671952e8a600c13feb86a7c35b677a48307b2726834a0b62dfe` |
| Executed amd64 image | `ghcr.io/homebrew/brew@sha256:74f393317e281b0fa6c5e1670f6f21102d8264f3ea734d64fe9baef0ccbef1ae` |
| Original image Brew revision | `85d1aa5caafd9b56e9432d99faf8862ab075d7fa`, checked out to release before running Brew |
| Container system | Ubuntu 24.04.5 LTS, glibc 2.39, GNU binutils 2.42, GNU Make 4.3, Brew portable Ruby 4.0.10 |
| Default driver | Ubuntu GCC 13.3.0, package `13.3.0-6ubuntu2~24.04.1` |
| Secondary probe driver | Ubuntu GCC 14.2.0, package `14.2.0-4ubuntu2~24.04.1` |
| Host | x86-64 AMD Ryzen 9 7950X3D, Linux `6.8.0-151-generic`, Docker 29.8.1 |

The pinned release's runner matrix uses this image for Ubuntu-hosted bottle jobs. The matrix also selects a distinct self-hosted lane when configured. The published bottles report Ubuntu 24.04.5, glibc 2.39, GCC 13 and a core2 target. Their individual Brew revisions, core commits, OCI manifests and blob digests are in [published provenance](evidence/published-provenance.tsv). The current tap's three formula blobs are in [current formula blobs](evidence/current-formula-blobs.txt). [Brew release](https://github.com/Homebrew/brew/releases/tag/7.0.21) · [Bottle CI image selection](https://github.com/Homebrew/brew/blob/013bf00d550d9645bbbb3bc62071157d5069ec9f/Library/Homebrew/dev-cmd/generate-bottle-ci-matrix.rb#L55-L66) · [Core revision](https://github.com/Homebrew/homebrew-core/commit/2885c0b01d5df0145ead63a1745dadf3fdf8e5f1)

## Published bottle census

| Formula | Release | Full PIE | Partial DSO | No RELRO | Packaged ELF plugins |
| --- | --- | ---: | ---: | ---: | ---: |
| SQLite | 3.55.0 | 1 | 1 | 0 | 0 |
| Zstandard | 1.6.0 | 2 | 1 | 0 | 0 |
| FFmpeg | 9.1 | 23 | 7 | 0 | 0 |
| Total | | 26 | 9 | 0 | 0 |

The SQLite CLI and zstd's `zstd` and `pzstd` are PIE. FFmpeg has three principal front ends and 20 independently linked tool executables. Both groups are PIE. The seven FFmpeg SONAME-bearing libraries are the avcodec, avdevice, avfilter, avformat, avutil, swresample and swscale DSOs. SQLite's `.load` takes a plugin external to the published bottle. ELF aliases counted once, non-ELF scripts and static archives omitted. Individual member hashes, dependency names, glibc version requirements and data sizes are in the published bottle tables. [SQLite](evidence/sqlite-published.elf.tsv) · [Zstandard](evidence/zstd-published.elf.tsv) · [FFmpeg](evidence/ffmpeg-published.elf.tsv)

`readelf -W -h -l -d -S -V -n` supplies ELF type, `PT_INTERP`, `GNU_RELRO`, `DT_SONAME`, `DT_NEEDED`, `DT_FLAGS/BIND_NOW`, `DT_FLAGS_1/NOW`, version requirements and build IDs. `objdump -p` corroborates the dynamic and program headers. Partial RELRO means `GNU_RELRO` with immediate binding absent. Full RELRO means both markers. A dynamic executable has an interpreter or the PIE flag. The scanner streams each regular ELF member to a fixed scratch pathname for parsing.

## Driver and shim attribution

| Probe | Plain GCC 13 | Plain GCC 14 | Stock Brew sh | Patched Brew sh |
| --- | --- | --- | --- | --- |
| PIE | Full | Full | Full | Full |
| `-shared -fPIC` | Partial | Partial | Partial | Full |
| Shared, explicit `-Wl,-z,now` | Full | Full | | |
| Shared, explicit `-Wl,-z,lazy` | | | Partial | Partial |
| Shared, explicit `-Xlinker -z -Xlinker lazy` | | | Partial | Partial |
| Shared, via Brew's C++ shim | | | Partial | Full |
| Raw `/usr/bin/ld -shared` in the same container | | | Partial | Partial |

The Ubuntu drivers' `*link_command` specs contain `%{static|shared|r:;!no-pie:-pie -z now}`. The plain linker argv contains `-z relro` on both kinds of link, and `-z now` on the default PIE link. Stock superenv reproduced those outputs and handed off the ordinary shared links without a NOW or LAZY flag. SQLite's actual candidate link passed `-Wl,-z,now` to `/usr/bin/gcc-13` and `-z now` to `/usr/bin/ld`. The executable still received NOW from GCC specs. The underlying split is a compiler-spec default on this image, and Brew currently inherits it on these observed stock paths.

The [one-file patch](evidence/shared-now.patch) prepends `-Wl,-z,now` only for Linux driver links with the explicit `-shared` argument. It would apply to Linux superenv source builds and configure links as well as bottle links. A formula can put `-Wl,-z,lazy` on its shared link, and a paired probe verified precedence with both GCC spellings. Toolchain invocations that bypass this shim, raw `ld -shared`, and shared mode hidden from the shim are outside the rule. The raw GNU ld control remained partial in both containers. [Stock driver probe](evidence/probe-run.txt) · [NOW driver probe](evidence/probe-now-run.txt) · [C++ and raw ld baseline](evidence/probe-extra-run.txt) · [C++ and raw ld candidate](evidence/probe-extra-now-run.txt)

## Build and measurement commands

The scripts checked for 94,371,840 KiB available (90 GiB) with `df -Pk /` before registry pulls, builds and batch fetches. Fetches used public reads. Builds and installed-artifact tests ran with `--network none` and read-only inputs. The original scripts and full execve traces are unavailable in this archive. The build logs and selected linker trace excerpts preserve the commands and flag changes.

```bash
git ls-remote https://github.com/Homebrew/homebrew-core.git HEAD
git ls-remote --tags --sort=-v:refname https://github.com/Homebrew/brew.git
docker buildx imagetools inspect ghcr.io/homebrew/brew:main
df -Pk /
docker pull --platform linux/amd64 "$(cat evidence/ci-image-ref.txt)"
```

The pilot retrieved public formula metadata from `https://formulae.brew.sh/api/formula/<name>.json` and verified each Linux blob against the pinned formula and OCI index. The runner captured `strace -f -qq -s 131072 -e trace=execve,execveat` around each `brew install --build-bottle --verbose`, then ran `brew bottle --json`, `brew test --verbose` and `brew linkage --test`. [Published provenance](evidence/published-provenance.tsv)

The first Docker trials built both SQLite variants. Bottling needed release-lockfile Bundler gems unavailable in the network-isolated container. Public RubyGems archives were verified against the pinned `Gemfile.lock` and staged offline. Later Docker launches stalled under sustained I/O pressure. The successful paired builds reused the exact OCI layers through a read-only containerd snapshot, in private mount, network, PID, IPC and UTS namespaces. They used an 8 GiB tmpfs overlay, private devpts, UID/GID 1000, no capabilities and no new privileges. [Host I/O](evidence/host-io.txt)

The first namespace trials lacked a private `devpts` mount for Brew's pseudo-terminal. The first two successful Zstandard source builds ended with the shared filesystem below the disk threshold, so the bottling guard stopped that attempt. The separate Zstandard builds repeated after disk space recovered. The first FFmpeg attempt also hit the guard before the formula compiled. [SQLite stock log](evidence/build-pty-stock-small.txt) · [SQLite NOW log](evidence/build-pty-now-small.txt) · [Zstandard stock log](evidence/build-stock-zstd-retry.txt) · [Zstandard NOW log](evidence/build-now-zstd-retry.txt) · [FFmpeg first disk log](evidence/ffmpeg-stock-disk.txt)

## Paired SQLite and Zstandard builds

| Formula | Stock DSO full / eligible | NOW DSO full / eligible | Packaged PIEs byte-identical | Compressed bottle bytes stock → NOW | DSO ELF bytes stock → NOW |
| --- | ---: | ---: | ---: | ---: | ---: |
| SQLite | 0/1 | 1/1 | 1/1 | 2,280,194 → 2,280,198 | 1,777,976 → 1,775,984 |
| Zstandard | 0/1 | 1/1 | 2/2 | 1,361,293 → 1,361,280 | 1,186,224 → 1,183,392 |

Stock bundled ELF members equal their published member SHA-256 values for both formulae. Both shared links used GCC 13 and GNU ld. SQLite linked `libsqlite3.so` with `-shared -z relro` stock and added `-z now` in the candidate. Zstandard's CMake link for `libzstd.so.1.6.0` passed `-shared -z relro -z noexecstack` stock and added `-z now` in the candidate. The glibc symbol-version maxima are 2.38 for `libsqlite3.so` and 2.34 for `libzstd.so` in both variants. The paired `DT_NEEDED` entries and SONAMEs match. All four source-built kegs passed `brew test` and `brew linkage --test`, and the published, stock and NOW bottles passed both checks again after pouring in a fresh container. [SQLite and Zstandard linker trace excerpts](evidence/small-link-excerpts.txt) · [Pour and test log](evidence/runtime-small.txt)

The SQLite 3.55.0 `series.c` extension was built once with GCC and `-shared -fPIC` and loaded by each SQLite variant. The sum over 1–100 was 5050 in all cases. SQLite opens the extension with `RTLD_NOW | RTLD_GLOBAL`, independently of its own DSO flag. Brew Python 3.14.11 ran a SQL query and a Zstandard compression round trip against each variant. The process maps show both libraries under the expected poured keg and Python reported `RTLD_NOW` for imports. [SQLite series source](https://github.com/sqlite/sqlite/blob/version-3.55.0/ext/misc/series.c) · [NOW Python maps](evidence/runtime-small/now.loaded-maps.txt)

## Startup measurements

Each scenario has 60 rounds, with fresh processes for all three variants in each randomized round, prewarmed with three launches per variant. The runner alternates poured kegs at the same path, outside the timer. CPU affinity was set to logical CPU 19 on the shared 7950X3D host. The timer covers fork and exec through process completion. Version commands measure a short readiness proxy, and each first-operation command performs the indicated work and exits. P95 is inclusive and the paired p50 intervals use 10,000 bootstrap resamples. Diagnostics using `LD_DEBUG=libs,statistics` are separate. The host was shared, with activity on the pinned CPU and its sibling, so tail timings have substantial variance.  · [Raw small trials](evidence/runtime-small/startup.csv) · [Small timing summary](evidence/runtime-small/startup-summary.tsv) · [CPU sample](evidence/small-affinity-host.txt)

| Scenario | Stock p50 / p95 ms | NOW p50 / p95 ms | Paired p50 Δ ms and 95% interval |
| --- | ---: | ---: | ---: |
| `/usr/bin/true` control | 0.598 / 2.932 | 0.596 / 3.314 | −0.006 [−0.023, +0.000] |
| SQLite version | 2.058 / 5.443 | 1.970 / 5.822 | −0.007 [−0.052, +0.085] |
| SQLite first query | 2.510 / 6.206 | 2.399 / 6.917 | −0.062 [−0.133, +0.003] |
| SQLite first plugin query | 3.361 / 7.656 | 3.206 / 7.979 | −0.064 [−0.174, +0.005] |
| Zstandard version | 1.388 / 7.063 | 1.448 / 5.134 | +0.026 [−0.001, +0.077] |
| Zstandard first compression | 4.545 / 11.475 | 4.738 / 9.474 | +0.072 [−0.058, +0.205] |
| Python interpreter control | 16.122 / 33.521 | 15.887 / 40.495 | +0.124 [−0.516, +0.721] |
| Python first SQLite and Zstandard operation | 34.742 / 69.920 | 34.941 / 74.113 | +0.117 [−0.203, +1.044] |

All 1,440 small-package launches exited successfully. The version probes' loader diagnostics show 1,170 → 1,408 startup relocations for SQLite and 333 → 677 for Zstandard, with the same shell environment and installed dependencies. The compatibility check exercised glibc 2.39 on one host.

The `brew install` wall times include dependency pours and tracing. SQLite was 57.14 s stock and 56.95 s NOW. Zstandard was 114.93 s stock and 114.80 s NOW. These are individual build observations. `brew doctor` exited 1 for the detached core pin in the stock build and additionally reported the one-file edit in the candidate. [Stock config](evidence/stock/sqlite/brew-config.txt) · [Stock doctor](evidence/stock/sqlite/brew-doctor.txt) · [Candidate config](evidence/now/sqlite/brew-config.txt) · [Candidate doctor](evidence/now/sqlite/brew-doctor.txt)

## FFmpeg paired build and runtime

The successful retries stayed above the disk floor and produced 30 ELF files per bottle. All seven stock DSOs were partial, all seven candidate DSOs were full, and all 23 stock and candidate PIEs were byte-identical. The published FFmpeg has the same member roles and RELRO counts. Its ELF bytes differ from the rebuilt stock, which used the current pinned recipe, toolchain and dependency set. All paired SONAMEs, `DT_NEEDED` entries and maximum glibc symbol versions match. Across all three paired formulae, the shim reached 9/9 packaged DSOs and 26/26 paired PIEs were byte-identical. [FFmpeg member comparison](evidence/ffmpeg-comparison.tsv) · [SQLite comparison](evidence/sqlite-comparison.tsv) · [Zstandard comparison](evidence/zstd-comparison.tsv)

The seven actual GCC driver invocations passed `-Wl,-z,now` in the candidate only. Every shared link also contains the formula's `-Wl,-z,noexecstack` and GCC's RELRO default. FFmpeg's build and GCC use response files for long argv. The retained excerpts show flags at the shim, driver and `collect2` boundaries, along with examples of the final `ld` invocations. For final FFmpeg links, the `ld` command uses `@file`. Those transient response-file bodies were not retained. The driver-stage options, actual `ld` response-file invocations, and final bottle markers establish reach. [FFmpeg linker trace excerpts](evidence/ffmpeg-link-excerpts.txt)

FFmpeg took 757.41 s stock and 757.29 s NOW for `brew install` with dependencies and tracing. The compressed FFmpeg bottle grew from 25,498,269 to 25,498,502 bytes (+233 B, +0.00091%). Both builds passed `brew test --verbose ffmpeg` and `brew linkage --test ffmpeg`. All three re-poured FFmpeg bottles passed those checks and `brew test ffmpegthumbnailer`. The H.264 workload decoded a 64×64 stream and generated a 128×128 JPEG with SHA-256 `74e8f84940760ad2ecc346c5789d5491dbc4a811c3459ec230d318b0369c9618` in all three variants. The FFmpeg loader diagnostics show 3,067 → 5,036 startup relocations for `ffmpeg -version`.  · The full FFmpeg build and test transcripts are unavailable. [Thumbnail output hashes](evidence/runtime-ffmpeg/thumbnail-sha256.txt) · [Stock loader diagnostics](evidence/runtime-ffmpeg/stock.ffmpeg_ready.ld-debug.txt) · [NOW loader diagnostics](evidence/runtime-ffmpeg/now.ffmpeg_ready.ld-debug.txt)

| Scenario | Stock p50 / p95 ms | NOW p50 / p95 ms | Paired p50 Δ ms and 95% interval |
| --- | ---: | ---: | ---: |
| `/usr/bin/true` control | 0.475 / 0.760 | 0.478 / 1.145 | −0.009 [−0.025, +0.013] |
| FFmpeg version | 12.551 / 16.012 | 12.691 / 15.874 | +0.095 [−0.146, +0.656] |
| FFmpeg first decoded frame | 15.155 / 20.939 | 15.692 / 19.368 | +0.040 [−0.437, +0.604] |
| FFmpegthumbnailer output | 14.993 / 18.629 | 15.500 / 19.875 | +0.184 [−0.201, +0.648] |

All 720 FFmpeg launches and all 2,160 timed launches across the two groups succeeded. All stock-to-NOW paired intervals include zero. These warm-cache trials estimate launch and first-operation cost on one shared host. Cold-file-cache cost, steady-state throughput, a second host, other compiler distributions and larger reverse-dependency matrices are outside the measured scope. [FFmpeg raw trials](evidence/runtime-ffmpeg/startup.csv) · [FFmpeg timing summary](evidence/runtime-ffmpeg/startup-summary.tsv) · [CPU sample](evidence/ffmpeg-affinity-host.txt)

## Retained artifacts

The nine bottle digests come from published provenance and the bottle JSON emitted by each local build. The published blobs were downloaded and SHA-256 verified against the respective index and recipe. The per-bottle ELF tables record member hashes. [Bottle SHA-256 manifest](artifacts/SHA256SUMS) · [Bottle metadata and ELF tables, stock](evidence/stock/) · [Bottle metadata and ELF tables, NOW](evidence/now/) · [Published provenance](evidence/published-provenance.tsv)

The pilot Docker containers and pinned OCI image reference were removed. The private snapshot views, pilot build trees and download cache were cleared. The cleanup check found no pilot containers, image references, snapshot views or host-visible mounts.

Three namespace launchers were still blocked in the host kernel's `flush_workqueue` during final cleanup. They had no worker children and remained in that kernel state after a targeted termination signal. The build outputs, private snapshot references, Docker objects and pilot scratch directory were cleared.
