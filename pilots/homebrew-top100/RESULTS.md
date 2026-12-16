# Homebrew Linux shared-library immediate binding

**Final · 2026-12-16T23:01:28+00:00**

**100/100** formulae reached a paired verdict. **99** built successfully on both and **99** passed both builds, both recipe tests and both linkage checks. **0** formulae had a confirmed regression from the flag change.

## Selection

The sample carries forward colo2’s Homebrew core install ranking for the API’s 30-day window from **2026-11-16 through 2026-12-16**. The public formula counts combine platforms. The public OS report groups events by OS version, so the original ranking used all-platform counts as a proxy for Linux popularity. It summed option variants under canonical names, included dependency installs, upgrades and reinstalls, and sorted by decreasing count with formula name as the tiebreaker. [Install counts](https://formulae.brew.sh/api/analytics/install/homebrew-core/30d.json) · [OS totals](https://formulae.brew.sh/api/analytics/os-version/30d.json) · [Analytics groupings](https://github.com/Homebrew/brew/blob/main/Library/Homebrew/utils/analytics/influx.rb)

For each ranked formula in pinned core, colo2 streamed its pinned x86_64_linux or all bottle from GHCR and verified the recipe SHA-256. Eligibility required a regular ELF ET_DYN member with a dynamic segment and either a SONAME or no interpreter. The selector excluded PIEs, symlinks and tar hard-link entries. It included loadable plugins, language extensions and bundled private libraries. The first 100 eligible formulae form the sample. [Selection evidence and machine-readable results](results.json)

## Paired environment

- Official Linux x86-64 image `ghcr.io/homebrew/brew@sha256:a86cbcbaf0f2386dc9ff4bce963f96124cfee8612234bf9218a216a6841d8d9e` from OCI index `sha256:b19525d61e15dbafc61a62158d2ea676dc674b86603acdbc55ec661df7b55bec`. The container uses Ubuntu 24.04.5, glibc 2.39, GCC 13.3.0 and binutils 2.42.
- Stock Brew `2c01a698fbf5bfb7b5bca2c510ebf179097263fb`. Patched Brew `218654aac4988ff71a188f65fa060cd8844b52e6`. Pinned homebrew-core `ecf7e9edd12b39eb25fbde38c53cd0073f0331a9`. The patch prepends `-Wl,-z,now` to Linux `-shared` links through Brew’s C/C++ compiler shim. [Flag change](https://github.com/DicksonWu654/brew/commit/218654aac4988ff71a188f65fa060cd8844b52e6) · [colo1 original revision checks](logs/colo1/pins.log.gz) · [colo1 continuation revision checks](logs/colo1/preparation.log.gz) · [colo1 continuation image check](logs/colo1/image-home.log.gz) · [colo1 final-round revision checks](logs/colo1/preparation-r3.log.gz) · [colo1 final-round image check](logs/colo1/image-home-r3.log.gz)
- Each lane started with an empty Cellar. `brew install --formula --build-from-source --include-test --verbose FORMULA` built the target. Dependencies were eligible for bottles. Each successful build was followed by the keg inventory, `brew test --verbose FORMULA` and `brew linkage --test FORMULA`. Brew auto-updates, analytics and API installation were disabled.
The runner checked both Git revisions at setup. Target receipts identify source installs, and the setup pin verifies core provenance when an early receipt leaves the tap revision blank.
- The original colo1 round ran up to four disposable Docker containers with three build jobs each. The continuation rounds ran up to three build containers, with four build jobs for heavy formulae and three for the others. Two slots were available for heavy formulae, leaving a third for lighter work. When prefetch succeeded, the lanes used a common read-only download seed and network-disabled containers. Bridged pairs were used for failed prefetches and public network requirements. Each attempt records host, network, exits, logs and available receipts.
Selected colo2 builds used 3 or 4 build jobs per container. Each stock/patched comparison uses two lanes on the same host.
- The RELRO scan covers regular ELF shared objects in the source-built keg. `readelf -W -h -l -d` reports full RELRO when both GNU_RELRO and immediate binding are present, partial RELRO when only the segment is present, and none when the segment is absent. The counts include loadable modules and private DSOs. A matching path identifies the same keg-relative filename on both sides.

The final round reused complete colo1 stock lanes at the same pins for `llvm` (`resume`), `gettext` (`c11`), `ollama` (`r3`).

## Totals

| Primary host | Formulae | Both build verdicts | Both build | All six commands returned | All six pass | Paired RELRO inventories |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| colo2 | 26 | 26 | 25 | 25 | 25 | 25 |
| colo1 | 74 | 74 | 74 | 74 | 74 | 74 |
| No primary build | 0 | 0 | 0 | 0 | 0 | 0 |
| **Combined** | 100 | 100 | 99 | 99 | 99 | 99 |

**100** build pairs reached verdicts after excluding install failures attributed to interrupted fetches or download and host errors. The command table includes those errors as failures.

| Lane | Stage | OK | Failed | Interrupted | Unrun |
| --- | --- | ---: | ---: | ---: | ---: |
| stock | build | 99 | 1 | 0 | 0 |
| stock | test | 99 | 0 | 0 | 1 |
| stock | linkage | 99 | 0 | 0 | 1 |
| patched | build | 99 | 1 | 0 | 0 |
| patched | test | 99 | 0 | 0 | 1 |
| patched | linkage | 99 | 0 | 0 | 1 |

| Paired inventories | Partial RELRO | Full RELRO | No RELRO |
| --- | ---: | ---: | ---: |
| stock | 709 | 47 | 0 |
| patched | 38 | 718 | 0 |

**671** matching paths moved from partial to full RELRO, across **92** formulae.

| Keg-relative path transition | Count |
| --- | ---: |
| full → full | 47 |
| partial → full | 671 |
| partial → partial | 38 |

GCC passed all six commands. All 23 shared objects had partial RELRO on both pins. The build log shows GCC using its own bootstrap compiler for shared runtime links, including libgcc and libstdc++. Those commands run outside Brew’s compiler shim. [stock](logs/colo1/gcc.resume.stock.log.gz) · [patched](logs/colo1/gcc.resume.patched.log.gz)

## Patched-side failures

Later paired runs passed all six commands for `awscli`, `glib`.

- **awscli** · colo2 · r1-disk-retry · build · **also fails on stock**. The disk guard stopped the prefetch. Both network-disabled installs then failed before compiling AWS CLI because the required dependency bottles were missing from the cache. [stock](logs/colo2/awscli.r1-disk-retry.stock.log.gz) · [patched](logs/colo2/awscli.r1-disk-retry.patched.log.gz)
  - Stock `Error: Failed to download resource "zstd"`
  - Patched `Error: Failed to download resource "zstd"`
- **glib** · colo2 · r1-disk-retry · build · **also fails on stock**. The disk guard stopped the prefetch. Both network-disabled installs failed before compiling GLib because the required dependency bottles were missing from the cache. [stock](logs/colo2/glib.r1-disk-retry.stock.log.gz) · [patched](logs/colo2/glib.r1-disk-retry.patched.log.gz)
  - Stock `Error: Failed to download resource "keyutils"`
  - Patched `Error: Failed to download resource "keyutils"`
- **jpeg-turbo** · colo2 · r1 · build · **also fails on stock**. The same two upstream CTest comparisons failed during brew install. Both compare 12-bit floating-point progressive JPEG output, and the failures cover the shared and static tools. [stock](logs/colo2/jpeg-turbo.r1.stock.log.gz) · [patched](logs/colo2/jpeg-turbo.r1.patched.log.gz)
  - Stock `283 - djpeg12-shared-3x2-float-prog-cmp (Failed)`
  - Stock `615 - djpeg12-static-3x2-float-prog-cmp (Failed)`
  - Patched `283 - djpeg12-shared-3x2-float-prog-cmp (Failed)`
  - Patched `615 - djpeg12-static-3x2-float-prog-cmp (Failed)`

## Formula-by-formula results

Commands are shown as build / `brew test` / `brew linkage --test`. RELRO counts are partial / full / none. — indicates an unrun stage or unavailable inventory. STOP indicates an interrupted command. Host and logs identify the selected paired attempt. The JSON retains earlier attempts, including single-lane results.

| # | Install rank | Formula | 30-day installs | Host | Verdict | Stock commands | Patched commands | Stock RELRO | Patched RELRO | Logs |
| ---: | ---: | --- | ---: | --- | --- | --- | --- | ---: | ---: | --- |
| 1 | 2 | openssl@4 | 468,659 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 3 / 0 / 0 | 0 / 3 / 0 | [fetch](logs/colo2/openssl-4.r2.fetch.log.gz) · [stock](logs/colo2/openssl-4.r2.stock.log.gz) · [patched](logs/colo2/openssl-4.r2.patched.log.gz) |
| 2 | 3 | xz | 401,821 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/xz.smoke.fetch.log.gz) · [stock](logs/colo2/xz.smoke.stock.log.gz) · [patched](logs/colo2/xz.smoke.patched.log.gz) |
| 3 | 5 | lz4 | 373,263 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/lz4.r2.fetch.log.gz) · [stock](logs/colo2/lz4.r2.stock.log.gz) · [patched](logs/colo2/lz4.r2.patched.log.gz) |
| 4 | 6 | zstd | 370,057 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/zstd.r2.fetch.log.gz) · [stock](logs/colo2/zstd.r2.stock.log.gz) · [patched](logs/colo2/zstd.r2.patched.log.gz) |
| 5 | 7 | node | 357,559 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 0 / 1 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/node.r3.fetch.log.gz) · [stock](logs/colo1/node.r3.stock.log.gz) · [patched](logs/colo1/node.r3.patched.log.gz) |
| 6 | 8 | pkgconf | 353,425 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/pkgconf.r2.fetch.log.gz) · [stock](logs/colo2/pkgconf.r2.stock.log.gz) · [patched](logs/colo2/pkgconf.r2.patched.log.gz) |
| 7 | 9 | sqlite | 329,290 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/sqlite.r3.fetch.log.gz) · [stock](logs/colo2/sqlite.r3.stock.log.gz) · [patched](logs/colo2/sqlite.r3.patched.log.gz) |
| 8 | 10 | libffi | 274,044 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/libffi.r1.fetch.log.gz) · [stock](logs/colo2/libffi.r1.stock.log.gz) · [patched](logs/colo2/libffi.r1.patched.log.gz) |
| 9 | 11 | python@3.15 | 270,733 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 76 / 0 / 0 | 0 / 76 / 0 | [fetch](logs/colo1/python-3.15.c8.fetch.log.gz) · [stock](logs/colo1/python-3.15.c8.stock.log.gz) · [patched](logs/colo1/python-3.15.c8.patched.log.gz) |
| 10 | 12 | readline | 265,280 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 2 / 0 / 0 | 0 / 2 / 0 | [fetch](logs/colo2/readline.r1.fetch.log.gz) · [stock](logs/colo2/readline.r1.stock.log.gz) · [patched](logs/colo2/readline.r1.patched.log.gz) |
| 11 | 15 | awscli | 203,590 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 2 / 0 / 0 | 0 / 2 / 0 | [fetch](logs/colo1/awscli.c4.fetch.log.gz) · [stock](logs/colo1/awscli.c4.stock.log.gz) · [patched](logs/colo1/awscli.c4.patched.log.gz) |
| 12 | 16 | ffmpeg | 194,319 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 7 / 0 / 0 | 0 / 7 / 0 | [fetch](logs/colo1/ffmpeg.r3.fetch.log.gz) · [stock](logs/colo1/ffmpeg.r3.stock.log.gz) · [patched](logs/colo1/ffmpeg.r3.patched.log.gz) |
| 13 | 17 | icu4c@79 | 187,223 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 6 / 0 / 0 | 0 / 6 / 0 | [fetch](logs/colo2/icu4c-79.a.fetch.log.gz) · [stock](logs/colo2/icu4c-79.a.stock.log.gz) · [patched](logs/colo2/icu4c-79.a.patched.log.gz) |
| 14 | 18 | brotli | 184,090 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 3 / 0 / 0 | 0 / 3 / 0 | [fetch](logs/colo2/brotli.r2.fetch.log.gz) · [stock](logs/colo2/brotli.r2.stock.log.gz) · [patched](logs/colo2/brotli.r2.patched.log.gz) |
| 15 | 19 | simdjson | 183,577 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/simdjson.r2.fetch.log.gz) · [stock](logs/colo2/simdjson.r2.stock.log.gz) · [patched](logs/colo2/simdjson.r2.patched.log.gz) |
| 16 | 20 | llhttp | 175,687 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/llhttp.r3.fetch.log.gz) · [stock](logs/colo2/llhttp.r3.stock.log.gz) · [patched](logs/colo2/llhttp.r3.patched.log.gz) |
| 17 | 21 | ncurses | 164,073 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 5 / 0 / 0 | 0 / 5 / 0 | [fetch](logs/colo2/ncurses.r4.fetch.log.gz) · [stock](logs/colo2/ncurses.r4.stock.log.gz) · [patched](logs/colo2/ncurses.r4.patched.log.gz) |
| 18 | 22 | glib | 163,611 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 6 / 0 / 0 | 0 / 6 / 0 | [fetch](logs/colo1/glib.c8.fetch.log.gz) · [stock](logs/colo1/glib.c8.stock.log.gz) · [patched](logs/colo1/glib.c8.patched.log.gz) |
| 19 | 23 | pcre2 | 163,023 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 4 / 0 / 0 | 0 / 4 / 0 | [fetch](logs/colo2/pcre2.r1.fetch.log.gz) · [stock](logs/colo2/pcre2.r1.stock.log.gz) · [patched](logs/colo2/pcre2.r1.patched.log.gz) |
| 20 | 24 | libunistring | 156,239 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/libunistring.r1.fetch.log.gz) · [stock](logs/colo2/libunistring.r1.stock.log.gz) · [patched](logs/colo2/libunistring.r1.patched.log.gz) |
| 21 | 26 | gmp | 152,881 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 2 / 0 / 0 | 0 / 2 / 0 | [fetch](logs/colo2/gmp.r1.fetch.log.gz) · [stock](logs/colo2/gmp.r1.stock.log.gz) · [patched](logs/colo2/gmp.r1.patched.log.gz) |
| 22 | 27 | zlib-ng-compat | 152,059 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/zlib-ng-compat.r1.fetch.log.gz) · [stock](logs/colo2/zlib-ng-compat.r1.stock.log.gz) · [patched](logs/colo2/zlib-ng-compat.r1.patched.log.gz) |
| 23 | 28 | simdutf | 151,232 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/simdutf.r1.fetch.log.gz) · [stock](logs/colo2/simdutf.r1.stock.log.gz) · [patched](logs/colo2/simdutf.r1.patched.log.gz) |
| 24 | 29 | harfbuzz | 149,941 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 8 / 0 / 0 | 0 / 8 / 0 | [fetch](logs/colo1/harfbuzz.c8.fetch.log.gz) · [stock](logs/colo1/harfbuzz.c8.stock.log.gz) · [patched](logs/colo1/harfbuzz.c8.patched.log.gz) |
| 25 | 30 | openssl@3 | 149,872 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 7 / 0 / 0 | 0 / 7 / 0 | [fetch](logs/colo2/openssl-3.r1.fetch.log.gz) · [stock](logs/colo2/openssl-3.r1.stock.log.gz) · [patched](logs/colo2/openssl-3.r1.patched.log.gz) |
| 26 | 31 | fontconfig | 147,144 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/fontconfig.r1.fetch.log.gz) · [stock](logs/colo2/fontconfig.r1.stock.log.gz) · [patched](logs/colo2/fontconfig.r1.patched.log.gz) |
| 27 | 32 | merve | 144,069 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/merve.r1.fetch.log.gz) · [stock](logs/colo2/merve.r1.stock.log.gz) · [patched](logs/colo2/merve.r1.patched.log.gz) |
| 28 | 33 | mpdecimal | 143,845 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 2 / 0 / 0 | 0 / 2 / 0 | [fetch](logs/colo2/mpdecimal.r1.fetch.log.gz) · [stock](logs/colo2/mpdecimal.r1.stock.log.gz) · [patched](logs/colo2/mpdecimal.r1.patched.log.gz) |
| 29 | 34 | llvm | 142,507 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 31 / 1 / 0 | 15 / 17 / 0 | [fetch](logs/colo1/llvm.r3.fetch.log.gz) · [stock](logs/colo1/llvm.resume.stock.log.gz) · [patched](logs/colo1/llvm.r3.patched.log.gz) |
| 30 | 35 | ada-url | 141,628 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/ada-url.c5.fetch.log.gz) · [stock](logs/colo1/ada-url.c5.stock.log.gz) · [patched](logs/colo1/ada-url.c5.patched.log.gz) |
| 31 | 36 | libnghttp2 | 125,349 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libnghttp2.c8.fetch.log.gz) · [stock](logs/colo1/libnghttp2.c8.stock.log.gz) · [patched](logs/colo1/libnghttp2.c8.patched.log.gz) |
| 32 | 37 | jpeg-turbo | 124,262 | colo2 | Fails on both pins | FAIL / — / — | FAIL / — / — | — | — | [fetch](logs/colo2/jpeg-turbo.r1.fetch.log.gz) · [stock](logs/colo2/jpeg-turbo.r1.stock.log.gz) · [patched](logs/colo2/jpeg-turbo.r1.patched.log.gz) |
| 33 | 38 | expat | 121,166 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/expat.r1.fetch.log.gz) · [stock](logs/colo2/expat.r1.stock.log.gz) · [patched](logs/colo2/expat.r1.patched.log.gz) |
| 34 | 39 | little-cms2 | 120,822 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/little-cms2.r1.fetch.log.gz) · [stock](logs/colo2/little-cms2.r1.stock.log.gz) · [patched](logs/colo2/little-cms2.r1.patched.log.gz) |
| 35 | 40 | fmt | 118,114 | colo2 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo2/fmt.r1.fetch.log.gz) · [stock](logs/colo2/fmt.r1.stock.log.gz) · [patched](logs/colo2/fmt.r1.patched.log.gz) |
| 36 | 41 | dav1d | 117,309 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/dav1d.c5.fetch.log.gz) · [stock](logs/colo1/dav1d.c5.stock.log.gz) · [patched](logs/colo1/dav1d.c5.patched.log.gz) |
| 37 | 42 | libpng | 115,249 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libpng.c8.fetch.log.gz) · [stock](logs/colo1/libpng.c8.stock.log.gz) · [patched](logs/colo1/libpng.c8.patched.log.gz) |
| 38 | 43 | z3 | 107,023 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/z3.r3.fetch.log.gz) · [stock](logs/colo1/z3.r3.stock.log.gz) · [patched](logs/colo1/z3.r3.patched.log.gz) |
| 39 | 44 | c-ares | 106,513 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/c-ares.c8.fetch.log.gz) · [stock](logs/colo1/c-ares.c8.stock.log.gz) · [patched](logs/colo1/c-ares.c8.patched.log.gz) |
| 40 | 46 | krb5 | 105,218 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 17 / 0 / 0 | 0 / 17 / 0 | [fetch](logs/colo1/krb5.resume.fetch.log.gz) · [stock](logs/colo1/krb5.resume.stock.log.gz) · [patched](logs/colo1/krb5.resume.patched.log.gz) |
| 41 | 47 | freetype | 105,013 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/freetype.resume.fetch.log.gz) · [stock](logs/colo1/freetype.resume.stock.log.gz) · [patched](logs/colo1/freetype.resume.patched.log.gz) |
| 42 | 49 | nbytes | 101,208 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/nbytes.resume.fetch.log.gz) · [stock](logs/colo1/nbytes.resume.stock.log.gz) · [patched](logs/colo1/nbytes.resume.patched.log.gz) |
| 43 | 50 | libssh2 | 101,197 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libssh2.resume.fetch.log.gz) · [stock](logs/colo1/libssh2.resume.stock.log.gz) · [patched](logs/colo1/libssh2.resume.patched.log.gz) |
| 44 | 51 | sdl3 | 100,947 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/sdl3.resume.fetch.log.gz) · [stock](logs/colo1/sdl3.resume.stock.log.gz) · [patched](logs/colo1/sdl3.resume.patched.log.gz) |
| 45 | 52 | bzip2 | 99,825 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/bzip2.c8.fetch.log.gz) · [stock](logs/colo1/bzip2.c8.stock.log.gz) · [patched](logs/colo1/bzip2.c8.patched.log.gz) |
| 46 | 53 | libyaml | 99,353 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libyaml.c8.fetch.log.gz) · [stock](logs/colo1/libyaml.c8.stock.log.gz) · [patched](logs/colo1/libyaml.c8.patched.log.gz) |
| 47 | 54 | libx11 | 97,330 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 2 / 0 / 0 | 0 / 2 / 0 | [fetch](logs/colo1/libx11.resume.fetch.log.gz) · [stock](logs/colo1/libx11.resume.stock.log.gz) · [patched](logs/colo1/libx11.resume.patched.log.gz) |
| 48 | 56 | mpg123 | 94,207 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 5 / 0 / 0 | 0 / 5 / 0 | [fetch](logs/colo1/mpg123.resume.fetch.log.gz) · [stock](logs/colo1/mpg123.resume.stock.log.gz) · [patched](logs/colo1/mpg123.resume.patched.log.gz) |
| 49 | 59 | libgit2 | 91,765 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libgit2.resume.fetch.log.gz) · [stock](logs/colo1/libgit2.resume.stock.log.gz) · [patched](logs/colo1/libgit2.resume.patched.log.gz) |
| 50 | 60 | json-c | 91,444 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/json-c.c8.fetch.log.gz) · [stock](logs/colo1/json-c.c8.stock.log.gz) · [patched](logs/colo1/json-c.c8.patched.log.gz) |
| 51 | 61 | libxrender | 90,530 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libxrender.resume.fetch.log.gz) · [stock](logs/colo1/libxrender.resume.stock.log.gz) · [patched](logs/colo1/libxrender.resume.patched.log.gz) |
| 52 | 64 | sdl2-compat | 89,441 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/sdl2-compat.resume.fetch.log.gz) · [stock](logs/colo1/sdl2-compat.resume.stock.log.gz) · [patched](logs/colo1/sdl2-compat.resume.patched.log.gz) |
| 53 | 65 | yt-dlp | 87,753 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 45 / 0 / 0 | 0 / 45 / 0 | [fetch](logs/colo1/yt-dlp.resume.fetch.log.gz) · [stock](logs/colo1/yt-dlp.resume.stock.log.gz) · [patched](logs/colo1/yt-dlp.resume.patched.log.gz) |
| 54 | 66 | cairo | 86,469 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 5 / 0 / 0 | 0 / 5 / 0 | [fetch](logs/colo1/cairo.resume.fetch.log.gz) · [stock](logs/colo1/cairo.resume.stock.log.gz) · [patched](logs/colo1/cairo.resume.patched.log.gz) |
| 55 | 67 | abseil | 86,262 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 96 / 0 / 0 | 0 / 96 / 0 | [fetch](logs/colo1/abseil.resume.fetch.log.gz) · [stock](logs/colo1/abseil.resume.stock.log.gz) · [patched](logs/colo1/abseil.resume.patched.log.gz) |
| 56 | 68 | libuv | 85,162 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libuv.resume.fetch.log.gz) · [stock](logs/colo1/libuv.resume.stock.log.gz) · [patched](logs/colo1/libuv.resume.patched.log.gz) |
| 57 | 69 | libtiff | 84,712 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 2 / 0 / 0 | 0 / 2 / 0 | [fetch](logs/colo1/libtiff.resume.fetch.log.gz) · [stock](logs/colo1/libtiff.resume.stock.log.gz) · [patched](logs/colo1/libtiff.resume.patched.log.gz) |
| 58 | 70 | rust | 84,353 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 0 / 2 / 0 | 0 / 2 / 0 | [fetch](logs/colo1/rust.r3.fetch.log.gz) · [stock](logs/colo1/rust.r3.stock.log.gz) · [patched](logs/colo1/rust.r3.patched.log.gz) |
| 59 | 71 | lame | 84,316 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 0 / 1 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/lame.resume.fetch.log.gz) · [stock](logs/colo1/lame.resume.stock.log.gz) · [patched](logs/colo1/lame.resume.patched.log.gz) |
| 60 | 72 | gnutls | 84,255 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 2 / 0 / 0 | 0 / 2 / 0 | [fetch](logs/colo1/gnutls.resume.fetch.log.gz) · [stock](logs/colo1/gnutls.resume.stock.log.gz) · [patched](logs/colo1/gnutls.resume.patched.log.gz) |
| 61 | 73 | libksba | 83,528 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libksba.resume.fetch.log.gz) · [stock](logs/colo1/libksba.resume.stock.log.gz) · [patched](logs/colo1/libksba.resume.patched.log.gz) |
| 62 | 75 | python@3.14 | 82,454 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 74 / 0 / 0 | 0 / 74 / 0 | [fetch](logs/colo1/python-3.14.resume.fetch.log.gz) · [stock](logs/colo1/python-3.14.resume.stock.log.gz) · [patched](logs/colo1/python-3.14.resume.patched.log.gz) |
| 63 | 77 | x265 | 81,589 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/x265.r3.fetch.log.gz) · [stock](logs/colo1/x265.r3.stock.log.gz) · [patched](logs/colo1/x265.r3.patched.log.gz) |
| 64 | 78 | libvmaf | 80,645 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libvmaf.r3.fetch.log.gz) · [stock](logs/colo1/libvmaf.r3.stock.log.gz) · [patched](logs/colo1/libvmaf.r3.patched.log.gz) |
| 65 | 79 | gcc | 78,458 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 23 / 0 / 0 | 23 / 0 / 0 | [fetch](logs/colo1/gcc.resume.fetch.log.gz) · [stock](logs/colo1/gcc.resume.stock.log.gz) · [patched](logs/colo1/gcc.resume.patched.log.gz) |
| 66 | 81 | giflib | 76,361 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/giflib.r3.fetch.log.gz) · [stock](logs/colo1/giflib.r3.stock.log.gz) · [patched](logs/colo1/giflib.r3.patched.log.gz) |
| 67 | 82 | hdrhistogram_c | 75,981 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/hdrhistogram_c.r3.fetch.log.gz) · [stock](logs/colo1/hdrhistogram_c.r3.stock.log.gz) · [patched](logs/colo1/hdrhistogram_c.r3.patched.log.gz) |
| 68 | 83 | libtool | 74,381 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libtool.r3.fetch.log.gz) · [stock](logs/colo1/libtool.r3.stock.log.gz) · [patched](logs/colo1/libtool.r3.patched.log.gz) |
| 69 | 84 | webp | 74,220 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 5 / 0 / 0 | 0 / 5 / 0 | [fetch](logs/colo1/webp.r3.fetch.log.gz) · [stock](logs/colo1/webp.r3.stock.log.gz) · [patched](logs/colo1/webp.r3.patched.log.gz) |
| 70 | 85 | libnghttp3 | 74,153 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libnghttp3.c11.fetch.log.gz) · [stock](logs/colo1/libnghttp3.c11.stock.log.gz) · [patched](logs/colo1/libnghttp3.c11.patched.log.gz) |
| 71 | 86 | dbus | 73,461 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/dbus.c11.fetch.log.gz) · [stock](logs/colo1/dbus.c11.stock.log.gz) · [patched](logs/colo1/dbus.c11.patched.log.gz) |
| 72 | 87 | libedit | 72,199 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libedit.c8.fetch.log.gz) · [stock](logs/colo1/libedit.c8.stock.log.gz) · [patched](logs/colo1/libedit.c8.patched.log.gz) |
| 73 | 88 | libngtcp2 | 71,080 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 2 / 0 / 0 | 0 / 2 / 0 | [fetch](logs/colo1/libngtcp2.c11.fetch.log.gz) · [stock](logs/colo1/libngtcp2.c11.stock.log.gz) · [patched](logs/colo1/libngtcp2.c11.patched.log.gz) |
| 74 | 89 | pango | 70,724 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 0 / 3 / 0 | 0 / 3 / 0 | [fetch](logs/colo1/pango.c11.fetch.log.gz) · [stock](logs/colo1/pango.c11.stock.log.gz) · [patched](logs/colo1/pango.c11.patched.log.gz) |
| 75 | 91 | curl | 69,449 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/curl.c11.fetch.log.gz) · [stock](logs/colo1/curl.c11.stock.log.gz) · [patched](logs/colo1/curl.c11.patched.log.gz) |
| 76 | 92 | libomp | 68,328 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 3 / 0 / 0 | 0 / 3 / 0 | [fetch](logs/colo1/libomp.c11.fetch.log.gz) · [stock](logs/colo1/libomp.c11.stock.log.gz) · [patched](logs/colo1/libomp.c11.patched.log.gz) |
| 77 | 93 | imagemagick | 68,327 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 134 / 0 / 0 | 0 / 134 / 0 | [fetch](logs/colo1/imagemagick.r3.fetch.log.gz) · [stock](logs/colo1/imagemagick.r3.stock.log.gz) · [patched](logs/colo1/imagemagick.r3.patched.log.gz) |
| 78 | 94 | poppler | 67,913 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 3 / 0 / 0 | 0 / 3 / 0 | [fetch](logs/colo1/poppler.r3.fetch.log.gz) · [stock](logs/colo1/poppler.r3.stock.log.gz) · [patched](logs/colo1/poppler.r3.patched.log.gz) |
| 79 | 95 | svt-av1 | 67,761 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/svt-av1.c11.fetch.log.gz) · [stock](logs/colo1/svt-av1.c11.stock.log.gz) · [patched](logs/colo1/svt-av1.c11.patched.log.gz) |
| 80 | 96 | libgpg-error | 66,970 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libgpg-error.c11.fetch.log.gz) · [stock](logs/colo1/libgpg-error.c11.stock.log.gz) · [patched](logs/colo1/libgpg-error.c11.patched.log.gz) |
| 81 | 97 | p11-kit | 66,779 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 3 / 0 / 0 | 0 / 3 / 0 | [fetch](logs/colo1/p11-kit.c11.fetch.log.gz) · [stock](logs/colo1/p11-kit.c11.stock.log.gz) · [patched](logs/colo1/p11-kit.c11.patched.log.gz) |
| 82 | 98 | coreutils | 65,619 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/coreutils.c11.fetch.log.gz) · [stock](logs/colo1/coreutils.c11.stock.log.gz) · [patched](logs/colo1/coreutils.c11.patched.log.gz) |
| 83 | 99 | graphite2 | 64,992 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/graphite2.c11.fetch.log.gz) · [stock](logs/colo1/graphite2.c11.stock.log.gz) · [patched](logs/colo1/graphite2.c11.patched.log.gz) |
| 84 | 100 | gettext | 64,941 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 6 / 0 / 0 | 0 / 6 / 0 | [fetch](logs/colo1/gettext.r3.fetch.log.gz) · [stock](logs/colo1/gettext.c11.stock.log.gz) · [patched](logs/colo1/gettext.r3.patched.log.gz) |
| 85 | 101 | libgcrypt | 64,808 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libgcrypt.r3.fetch.log.gz) · [stock](logs/colo1/libgcrypt.r3.stock.log.gz) · [patched](logs/colo1/libgcrypt.r3.patched.log.gz) |
| 86 | 103 | libxcrypt | 62,830 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 0 / 1 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libxcrypt.r3.fetch.log.gz) · [stock](logs/colo1/libxcrypt.r3.stock.log.gz) · [patched](logs/colo1/libxcrypt.r3.patched.log.gz) |
| 87 | 104 | libxext | 61,624 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libxext.r3.fetch.log.gz) · [stock](logs/colo1/libxext.r3.stock.log.gz) · [patched](logs/colo1/libxext.r3.patched.log.gz) |
| 88 | 105 | isl | 59,697 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/isl.r3.fetch.log.gz) · [stock](logs/colo1/isl.r3.stock.log.gz) · [patched](logs/colo1/isl.r3.patched.log.gz) |
| 89 | 106 | util-linux | 59,634 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 6 / 0 / 0 | 0 / 6 / 0 | [fetch](logs/colo1/util-linux.r3.fetch.log.gz) · [stock](logs/colo1/util-linux.r3.stock.log.gz) · [patched](logs/colo1/util-linux.r3.patched.log.gz) |
| 90 | 107 | libxcb | 59,404 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 29 / 0 / 0 | 0 / 29 / 0 | [fetch](logs/colo1/libxcb.r3.fetch.log.gz) · [stock](logs/colo1/libxcb.r3.stock.log.gz) · [patched](logs/colo1/libxcb.r3.patched.log.gz) |
| 91 | 111 | aws-c-s3 | 58,076 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/aws-c-s3.r3.fetch.log.gz) · [stock](logs/colo1/aws-c-s3.r3.stock.log.gz) · [patched](logs/colo1/aws-c-s3.r3.patched.log.gz) |
| 92 | 112 | ollama | 57,640 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 21 / 0 / 0 | 0 / 21 / 0 | [fetch](logs/colo1/ollama.r3-repair.fetch.log.gz) · [stock](logs/colo1/ollama.r3.stock.log.gz) · [patched](logs/colo1/ollama.r3-repair.patched.log.gz) |
| 93 | 114 | mpfr | 57,144 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/mpfr.r3.fetch.log.gz) · [stock](logs/colo1/mpfr.r3.stock.log.gz) · [patched](logs/colo1/mpfr.r3.patched.log.gz) |
| 94 | 115 | libmpc | 56,812 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libmpc.r3.fetch.log.gz) · [stock](logs/colo1/libmpc.r3.stock.log.gz) · [patched](logs/colo1/libmpc.r3.patched.log.gz) |
| 95 | 116 | openjdk | 56,681 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 0 / 38 / 0 | 0 / 38 / 0 | [fetch](logs/colo1/openjdk.r3.fetch.log.gz) · [stock](logs/colo1/openjdk.r3.stock.log.gz) · [patched](logs/colo1/openjdk.r3.patched.log.gz) |
| 96 | 117 | libvpx | 56,597 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libvpx.r3.fetch.log.gz) · [stock](logs/colo1/libvpx.r3.stock.log.gz) · [patched](logs/colo1/libvpx.r3.patched.log.gz) |
| 97 | 118 | libxdmcp | 56,034 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libxdmcp.c8.fetch.log.gz) · [stock](logs/colo1/libxdmcp.c8.stock.log.gz) · [patched](logs/colo1/libxdmcp.c8.patched.log.gz) |
| 98 | 119 | pixman | 55,852 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/pixman.r3.fetch.log.gz) · [stock](logs/colo1/pixman.r3.stock.log.gz) · [patched](logs/colo1/pixman.r3.patched.log.gz) |
| 99 | 120 | libpq | 55,605 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 5 / 0 / 0 | 0 / 5 / 0 | [fetch](logs/colo1/libpq.r3.fetch.log.gz) · [stock](logs/colo1/libpq.r3.stock.log.gz) · [patched](logs/colo1/libpq.r3.patched.log.gz) |
| 100 | 121 | libxau | 55,566 | colo1 | All six pass | OK / OK / OK | OK / OK / OK | 1 / 0 / 0 | 0 / 1 / 0 | [fetch](logs/colo1/libxau.c8.fetch.log.gz) · [stock](logs/colo1/libxau.c8.stock.log.gz) · [patched](logs/colo1/libxau.c8.patched.log.gz) |

## Coverage and cleanup

Colo1’s lowest logged free-space readings were 20.14 GiB on / and 62.20 GiB on /work. The runner logged 39 guard observations across all runner processes. The earlier continuation held starts below 30 GiB on / or 60 GiB on /work, or above 85 °C CPU package temperature. It allowed up to two continuous hours for disk space to recover. The final round held starts below 15 GiB on / or 60 GiB on /work, or above 85 °C CPU package temperature, and waited for recovery within the wall-clock budget. The runner used a read-only Docker root and put the writable Homebrew prefix, bottle staging, kegs and temporary directories in disposable workspaces on /work.

The results cover the commands and load paths exercised by the pinned formula recipes. The inventories include formulae that call other linkers and formulae that bundle prebuilt components.

The study containers, image, kegs and build caches were removed from colo1 after their results and logs were saved.

[colo1 final-round log](logs/colo1/runner-r3.log.gz) · [colo1 Ollama retry](logs/colo1/runner-r3-repair.log.gz) · [colo1 final-round cleanup](logs/colo1/cleanup-r3.log.gz) · [colo1 continuation log](logs/colo1/runner-resume.log.gz) · [colo1 continuation cleanup](logs/colo1/cleanup-resume.log.gz) · [colo1 original runner log](logs/colo1/runner.log.gz) · [colo1 original cleanup](logs/colo1/cleanup.log.gz) · [colo2 runner log](logs/colo2/supervisor.log.gz) · [colo2 cleanup verification](logs/colo2/cleanup.log.gz)
