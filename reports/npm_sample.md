# npm native package sample

## Census results

npm confirmed 24,984 of 24,999 unique names from 25,000 ranking rows. The 20,000-package universe ends at 342,563 weekly downloads. All 20,000 were inventoried. Of these, 773 ranked packages were associated with a scan artifact, 10 were source-only, 196 had PE or Mach-O with no qualifying ELF artifact, and 19,021 had no qualifying native package evidence. The manifest has 650 distinct artifacts, 405 of which contain x86-64 ELF.

| Mechanism | Ranked packages | Distinct artifacts |
| --- | ---: | ---: |
| `platform_package` | 290 | 166 |
| `prebuildify` | 42 | 42 |
| `prebuild-install` | 7 | 7 |
| `node-pre-gyp` | 0 | 0 |
| `@mapbox/node-pre-gyp` | 2 | 2 |
| `other_install_release` | 2 | 2 |
| `other_bundled_elf` | 431 | 431 |
| `source_only` | 10 | 0 |

The platform package count includes ranked wrappers and independently ranked tarball packages linked to those wrappers. The 166 platform artifacts have 155 distinct canonical parents. The manifest contains 11 install-time assets and 639 registry tarballs. Registry metadata supplied no repository URL for 17 artifacts. Download URLs remain in those rows.

The source-only packages are `cpu-features`, `dtrace-provider`, `unix-dgram`, `bigint-buffer`, `ttf2woff2`, `sleep`, `pprof`, `os-dns-native`, `sse4_crc32` and `libpq`.

## Scan coverage

At this intermediate checkpoint, the scanner emitted records for 410 of 650 manifest artifacts (63.08%). The resume file and scanner output agree on every completed artifact. The output contains 910 ELF, 167 Mach-O and 138 PE records and 196 bundled-library records. There were zero fetch errors and zero binary parse errors. The 98% coverage target requires 637 artifacts.

The run stopped with 240 artifacts pending when free space on the checkout filesystem fell below the required 60 GB floor. At verification, the checkout filesystem had 57.3 GB free and the npm scratch directory was empty.

## Sampling

The candidate pool came from the first 25 pages of the ecosyste.ms npm registry index ordered by downloads. The index reports last-month downloads. On 2026-12-10 UTC, the sampler used npm’s `last-week` endpoint to determine the completed seven-day window and pinned subsequent requests to 2026-12-03 through 2026-12-09, inclusive. It looked up unscoped names in batches of up to 128 and scoped names individually, then sorted confirmed weekly counts in descending order with package name breaking ties. Weekly ranks are relative to the ecosyste.ms candidate pool. [ecosyste.ms ranking](https://packages.ecosyste.ms/api/v1/registries/npmjs.org/packages?sort=downloads&order=desc&per_page=1000&page=1) · [npm downloads API](https://api.npmjs.org/downloads/point/last-week/lodash)

The sampler read latest-version registry metadata and inventoried registry tarballs by member magic. For platform wrappers it followed the declared optional dependency version and selected Linux x86-64 variants compatible with glibc. For install-time releases it resolved package metadata templates or inspected GitHub release listings, then checked the downloaded payload for x86-64 ELF. Numeric Node ABIs and N-API versions were sorted descending within their respective runtime. Standard platform tarballs and release assets targeted glibc. Registry artifacts classified as bundled ELF could contain any ELF architecture or libc. The scanner received all native-format members of each selected artifact, including PE and Mach-O files in multi-platform tarballs. Coverage of arbitrary custom installers and nested archives is limited to the explicitly supported mechanisms.

The manifest contains a row per distinct package, version and download URL. When a platform tarball also ranked independently, its manifest row records the platform wrapper as parent and retains the independently ranked package in `related_packages`. Package totals can overlap across mechanisms, and a parent can contribute multiple artifacts. Registry checks use the published integrity and SHA-1 when available. The sampler records the observed SHA-256 and compressed size for every artifact, including releases.

## Manual spot checks

I inspected these published archives or release assets as data and checked the package metadata, member paths and binary headers. The glibc and musl labels below reflect the publisher’s path names or platform metadata.

| Package at publication | Classification | Evidence in the published contents |
| --- | --- | --- |
| `esbuild@0.28.2` | `platform_package` | The parent lists `@esbuild/linux-x64@0.28.2` as an optional dependency. Its `package/bin/esbuild` starts with 64-bit x86 ELF magic. [Platform tarball](https://registry.npmjs.org/@esbuild/linux-x64/-/linux-x64-0.28.2.tgz) |
| `rollup@4.70.2` | `platform_package` | The parent pins `@rollup/rollup-linux-x64-gnu@4.70.2`. The platform package declares Linux, x64 and glibc and contains `package/rollup.linux-x64-gnu.node`. [Platform tarball](https://registry.npmjs.org/@rollup/rollup-linux-x64-gnu/-/rollup-linux-x64-gnu-4.70.2.tgz) |
| `sharp@0.35.6` | `platform_package` | The parent pins the Linux x64 addon and libvips as separate optional dependencies. The tarballs contain `package/lib/sharp-linux-x64-0.35.6.node` and `package/lib/libvips-cpp.so.8.18.8`. [Addon tarball](https://registry.npmjs.org/@img/sharp-linux-x64/-/sharp-linux-x64-0.35.6.tgz) · [libvips tarball](https://registry.npmjs.org/@img/sharp-libvips-linux-x64/-/sharp-libvips-linux-x64-1.3.5.tgz) |
| `bcrypt@6.0.0` | `prebuildify` | The package depends on `node-gyp-build` and carries both `package/prebuilds/linux-x64/bcrypt.glibc.node` and `bcrypt.musl.node` in that directory. [Registry tarball](https://registry.npmjs.org/bcrypt/-/bcrypt-6.0.0.tgz) |
| `better-sqlite3@13.2.0` | `prebuildify` | The registry tarball has flat `package/prebuilds/linux-x64.node` and `package/prebuilds/linuxmusl-x64.node` members. Both are ELF. [Registry tarball](https://registry.npmjs.org/better-sqlite3/-/better-sqlite3-13.2.0.tgz) |
| `sqlite3@6.0.1` | `prebuild-install` | The package declares `prebuild-install`. The selected Linux x64 release uses N-API v6 and contains `build/Release/node_sqlite3.node`. [Registry metadata](https://registry.npmjs.org/sqlite3/6.0.1) · [Release asset](https://github.com/TryGhost/node-sqlite3/releases/download/v6.0.1/sqlite3-v6.0.1-napi-v6-linux-x64.tar.gz) |
| `grpc-tools@1.13.1` | `@mapbox/node-pre-gyp` | The binary metadata resolves to `grpc-tools/v1.13.1/linux-x64.tar.gz`. The archive contains two ELF executables, `bin/protoc` and `bin/grpc_node_plugin`, and its filename is ABI-independent. [Registry metadata](https://registry.npmjs.org/grpc-tools/1.13.1) · [Release asset](https://node-precompiled-binaries.grpc.io/grpc-tools/v1.13.1/linux-x64.tar.gz) |
| `re2@1.27.2` | `other_install_release` | The install command invokes `install-from-cache` for `build/Release/re2.node`. The release listing includes Linux x64 Node ABIs 127, 137 and 147. The ABI 147 Brotli payload decodes to x86-64 ELF. [Registry metadata](https://registry.npmjs.org/re2/1.27.2) · [Release asset](https://github.com/uhop/node-re2/releases/download/1.27.2/linux-x64-147.br) |
| `@oven/bun-linux-x64@1.4.5` | `other_bundled_elf` | The registry tarball contains the x86-64 ELF executable `package/bin/bun`. [Registry tarball](https://registry.npmjs.org/@oven/bun-linux-x64/-/bun-linux-x64-1.4.5.tgz) |
| `cpu-features@0.0.10` | `source_only` | The tarball contains `mscdex-cpu-features-c6f574c/binding.gyp` and has no native-format file. Its install command calls `node-gyp rebuild`. [Registry tarball](https://registry.npmjs.org/cpu-features/-/cpu-features-0.0.10.tgz) |

## Reproduction

Run from `pipeline/`.

```sh
export TMPDIR="$(pwd -P)/../data/tmp"
nice -n 10 .venv/bin/python -I -B npm_sample.py
nice -n 10 .venv/bin/python -I -B npm_fetch.py --jobs 4
```

The sampler keeps the candidate pages, download counts, exact sampling dates and classifications under `logs/npm-sample/`. The fetcher verifies and reuses the manifest, appends scanner results to the shared JSONL outputs, and resumes from `data/results/done_npm.txt`. Fetch errors go to `data/results/fetch_errors_npm.jsonl`. The final release coverage is recorded in [the census](numbers.md#validation).

The scan began with four workers and resumed with two after the disk guard paused it at 152 artifacts. Available space on the checkout filesystem was checked before each batch against the 60 GB floor and its temporary-space reservation. To resume once the disk guard allows it, run the same fetch command. The ten direct archive inspections are recorded in `logs/npm-manual-spot-check.log`.
