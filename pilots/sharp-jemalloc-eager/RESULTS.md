# Sharp PR #4684 jemalloc verification

**READY.** Eager binding preserves jemalloc detection and the startup concurrency default. The patched linux-x64 addon loaded cleanly with jemalloc absent. [PR #4684](https://github.com/lovell/sharp/pull/4684)

## Runtime checks

| Platform | Addon | jemalloc at startup | `_isUsingJemalloc()` | `sharp.concurrency()` | Load + JPEG |
| --- | --- | --- | --- | ---: | --- |
| linux-x64 | Stock | Absent | `false` | 1 | OK |
| linux-x64 | Patched | Absent | `false` | 1 | OK |
| linux-x64 | Stock | `LD_PRELOAD` | `true` | 6 | OK |
| linux-x64 | Patched | `LD_PRELOAD` | `true` | 6 | OK |
| linux-x64 | Stock | Node `DT_NEEDED` | `true` | 6 | OK |
| linux-x64 | Patched | Node `DT_NEEDED` | `true` | 6 | OK |
| linuxmusl-x64 | Stock | Absent | `false` | 6 | OK |
| linuxmusl-x64 | Patched | Absent | `false` | 6 | OK |
| linuxmusl-x64 | Stock | `LD_PRELOAD` | `true` | 6 | OK |
| linuxmusl-x64 | Patched | `LD_PRELOAD` | `true` | 6 | OK |

I ran each row in a fresh Node process with six CPUs available and cleared `LD_BIND_NOW`, `MALLOC_ARENA_MAX` and `VIPS_CONCURRENCY`. I loaded `require('sharp')`, called `_isUsingJemalloc()` on the native module loaded by sharp and read the initial `sharp.concurrency()` before any setter or image operation. Each process verified the addon and libvips mappings and resized an image to a JPEG that sharp read back. Sharp sets concurrency to 1 on glibc when `MALLOC_ARENA_MAX` is unset and the detector returns `false`. The musl startup path does not use the detector to choose concurrency. [glibc probes](logs/probes-glibc.log) · [musl probes](logs/probes-musl.log) · [Startup logic](https://github.com/lovell/sharp/blob/77c496f412bc5263c121124ffe3802bf9326ba2d/lib/utility.mjs#L160-L170)

On glibc, `LD_DEBUG=bindings` showed Node's `malloc` binding to libc in the absent runs and to Debian's `libjemalloc.so.2` in both present modes. It also showed each addon's `mallctl` binding to jemalloc when present. For the direct-dependency mode I added `DT_NEEDED` with `patchelf --add-needed` to a temporary copy of Node and cleared `LD_PRELOAD`. The published linux-x64 addon matched the rebuilt stock addon's results in all three modes. On musl, a diagnostic addon used `dladdr(malloc)` to confirm the `malloc` provider changed from musl to Alpine's `libjemalloc.so.2` when preloaded. [glibc loader traces and published control](logs/probes-glibc.log) · [musl allocator check](logs/probes-musl.log)

`npm run test-unit` passed all 1,870 upstream tests in each of eight runs covering both builds on both platforms with jemalloc absent and preloaded. The direct-dependency mode and published glibc control ran the detection, concurrency and JPEG checks. [Suite summaries](logs/suites.log)

## ELF evidence

| Platform | Addon | `GNU_RELRO` | Immediate binding | `mallctl` in `.rela.dyn` | `mallctl` in `.dynsym` |
| --- | --- | --- | --- | --- | --- |
| linux-x64 | Stock | Yes | No | `R_X86_64_GLOB_DAT` at `0x38f08` | `NOTYPE WEAK DEFAULT UND` |
| linux-x64 | Patched | Yes | `BIND_NOW`, `FLAGS_1 NOW` | `R_X86_64_GLOB_DAT` at `0x39f20` | `NOTYPE WEAK DEFAULT UND` |
| linuxmusl-x64 | Stock and patched | Yes | `BIND_NOW`, `FLAGS_1 NOW` | `R_X86_64_GLOB_DAT` at `0x49f78` | `NOTYPE WEAK DEFAULT UND` |

I checked `readelf -Wl`, `-Wd`, `-Wr` and `--dyn-syms`. The loader processes `mallctl`'s `GLOB_DAT` relocation when it loads the addon, including under lazy PLT binding. Its GOT entry is zero if the weak symbol has no definition and holds the symbol address if jemalloc supplies it. The C++ detector only checks that address for null. The glibc patch enables eager PLT binding while preserving this relocation and symbol binding. The musl binaries were byte-identical and both already had immediate binding. [glibc ELF dumps](logs/probes-glibc.log) · [musl ELF dumps](logs/probes-musl.log) · [Detector source](https://github.com/lovell/sharp/blob/77c496f412bc5263c121124ffe3802bf9326ba2d/src/utilities.cc#L258-L266)

## Builds and contribution policy

- I rebuilt sharp 0.35.6 at `c9234b9b5c8a70b272a5468b008a2c86558039c0`, then applied the one-line `src/binding.gyp` change from `77c496f412bc5263c121124ffe3802bf9326ba2d` and rebuilt with the same dependencies. I ran `npm install --ignore-scripts`, `npm run build:dist` and `SHARP_IGNORE_GLOBAL_LIBVIPS=1 npm run build` in Docker. I placed each compiled addon at the normal `@img/sharp-*` package path and used the same published `@img/sharp-libvips-*` 1.3.5 package for each pair. [Patch](patch.diff) · [glibc build log](logs/build-glibc.log) · [musl build log](logs/build-musl.log)
- I used Node 22.21.1 on Debian Bookworm with glibc 2.36, GCC 12.2.0 and `libjemalloc2` 5.3.0-1, and Node 22.16.0 on Alpine 3.20 with musl 1.2.5-r4, GCC 13.2.1 and jemalloc 5.3.0-r4. The Debian rebuilds use a different compiler from the earlier Rocky CI-image rebuilds. The published glibc control covers the released baseline. [glibc build log](logs/build-glibc.log) · [musl build log](logs/build-musl.log) · [Alpine package versions](logs/probes-musl.log)
- The pull request commit is `77c496f412bc5263c121124ffe3802bf9326ba2d` in `../sharp-libvips/upstream-sharp`, authored by `Dickson <dickson.wu654@gmail.com>` with no co-author trailer or signature. [Patch](patch.diff)
- Sharp's contribution guide allows AI-assisted exploration and small code samples. It asks contributors to write PR descriptions and comments in their own words and to understand and take responsibility for submitted code. I found no CLA or DCO sign-off requirement in the checked guide, PR template or workflows.[Contributing guide](https://github.com/lovell/sharp/blob/c9234b9b5c8a70b272a5468b008a2c86558039c0/.github/CONTRIBUTING.md#ai-contribution-policy)
