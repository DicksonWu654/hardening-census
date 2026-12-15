# Parcel watcher x64 glibc pilot evidence

Run on 12 December 2026 UTC under `pilots/parcel`. The comparison is current master, the same source with the one-file release workflow patch, and the registry's `@parcel/watcher-linux-x64-glibc@2.6.0`.

## Inputs and toolchain

| Input | Resolved version or identity |
| --- | --- |
| Watcher source | Master `b46c53feb075c9dfd2c87d2183eb259df384d90b`. Both registry manifests report the same `gitHead`. |
| Builder | Workflow image `ghcr.io/prebuild/almalinux-devtoolset11:2.3.1`, which specifies a tag. Resolved and pulled as `sha256:804189d37b9dc41785f6f6ed7920189ac028422a38c057f4be372095a971f040` for linux/amd64. Image revision `764abbca662a4cf68fe7c25f4cbd22a6d3f9afb2`. AlmaLinux 8.10, glibc 2.28. |
| Build runtime | Node 18.20.8, npm 10.8.2, Node 18.0.0 headers, Yarn 1.22.22, prebuildify 6.0.1, node-addon-api 7.0.0. |
| GYP and compilers | npm-bundled node-gyp **10.1.0**, Python 3.11.9, GCC 11.2.1 20220127 (Red Hat 11.2.1-9), GNU ld and strip 2.36.1-4.el8_6.alma.1, GNU Make 4.3. |
| Suite and packing image | Pre-existing `debian@sha256:ab3b3c8c5159eebfca4376430132d53c4d425f869c765ecbe47177a030da575d`, linux/amd64, Debian 13.8, glibc 2.41. Pack/install npm 10.8.2. |
| Suite dependencies | Repo-locked Mocha 9.1.1 and fs-extra 10.0.0. Watchman release asset `v2024.01.22.00` reports `20240121.093135.0`. Workflow's Ubuntu libssl1.1 `1.1.1f-1ubuntu2.24` was extracted only inside the suite container. |
| Runtime binaries | Official linux-x64 Node 10.0.0 (declared minimum), Node 26.15.0 Lithium (current LTS), plus Node 10.16.3, 10.17.0 and 14.0.0 to probe the old-runtime failure. Node 26 needed Alma RPM `libatomic-8.5.0-31.el8_10.alma.1.x86_64`. Its `libatomic.so.1` was supplied to both runtime images. |
| Measurement host | AMD Ryzen 9 7950X3D, x86-64, Linux 6.8.0-151-generic, Docker 29.8.1, GNU readelf and objdump 2.42. |

[Release workflow](https://github.com/parcel-bundler/watcher/blob/b46c53feb075c9dfd2c87d2183eb259df384d90b/.github/workflows/release.yml) · [Image resolution](logs/parcel-image-index.txt) · [Image config](logs/parcel-image-config.txt) · [Setup and package versions](logs/parcel-prepare.txt) · [libatomic](logs/parcel-alma-libatomic.txt) · [Node checksums](logs/parcel-node-downloads.txt) · [Additional Node checksums](logs/parcel-node-boundary-downloads.txt)

| Input file | SHA-256 |
| --- | --- |
| GitHub codeload master snapshot | `c1a388e0eeb8f0b93742f4960ec3df7b0bff18b53cb32d7a5bad175821731bd5` |
| Upstream `.github/workflows/release.yml` | `b79c47ef7114de75a0fac649a6e4ad92c708d23714d10501e44fce1c9e22a575` |
| `yarn.lock` | `c614e0372b8c35e1f077b5d69ae127b295df810eec9ddf94a1984e9314914fcd` |
| Published top-level `@parcel/watcher@2.6.0` tarball | `ab42807be3df24a12d01e31568a7e61def1a4bee636a7c60a397319eff677e95` |
| `node-v18.0.0-headers.tar.gz` | `3c7b18da62c175e9e4767f2911a0ec002f3b7bdac38f0d3bb1c5405acded1b86` |
| Watchman Linux release zip | `b5c3ffa311b3cb321180efbd89268fc8d450443d79732fa308721240ef575192` |
| Ubuntu `libssl1.1_1.1.1f-1ubuntu2.24_amd64.deb` | `7cf39d70a639017d1dd7c8d36daa2258063608688e449fddf40ffdd46f992a78` |
| Alma `libatomic.so.1` | `2fb42121f589bfce1a0efca55c0b441cabee5827d71d622c45eed59a68af7fad` |
| Parcel watch fixture npm lockfile | `872992f0966638f52e12375fb6e026216ccef40447559fc5b64332622f66305e` |

Source lookup used `git ls-remote https://github.com/parcel-bundler/watcher.git refs/heads/master 'refs/tags/v2.6.0*'`. Downloads used HTTPS and `curl -fsSL --retry 2 -A hardening-census/0.1` against codeload, npm, and nodejs.org. The source archive was listed with `tar -tzf`. The two npm downloads were verified against both the registry's SHA-1 and SRI SHA-512, and the official Node downloads against release `SHASUMS256.txt`. Published platform SRI is `sha512-ulGE6x6Oz6iAwg75T8YQSoguBWasniIbX+QWpaYPcCnDOpdWX3k+4xbEYPZVLxOuoJI+svJJPD3sEj8G7lrQ3A==`. [Refs](logs/parcel-refs.txt) · [Source members](logs/parcel-source-members.txt) · [Platform manifest](logs/parcel-registry-platform.json) · [Top-level manifest](logs/parcel-registry-top.json)

## Build and installation

Disk space was checked with `df -h /` and `df -B1 --output=avail /` before pulling or compiling. The cutoff was 90 GiB. The builder pull began with 114 GiB free, and the native build checks showed 109 GiB for each lane.

```sh
docker buildx imagetools inspect ghcr.io/prebuild/almalinux-devtoolset11:2.3.1
docker pull --platform linux/amd64 ghcr.io/prebuild/almalinux-devtoolset11@sha256:804189d37b9dc41785f6f6ed7920189ac028422a38c057f4be372095a971f040
microdnf install git tar -y
corepack enable
yarn --frozen-lockfile --ignore-scripts --network-concurrency 8
```

The dependency fetch ran in the pinned image. The separate builds ran as root in that image with `--rm --pull=never --network=none`, Node 18.20.8 first on PATH, a locally verified header tarball via `npm_config_tarball`, and `PREBUILD_LIBC=glibc V=1 LC_ALL=C`. Both builds used a clean `build/` and `prebuilds/` at the same source path. Corepack cached Yarn during dependency setup and added its package-manager selector to the scratch manifest. The offline builds used the Corepack 0.32.0 shim from the selected Node distribution and the same Yarn payload. The staged npm manifest came from the pristine snapshot.

```sh
strace -f -s 65535 -e trace=execve -o /p/baseline-execve.txt yarn prebuild --arch x64 -t 18.0.0
strace -f -s 65535 -e trace=execve -o /p/candidate-execve.txt yarn prebuild --arch x64 -t 18.0.0
```

Baseline `LDFLAGS` was unset. For the candidate, the patched step's Bash command wrote `LDFLAGS=-Wl,-z,relro,-z,now` into `GITHUB_ENV`, then the replay exported that value for the prebuild step. GYP uses `LDFLAGS.target ?= $(LDFLAGS)` in `cmd_solink_module`. The trace confirms Yarn found npm's `bin/node-gyp-bin/node-gyp` shim, which ran npm's `node_modules/node-gyp/bin/node-gyp.js rebuild --target=18.0.0 --devdir=/tmp/prebuildify/node --arch=x64 --release`. Its own output reports 10.1.0 for both lanes.

The 11 successful C++ compile argument lists were identical, including `-O3` and `-fstack-protector-strong`. The expanded candidate `g++` link gained exactly `-Wl,-z,relro,-z,now`. The successful `ld` `execve` contains `"-z", "relro", "-z", "now"` before the soname arguments. The timing under strace was 32.033 s baseline and 37.743 s candidate, with 24.672 s and 25.056 s total CPU time respectively. These single observations do not isolate a build time cost.

[Patch](logs/parcel-release.patch) · [Exact link argument comparison](logs/parcel-argv-comparison.txt) · [Baseline compiler and linker execve](logs/parcel-baseline-execve.txt) · [Candidate compiler and linker execve](logs/parcel-candidate-execve.txt) · [Baseline build](logs/parcel-build-baseline.txt) · [Candidate build](logs/parcel-build-candidate.txt)

For single-lane packaging, the replay executed the upstream `buildNode` function with `{platform:"linux",arch:"x64",libc:"glibc"}`, its original package manifest and license, and each staged `prebuilds/linux-x64/@parcel+watcher.glibc.node`. It ran `npm pack --ignore-scripts --offline --pack-destination` and installed that archive and the verified registry top-level package via `npm install --offline --ignore-scripts --omit=optional --no-package-lock --no-audit --no-fund` plus the four repo-locked runtime dependencies. The archive member extracted with `tar -xOzf … package/watcher.node` and the installed binary matched the corresponding prebuild byte-for-byte. The installed top-level package had neither a `build/` nor a `prebuilds/` directory. The platform addon was loaded from its npm package path and hashed in the runtime traces. [Packaging output](logs/parcel-pack.txt)

## Artifacts and ELF checks

| Lane | `watcher.node` bytes | Platform tarball bytes | `watcher.node` SHA-256 | Platform tarball SHA-256 |
| --- | ---: | ---: | --- | --- |
| Published | 523,152 | 202,239 | `f5a86a5231fb33c6c1830649eafd2c9e72647edb45aad753148d08cee6a42dea` | `71577edb66f1f63e7b8b9c47cb69347bb9724b2a2ce9c9a1bd47ea985a9777c9` |
| Baseline | 523,152 | 202,244 | `f5a86a5231fb33c6c1830649eafd2c9e72647edb45aad753148d08cee6a42dea` | `7f0bd9d764b1618f5c7217f05f58751719e2d411ca10f478b1c1b8177bdc9574` |
| Candidate | 523,400 | 202,237 | `6de961a1202c06ebccdcdf1e02fc3599e51791ce2ab0bd6d41a60c1dda1d7c05` | `b5d98dc2ea66afb2463f954429fc291424394f83ae9a5e06232b9b642e9c34cd` |

```sh
cmp artifacts/baseline/watcher.node artifacts/published/watcher.node
sha256sum -c artifacts/SHA256SUMS
readelf -lWdVn "$artifact"
readelf -SW "$artifact"
objdump -pT "$artifact"
objdump -R "$artifact"
```

| Marker | Published and baseline | Candidate |
| --- | --- | --- |
| `PT_GNU_RELRO` virtual interval | `[0x7de48, 0x7f000)`, with `.got.plt` starting at `0x7f000` | `[0x7df68, 0x80000)`, enclosing merged `.got` at `[0x7ece8, 0x7fff0)` |
| Binding | Lazy, no NOW dynamic flags | `DT_FLAGS BIND_NOW` and `DT_FLAGS_1 NOW` |
| Stack and canary | `GNU_STACK RW` and undefined `__stack_chk_fail@GLIBC_2.4` | Same |
| `DT_NEEDED` in order | `libstdc++.so.6`, `libm.so.6`, `libgcc_s.so.1`, `libpthread.so.0`, `libc.so.6` | Same |
| Highest required version by namespace | `GLIBC_2.14`, `GLIBCXX_3.4.22`, `CXXABI_1.3.9`, `GCC_3.0` | Same, including the full per-library version-need records |
| RPATH and RUNPATH | Absent | Absent |

These are the addon's ELF requirements. The dynamic run on AlmaLinux covered glibc 2.28, and the Debian suite and watch workload used glibc 2.41. An installation on glibc 2.14 was outside the runtime matrix. [Published ELF](logs/parcel-elf-published.txt) · [Baseline ELF](logs/parcel-elf-baseline.txt) · [Candidate ELF](logs/parcel-elf-candidate.txt) · [Candidate sections](logs/parcel-sections-candidate.txt) · [Candidate dynamic symbols](logs/parcel-objdump-candidate.txt) · [Artifact manifest](artifacts/SHA256SUMS)

The three text members of the published and rebuilt platform tarballs match byte-for-byte. In `tar -tvzf`, the published archive records mode 0644 for `watcher.node` and the local packs record 0755. The replay stages directly from prebuildify output. Both modes were installable and the published and baseline addon bytes match. [Archive member hashes and modes](logs/parcel-archive-comparison.txt)

## Runtime coverage

All runtime checks ran in throwaway containers without network access. The LTS suite used private Linux namespaces with the same Debian image filesystem after Docker container starts stalled on the shared host. The runtime ran unprivileged with a read-only root filesystem and temporary writable mounts. The replay installs the two built platform packages independently alongside the unchanged registry top-level package with install scripts disabled. It copies the existing `test/` files under that installed package so their relative `require('../')` goes through its real loader. The API workload calls `writeSnapshot`, `subscribe`, `getEventsSince` and `unsubscribe` on a real inotify directory and checks that the live stream and snapshot each report the file creation.

```sh
node -r /inputs/guard.js /inputs/api-run.js
node -r /inputs/guard.js -p 'Object.keys(require("@parcel/watcher-linux-x64-glibc")).sort().join(",")'
node -r /inputs/guard.js /p/source/node_modules/mocha/bin/mocha --timeout 50000 --exit --reporter spec
```

On Node 26.15.0 the repo-locked Mocha CLI encounters a CommonJS/ES module error in its locked yargs entry point. The run driver calls the same Mocha 9.1.1 API with the same timeout and loads both unchanged upstream files. Watchman ran the upstream Linux release asset under its default priority.

The preloader records the absolute path and SHA-256 immediately before native loading. It checks the suite process and explicit API workloads against the selected binary. Absent fallback directories also constrain module resolution in the workers. Each platform package is exercised with the same top-level package, same versioned dependency inputs and same test files.

| Runtime and check | Baseline | Candidate |
| --- | --- | --- |
| Node 10.0.0 top-level API | `SyntaxError` at `err?.code` before reaching the binding | Same |
| Node 10.0.0 upstream Mocha suite | Loads test files, then stops at missing `worker_threads`. Mocha 9.1.1 also declares Node >=12 | Same |
| Node 10.0.0 direct platform import and snapshot or subscribe | Loader exits 127 on missing `napi_add_finalizer`, during module initialization | `dlopen` throws on missing `napi_call_threadsafe_function` before initialization, exits 1 |
| Node 10.0.0 direct platform import with `LD_BIND_NOW=1` | Same eager loader failure as candidate | Same |
| Node 10.16.3 and 10.17.0 under glibc 2.28 | Direct import, snapshot and subscribe/unsubscribe all pass. Top-level API hits the syntax error. | Same |
| Node 14.0.0 under glibc 2.28 | Top-level API and direct import pass | Same |
| Node 26.15.0 under glibc 2.28 and 2.41 | Top-level API and direct import pass | Same |
| Node 26.15.0 upstream Linux suite under glibc 2.41 | 143 passing | 143 passing |

The published binary gives the same Node 10.0.0 direct-import failure as the byte-identical baseline. `objdump -T` shows both addons require the same 49 `napi_*` imports, including four symbols absent from Node 10.0.0. They are `napi_add_finalizer`, `napi_call_threadsafe_function`, `napi_create_threadsafe_function` and `napi_release_threadsafe_function`. Both 10.16.3 and 10.17.0 export all four. The Node 10.0.0 failure therefore already exists on the published path, and eager binding changes the failure mode of the direct native load. Node 14.0.0 is the earliest tested runtime that passed the top-level API workload. [Node 10 baseline](logs/parcel-node10-baseline.txt) · [Node 10 candidate](logs/parcel-node10-candidate.txt) · [Raw published control](logs/parcel-node10-direct-raw.txt) · [Boundary runs](logs/parcel-node-boundary.txt) · [Node exports](logs/parcel-node-exports.txt) · [Alma baseline](logs/parcel-alma-baseline.txt) · [Alma candidate](logs/parcel-alma-candidate.txt)

[Baseline LTS suite](logs/parcel-node26-programmatic-baseline.txt) · [Candidate LTS suite](logs/parcel-node26-candidate-full.txt) · [Locked CLI failure](logs/parcel-node26-suite-baseline.txt)

## Cold require

Debian 13.8, Node 26.15.0, CPU 4, with the local platform packages installed on the same filesystem. Thirty two-process rounds alternated baseline-first and candidate-first. Each measurement starts a new Node process and times the first `require('@parcel/watcher')` inside it via `process.hrtime.bigint()`. The loaded native path is checked after the timed interval. Whole-child wall time includes spawning and Node startup. The runs reuse the OS page cache. The samples are noisy on this shared host, so the record includes quartiles, extrema and paired deltas.

| Metric | Baseline median | Candidate median | Baseline IQR | Candidate IQR | Median paired change |
| --- | ---: | ---: | ---: | ---: | ---: |
| First require | 8.291 ms | 8.125 ms | 7.279–8.756 ms | 6.870–8.997 ms | +0.028 ms |
| Whole child process | 34.910 ms | 34.012 ms | 32.085–37.555 ms | 31.268–37.563 ms | −1.428 ms |

The first-require paired differences are positive in 16 of 30 rounds. This run did not resolve a startup cost attributable to the linker change. Node 10.0.0 lacks a successful top-level import to time.  · [60 raw measurements](logs/parcel-cold.csv) · [Input binary hashes](logs/parcel-cold-identity.txt) · [Timing summary](logs/parcel-cold-summary.txt)

## Dependent Parcel watch

Parcel 2.16.4 and its `@parcel/fs` 2.16.4 dependency used the deduped top-level watcher 2.6.0. An offline copy of the fixture installed with `npm install --ignore-scripts --no-audit --no-fund --fetch-retries=2 --maxsockets=8` used the selected built addon. The same process produced a first bundle for a tiny HTML/JS entry and rebuilt after the input edit. Both lanes emitted the same initial and updated bundle hashes. The preloader logged the selected addon's path and digest. This is a dependent integration run. Its single build and rebuild times are descriptive.

```sh
NODE_OPTIONS=--require=/inputs/guard.js node node_modules/parcel/lib/bin.js watch src/index.html --no-cache --no-hmr --no-autoinstall --no-source-maps --dist-dir dist
```

[Fixture lockfile](logs/parcel-dependent-package-lock.json) · [Baseline watch](logs/parcel-watch-baseline.txt) · [Candidate watch](logs/parcel-watch-candidate.txt)

## Rebuild and runtime inputs

The original driver scripts are unavailable. The upstream workflow, exact inputs, staged-artifact checks, build commands and captured invocations above describe the comparison. The candidate workflow SHA-256 is `3ed2c91a886ae98cf49d098a4d7379db345bc7bfee8bec95fe2b47828f428370`. A local patch dry run and byte comparison verified that the retained patch regenerates the candidate workflow.

The namespace replay extracted the pinned Debian image's sole layer, with SHA-256 `40748add9f4f6f944f334cbfc286590d6e93f60fb06f6ee7ffa1b894080ad861`. It mounted the test inputs, installed platform packages, Node runtimes and Watchman dependencies into the root and ran the suite as UID and GID 1000. [Debian layer digest](logs/parcel-debian-layer-sha256.txt) · [Upstream workflow patch](logs/parcel-release.patch)

## Cleanup

The pilot scratch tree was removed and all six retained artifact hashes were verified. The host briefly fell below 90 GiB free during cleanup after the builds and tests. No subsequent pulls or builds ran. The pinned builder image and all pilot containers were removed. A final check found the scratch directory empty and 121 GiB free on /. The pre-existing Debian image was retained.
