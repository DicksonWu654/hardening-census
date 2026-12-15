# Attribution validation

The blinded review matched **27 of 30 root causes**, **24 of 30 tools**, and **29 of 30 toolchain-fixability labels**. All three fields matched for **21 of 30 packages**. Follow-up source checks upheld the shard labels for Faiss and Protobuf after identifying build overrides missed in the blinded pass.

| Field | Blinded agreement | 95% Wilson interval |
| --- | ---: | ---: |
| `root_cause` | 27/30 (90.00%) | 74.38%–96.54% |
| `tool` | 24/30 (80.00%) | 62.69%–90.49% |
| `fixable_by_toolchain` | 29/30 (96.67%) | 83.33%–99.41% |

## Method

The 12 attribution shards contained 300 distinct `(ecosystem, name)` pairs, 225 PyPI and 75 npm. With Python 3.12, I called `random.seed(4242)` and drew a full ordering with `random.sample(sorted(keys), len(keys))`. I reserved the first six npm pairs and the first six pairs in the same ordering whose shard root cause differed from `toolchain_default`. Membership in both quotas counted once. I filled the remaining positions in draw order. The final sample contained 21 PyPI packages, nine npm packages, and eight shard rows outside `toolchain_default`. The Wilson intervals describe the unweighted sample agreement. The quotas and repeated release pipelines limit what the intervals say about agreement across the full frame.

The sampling script read shard root causes only to enforce eligibility and exposed neither stratum membership nor existing labels in the review files. I used registry source metadata and the attribution input's artifact and ELF data for the independent review. I wrote 30 judgments and their evidence before opening the sampled shard rows. The frozen record's SHA-256 was `dafb67d6917c4aded282a6e7bc4dd3a476fd676a3b9b633f5ffdc41b7aa02b65`. Before comparison I checked this digest and all 12 original shard digests, and joined the labels by ecosystem, name and version.

The brief specifies tool names explicitly for `toolchain_default`. For other causes, I recorded the identifiable build route or `other_tool`, including the repackager when it performed no native build. The headline comparison uses literal field equality, including JSON `null`. Five tool differences are populated values versus shard `null`. Among the 25 rows with a populated shard tool, agreement is 24/25 (96.00%, 95% Wilson 80.46%–99.29%). I assigned `node_gyp` when native prebuild wrappers delegate to it, and treated additive language, visibility, and optimization settings as compatible with a default-hardening finding when they preserve the relevant incoming flags.

I shallow-cloned the package sources without checkout, hooks, or submodules in an isolated, credential-free filesystem namespace and read tracked Git objects as text. Reviewed source links below use commit hashes. Some release workflows are maintained separately. For Tree-sitter workflows called at `@main`, the cited commits are the last file revisions I found by the corresponding release window. Their settings match the ELF compiler strings, with individual hosted job logs unavailable as independent confirmation. For PyPI provenance I matched statement subject hashes to the manifest and read the publisher, workflow, and certificate source fields. [SEAL read-only intake guidance](https://frameworks.securityalliance.org/devsecops/developer-targeted-intrusions/overview/)

## CI commands and compiler matches

I redownloaded six PyPI wheels and the Tree-sitter PowerShell npm tarball directly from the manifest URLs. All **7/7 artifact SHA-256 hashes** matched the manifest. A fresh `readelf --wide -p .comment` agreed with the census for **11/11 ELF files** in those artifacts. The commands below are the checked-in build invocations or the command assembled by the pinned cibuildwheel action. The workflow and backend settings supply no canary, FORTIFY, or full-RELRO flags for these builds.

| Package | Exact CI command | Image and published ELF evidence |
| --- | --- | --- |
| backports-zstd 1.8.1 | `python -m cibuildwheel --output-dir dist sdist/*.tar.gz` | `_zstd.cpython-313-x86_64-linux-gnu.so` reports `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`, the GCC build measured in manylinux_2_28. The workflow installs cibuildwheel without a version pin, so the exact image digest is unverified. [build.yml:119–142](https://github.com/rogdham/backports.zstd/blob/9c49addf6ec9595904fb86937f296e188e02d075/.github/workflows/build.yml#L119-L142) · [Publisher run](https://github.com/Rogdham/backports.zstd/actions/runs/45766982742/attempts/1) |
| multimark 0.5.0 | `python -m cibuildwheel --output-dir wheelhouse` | `_binding.abi3.so` reports `GCC: (GNU) 10.2.1 20210130 (Red Hat 10.2.1-11)`, consistent with devtoolset-10 in the pinned manylinux2014 image. The same workflow uploads the native wheel artifacts to PyPI. [ci.yml:72–76](https://github.com/posit-dev/multimark/blob/4558101edecc9aaf49555e864996de8a121c6a04/.github/workflows/ci.yml#L72-L76) · [cibuildwheel 2.23.4 defaults:27–29](https://github.com/pypa/cibuildwheel/blob/e5486e0b831d3a4954f271c2a053fbbc0e227d6a/cibuildwheel/resources/defaults.toml#L27-L29) · [Pinned image](https://github.com/pypa/cibuildwheel/blob/e5486e0b831d3a4954f271c2a053fbbc0e227d6a/cibuildwheel/resources/pinned_docker_images.cfg#L1-L6) |
| xxhash 4.1.0 | `"$RUNNER_TEMP/cibw/bin/cibuildwheel" . --output-dir wheelhouse` | `_xxhash.cpython-315-x86_64-linux-gnu.so` reports `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`, matching the measured manylinux_2_28 compiler. The Linux matrix runs cibuildwheel 4.3.5 with the default package and output paths. [build.yml:57–67](https://github.com/ifduyue/python-xxhash/blob/fee71df086d9a065ec648b1b47ae8a5ae8b4c5a0/.github/workflows/build.yml#L57-L67) · [Action arguments](https://github.com/pypa/cibuildwheel/blob/f9b966cfadf4109556cadc5bb39ddb72d0ce664e/action.yml#L79-L113) · [Image pin](https://github.com/pypa/cibuildwheel/blob/f9b966cfadf4109556cadc5bb39ddb72d0ce664e/cibuildwheel/resources/pinned_docker_images.cfg#L1-L5) · [Publisher run](https://github.com/ifduyue/python-xxhash/actions/runs/42624612610/attempts/1) |
| tree-sitter-powershell 0.26.6 | `npm x -- prebuildify -t 20.19.5` | `tree-sitter-powershell.node` reports `GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0`, matching the explicitly selected Ubuntu 24.04 runner. The workflow uploads that job's `prebuilds/**` and merges them before `npm publish`. [publish_npm.yml:48–85](https://github.com/airbus-cert/tree-sitter-powershell/blob/65ea6919e816a7ac142acec7ee72757f89db8439/.github/workflows/publish_npm.yml#L48-L85) · [Publish step](https://github.com/airbus-cert/tree-sitter-powershell/blob/65ea6919e816a7ac142acec7ee72757f89db8439/.github/workflows/publish_npm.yml#L89-L116) |
| fastparquet 2026.11.0 | `python -m cibuildwheel --output-dir wheelhouse` | Both `cencoding` and `speedups` report `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`, matching the manylinux_2_28 compiler. The matching x86_64 workflow archives the tag-built wheels. The final PyPI upload's provenance is unverified. [wheel.yml:127–186](https://github.com/dask/fastparquet/blob/1d7c4da44d24162f2fe4c58d3b08eabc6814c92d/.github/workflows/wheel.yml#L127-L186) |
| oracledb 26.2.0 | `/opt/python/cp315-cp315/bin/python -m build` | The amd64 matrix explicitly selects `quay.io/pypa/manylinux_2_28_x86_64:latest`. Each of four extensions contains the matching Red Hat 14.2.1-11 string. `thick_impl` also carries Red Hat GCC 8.5.0-30. The job builds and uploads the matching wheel as a CI artifact. The final PyPI upload is unverified. [build.yaml:53–116](https://github.com/oracle/python-oracledb/blob/89b3154580bb3e90e8538d59c5a62c8df2f5bf2e/.github/workflows/build.yaml#L53-L116) |

The stock manylinux_2_28 rebuilds of **Brotli and xxhash** reproduced the published gaps. Brotli's wheel carries the older manylinux2014 GCC string. The rebuild table gives the package-level results. [Paired rebuilds](fix-REPORT.md#results) · [Measured toolchain defaults](defaults.md#appendix-a-toolchain-and-build-evidence)

## Disagreements and follow-up

- **Faiss** had two blinded differences. I called `toolchain_default` and `yes`. The shard's `project_override` and `no` are supported by the Linux override I missed. The four literal CMake cache definitions replace the environment-derived C, C++, shared-link, and module-link flags. Merging the configuration tables still leaves those flag values fixed. [pyproject.toml:70–78](https://github.com/facebookresearch/faiss/blob/44f29b1cbd60a48af764a37d2eacf3fbe3bd004f/pyproject.toml#L70-L78)
- **Protobuf** had a blinded root-cause difference. I called `vendored_build` based on the separate release builder. The shard's `project_override` is better supported by the checked-in release Clang toolchain that I missed. The project registers it for the Python extension and supplies complete default compile and link features for the Linux release target. These features omit the canary, optimized FORTIFY, and full-RELRO options in standard Unix `rules_cc` configuration. The wheel's mixed Clang and Red Hat GCC comments fit that toolchain and sysroot. The hosted release job remains unverified. [MODULE.bazel:319–328](https://github.com/protocolbuffers/protobuf/blob/c7dc28b23ff55778f32fe20c6ed4d8a9b7daf478/MODULE.bazel#L319-L328) · [Release toolchain flags](https://github.com/protocolbuffers/protobuf/blob/c7dc28b23ff55778f32fe20c6ed4d8a9b7daf478/toolchain/cc_toolchain_config.bzl#L100-L172) · [Standard Unix flags](https://github.com/bazelbuild/rules_cc/blob/0850152bab13d8ec609631452e905df46c1495e7/cc/private/toolchain/unix_cc_configure.bzl#L646-L740)
- **expo-modules-macros** remains a root-cause disagreement. I used `toolchain_default` because the first-party SwiftPM release link follows the selected toolchain's defaults. The shard used `other` for the Swift executable with a statically linked runtime. Both assigned `other_tool` and `no` for the specified ambient flags. [Linux publish job](https://github.com/expo/expo-modules-macros/blob/337ec7af90f0d6bdf0f1b2f4a154ccdd32a4eae3/.github/workflows/publish.yml#L76-L113) · [Swift build arguments](https://github.com/expo/expo-modules-macros/blob/337ec7af90f0d6bdf0f1b2f4a154ccdd32a4eae3/scripts/build.js#L38-L66)
- **isort** differs only on tool. I used `other_tool` for the Hatchling/mypyc path. The shard used `manylinux_image` for the setuptools compiler invoked by that path. The package enables hatch-mypyc for the wheel, and the hook builds the generated C through setuptools. Both classifications identify the same compiler flag path. [isort pyproject.toml:88–106](https://github.com/PyCQA/isort/blob/eb62da318ea543b82340f3d0a52bc0509c7e626e/pyproject.toml#L88-L106) · [hatch-mypyc helper](https://github.com/ofek/hatch-mypyc/blob/5a198c0ba8660494d02716cfc9d79ce4adfb1442/hatch_mypyc/utils.py#L10-L22)
- **@lydell/node-pty, opencv-contrib-python, pymssql, quantlib, and semgrep** differ only because I populated `tool` and the shard recorded `null`. The package entries below show the tool and its source evidence.

Applying the two source-supported corrections after unblinding would give root-cause agreement of **29/30 (96.67%, 83.33%–99.41%)**, tool agreement of **24/30 (80.00%, 62.69%–90.49%)**, and fixability agreement of **30/30 (100.00%, 88.65%–100.00%)**. These figures describe the follow-up. The headline rates use the frozen judgments.

## Package records

Each pair of labels is ordered as `root_cause / tool / fixable_by_toolchain`. Confidence applies to the independent attribution. Compiler comments and gaps are from the affected-binary rollups for the listed artifact.

### npm · @lydell/node-pty 1.2.0-beta.18

**Independent** `vendored_build` / `other_tool` / `no` (high confidence). **Shard** `vendored_build` / `null` / `no`. **Differs on `tool`.** [s08.jsonl:24](attribution/s08.jsonl#L24)

**Artifact** `node-pty-linux-x64-1.2.0-beta.18.tgz`. **Gaps** FORTIFY, full RELRO. **Compiler** `GCC: (Ubuntu 10.5.0-1ubuntu1~22.04.3) 10.5.0`.

**Build** GitHub source packaging script. **Image** Upstream Ubuntu 22.04 inferred. **cibuildwheel** no. [Source revision v1.2.0-beta.18](https://github.com/lydell/node-pty/tree/8f6365d4ed39d44d0ab92cfa041bfed48703b347)

`build.js:10–19,174–192` reads and copies the platform prebuilds from installed upstream `node-pty`. `package.json:10` fixes upstream at 1.2.0-beta.18 and `publish.js:20–29` enumerates its prebuild directories. The wrapper release contains the upstream `pty.node` bytes. Its package-level build flags cannot reach that upstream compilation. [build.js:10](https://github.com/lydell/node-pty/blob/8f6365d4ed39d44d0ab92cfa041bfed48703b347/build.js#L10) · [package.json:10](https://github.com/lydell/node-pty/blob/8f6365d4ed39d44d0ab92cfa041bfed48703b347/package.json#L10) · [publish.js:20](https://github.com/lydell/node-pty/blob/8f6365d4ed39d44d0ab92cfa041bfed48703b347/publish.js#L20)

### npm · @mongodb-js/zstd 7.0.1

**Independent** `toolchain_default` / `node_gyp` / `yes` (medium confidence). **Shard** `toolchain_default` / `node_gyp` / `yes`. **Agrees on all three fields.** [s08.jsonl:17](attribution/s08.jsonl#L17)

**Artifact** `zstd-v7.0.1-napi-v9-linux-x64.tar.gz`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** Red Hat UBI 8 with GCC Toolset 14. **cibuildwheel** no. [Source revision v7.0.1](https://github.com/mongodb-js/zstd/tree/75d7a1ca9a747fcdf6c16f42e5298f7b1d9ecc61)

`.github/workflows/release.yml:23–26` calls the builder, whose glibc x64 job uses `.github/workflows/build.yml:60–76`. `.github/docker/Dockerfile.glibc:1,12–19` selects UBI8/GCC Toolset 14 and runs `npm run prebuild`. `package.json:38,44` identifies node-gyp and the prebuild command. `binding.gyp:30–35,52–54` links libzstd.a and changes exception handling. `etc/install-zstd.sh:13–24,37–54` downloads and compiles zstd source in the same build. CMake and the gyp Make generator take ambient flags supplied in that image. The release asset is consistent with this build, with the asset publication job less direct than the build record. [.github/workflows/release.yml:23](https://github.com/mongodb-js/zstd/blob/75d7a1ca9a747fcdf6c16f42e5298f7b1d9ecc61/.github/workflows/release.yml#L23) · [.github/workflows/build.yml:60](https://github.com/mongodb-js/zstd/blob/75d7a1ca9a747fcdf6c16f42e5298f7b1d9ecc61/.github/workflows/build.yml#L60) · [.github/docker/Dockerfile.glibc:1](https://github.com/mongodb-js/zstd/blob/75d7a1ca9a747fcdf6c16f42e5298f7b1d9ecc61/.github/docker/Dockerfile.glibc#L1) · [package.json:38](https://github.com/mongodb-js/zstd/blob/75d7a1ca9a747fcdf6c16f42e5298f7b1d9ecc61/package.json#L38) · [binding.gyp:30](https://github.com/mongodb-js/zstd/blob/75d7a1ca9a747fcdf6c16f42e5298f7b1d9ecc61/binding.gyp#L30) · [etc/install-zstd.sh:13](https://github.com/mongodb-js/zstd/blob/75d7a1ca9a747fcdf6c16f42e5298f7b1d9ecc61/etc/install-zstd.sh#L13) · [Release asset](https://github.com/mongodb-js/zstd/releases/tag/v7.0.1)

### npm · @newrelic/fn-inspect 5.1.0

**Independent** `toolchain_default` / `node_gyp` / `yes` (high confidence). **Shard** `toolchain_default` / `node_gyp` / `yes`. **Agrees on all three fields.** [s09.jsonl:17](attribution/s09.jsonl#L17)

**Artifact** `fn-inspect-5.1.0.tgz`. **Gaps** full RELRO. **Compiler** `GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0`.

**Build** GitHub Actions. **Image** Ubuntu 24.04 inferred from ubuntu-latest plus ELF. **cibuildwheel** no. [Source revision v5.1.0](https://github.com/newrelic-forks/node-fn-inspect/tree/d23573f9e3d8899333d1a2aebc41fd09eb144d68)

`.github/workflows/release.yml:16–45` builds Linux x64 with `npm run build` and lines 125–130 pack the generated prebuilds. `package.json:30` and `build.js:27–44` launch prebuildify with the inherited environment. `binding.gyp:7–28` compiles `src/addon.cc`, with the extra architecture flags scoped to macOS. Linux Make can take LDFLAGS for the remaining full RELRO gap. [.github/workflows/release.yml:16](https://github.com/newrelic-forks/node-fn-inspect/blob/d23573f9e3d8899333d1a2aebc41fd09eb144d68/.github/workflows/release.yml#L16) · [package.json:30](https://github.com/newrelic-forks/node-fn-inspect/blob/d23573f9e3d8899333d1a2aebc41fd09eb144d68/package.json#L30) · [build.js:27](https://github.com/newrelic-forks/node-fn-inspect/blob/d23573f9e3d8899333d1a2aebc41fd09eb144d68/build.js#L27) · [binding.gyp:7](https://github.com/newrelic-forks/node-fn-inspect/blob/d23573f9e3d8899333d1a2aebc41fd09eb144d68/binding.gyp#L7)

### npm · expo-modules-macros 0.48.0

**Independent** `toolchain_default` / `other_tool` / `no` (medium confidence). **Shard** `other` / `other_tool` / `no`. **Differs on `root_cause`.** [s08.jsonl:11](attribution/s08.jsonl#L11)

**Artifact** `modules-macros-linux-x64-0.48.0.tgz`. **Gaps** FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 11.5.0 20240719 (Red Hat 11.5.0-14)`, `clang version 21.0.0 (https://github.com/swiftlang/llvm-project.git 903b9faaae5c43ecc9b7e33f8db9c94c7429374a)`.

**Build** GitHub Actions. **Image** swift:6.4.0-rhel-ubi9. **cibuildwheel** no. [Source revision v0.48.0](https://github.com/expo/expo-modules-macros/tree/337ec7af90f0d6bdf0f1b2f4a154ccdd32a4eae3)

`.github/workflows/publish.yml:76–106,350–353` builds and publishes the Linux Swift executable. `scripts/build.js:42,66,246` invokes SwiftPM with the statically linked Swift standard library. The Linux command supplies no hardening overrides. SwiftPM uses its own compiler and linker arguments, and ambient CFLAGS/CXXFLAGS/LDFLAGS do not retrofit the Swift link or the precompiled runtime in this route. [.github/workflows/publish.yml:76](https://github.com/expo/expo-modules-macros/blob/337ec7af90f0d6bdf0f1b2f4a154ccdd32a4eae3/.github/workflows/publish.yml#L76) · [scripts/build.js:42](https://github.com/expo/expo-modules-macros/blob/337ec7af90f0d6bdf0f1b2f4a154ccdd32a4eae3/scripts/build.js#L42)

### npm · tree-sitter-go 0.25.0

**Independent** `toolchain_default` / `node_gyp` / `yes` (medium confidence). **Shard** `toolchain_default` / `node_gyp` / `yes`. **Agrees on all three fields.** [s09.jsonl:15](attribution/s09.jsonl#L15)

**Artifact** `tree-sitter-go-0.25.0.tgz`. **Gaps** FORTIFY, full RELRO. **Compiler** `GCC: (Ubuntu 13.3.0-6ubuntu2~24.04) 13.3.0`.

**Build** GitHub Actions via tree-sitter/workflows. **Image** Ubuntu 24.04. **cibuildwheel** no. [Source revision v0.25.0](https://github.com/tree-sitter/tree-sitter-go/tree/1547678a9da59885853f5f5cc8a99cc203fa2e2c)

`.github/workflows/publish.yml:18–23` delegates npm publishing. The release-window reusable workflow runs `npm x -- prebuildify -t 20.9.0` on Ubuntu 24.04. `binding.gyp:11–29` builds the parser and addon with language-standard options. `package.json:28–30,42` includes prebuilds and prebuildify. node-gyp Make can inherit compile and link flags. [.github/workflows/publish.yml:18](https://github.com/tree-sitter/tree-sitter-go/blob/1547678a9da59885853f5f5cc8a99cc203fa2e2c/.github/workflows/publish.yml#L18) · [binding.gyp:11](https://github.com/tree-sitter/tree-sitter-go/blob/1547678a9da59885853f5f5cc8a99cc203fa2e2c/binding.gyp#L11) · [package.json:28](https://github.com/tree-sitter/tree-sitter-go/blob/1547678a9da59885853f5f5cc8a99cc203fa2e2c/package.json#L28) · [Release-window reusable workflow](https://github.com/tree-sitter/workflows/blob/a7e9bc7e70aae68e8f770d984cf6a6284fb17a69/.github/workflows/package-npm.yml#L85-L119)

### npm · tree-sitter-html 0.23.2

**Independent** `toolchain_default` / `node_gyp` / `yes` (medium confidence). **Shard** `toolchain_default` / `node_gyp` / `yes`. **Agrees on all three fields.** [s10.jsonl:20](attribution/s10.jsonl#L20)

**Artifact** `tree-sitter-html-0.23.2.tgz`. **Gaps** FORTIFY, full RELRO. **Compiler** `GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0`.

**Build** GitHub Actions via tree-sitter/workflows. **Image** Ubuntu 20.04. **cibuildwheel** no. [Source revision v0.23.2](https://github.com/tree-sitter/tree-sitter-html/tree/5a5ca8551a179998360b4a4ca2c0f366a35acc03)

`.github/workflows/publish.yml:18–23` delegates npm publishing. The release-window reusable workflow defaults to Ubuntu 20.04 and runs `npm x -- prebuildify --strip --arch x64 --target 20.9.0`. `binding.gyp:11–26` builds the native code with language-standard options. node-gyp Make can inherit compile and link flags. [.github/workflows/publish.yml:18](https://github.com/tree-sitter/tree-sitter-html/blob/5a5ca8551a179998360b4a4ca2c0f366a35acc03/.github/workflows/publish.yml#L18) · [binding.gyp:11](https://github.com/tree-sitter/tree-sitter-html/blob/5a5ca8551a179998360b4a4ca2c0f366a35acc03/binding.gyp#L11) · [Release-window reusable workflow](https://github.com/tree-sitter/workflows/blob/0e20b8cd78e836da18835f7d9c666226cdc939d7/.github/workflows/package-npm.yml#L78-L114)

### npm · tree-sitter-javascript 0.25.0

**Independent** `toolchain_default` / `node_gyp` / `yes` (medium confidence). **Shard** `toolchain_default` / `node_gyp` / `yes`. **Agrees on all three fields.** [s09.jsonl:4](attribution/s09.jsonl#L4)

**Artifact** `tree-sitter-javascript-0.25.0.tgz`. **Gaps** FORTIFY, full RELRO. **Compiler** `GCC: (Ubuntu 13.3.0-6ubuntu2~24.04) 13.3.0`.

**Build** GitHub Actions via tree-sitter/workflows. **Image** Ubuntu 24.04. **cibuildwheel** no. [Source revision v0.25.0](https://github.com/tree-sitter/tree-sitter-javascript/tree/44c892e0be055ac465d5eeddae6d3e194424e7de)

`.github/workflows/publish.yml:18–23` delegates npm publishing. The release-window reusable workflow runs `npm x -- prebuildify -t 20.9.0` on Ubuntu 24.04. `binding.gyp:11–29` compiles the parser and optional scanner with language-standard options. node-gyp Make can inherit compile and link flags. [.github/workflows/publish.yml:18](https://github.com/tree-sitter/tree-sitter-javascript/blob/44c892e0be055ac465d5eeddae6d3e194424e7de/.github/workflows/publish.yml#L18) · [binding.gyp:11](https://github.com/tree-sitter/tree-sitter-javascript/blob/44c892e0be055ac465d5eeddae6d3e194424e7de/binding.gyp#L11) · [Release-window reusable workflow](https://github.com/tree-sitter/workflows/blob/a7e9bc7e70aae68e8f770d984cf6a6284fb17a69/.github/workflows/package-npm.yml#L85-L119)

### npm · tree-sitter-powershell 0.26.6

**Independent** `toolchain_default` / `node_gyp` / `yes` (high confidence). **Shard** `toolchain_default` / `node_gyp` / `yes`. **Agrees on all three fields.** [s10.jsonl:22](attribution/s10.jsonl#L22)

**Artifact** `tree-sitter-powershell-0.26.6.tgz`. **Gaps** FORTIFY, full RELRO. **Compiler** `GCC: (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0`.

**Build** GitHub Actions. **Image** Ubuntu 24.04. **cibuildwheel** no. [Source revision v0.26.6](https://github.com/airbus-cert/tree-sitter-powershell/tree/65ea6919e816a7ac142acec7ee72757f89db8439)

`.github/workflows/publish_npm.yml:48–85,103–116` uses the Ubuntu 24.04 runner, executes `npm x -- prebuildify -t 20.19.5`, and publishes the generated files. `binding.gyp:11–29` compiles the parser/addon with language-standard options. Linux node-gyp’s Make generator accepts injected flags. [.github/workflows/publish_npm.yml:48](https://github.com/airbus-cert/tree-sitter-powershell/blob/65ea6919e816a7ac142acec7ee72757f89db8439/.github/workflows/publish_npm.yml#L48) · [binding.gyp:11](https://github.com/airbus-cert/tree-sitter-powershell/blob/65ea6919e816a7ac142acec7ee72757f89db8439/binding.gyp#L11)

### npm · tree-sitter-typescript 0.23.2

**Independent** `toolchain_default` / `node_gyp` / `yes` (medium confidence). **Shard** `toolchain_default` / `node_gyp` / `yes`. **Agrees on all three fields.** [s09.jsonl:12](attribution/s09.jsonl#L12)

**Artifact** `tree-sitter-typescript-0.23.2.tgz`. **Gaps** FORTIFY, full RELRO. **Compiler** `GCC: (Ubuntu 9.4.0-1ubuntu1~20.04.2) 9.4.0`.

**Build** GitHub Actions via tree-sitter/workflows. **Image** Ubuntu 20.04. **cibuildwheel** no. [Source revision v0.23.2](https://github.com/tree-sitter/tree-sitter-typescript/tree/f975a621f4e7f532fe322e13c4f79495e0a7b2e7)

`.github/workflows/publish.yml:18–23` delegates npm publishing. The release-window reusable workflow defaults to Ubuntu 20.04 and runs `npm x -- prebuildify --strip --arch x64 --target 20.9.0`. `binding.gyp:11–26` builds both grammars and the addon with language-standard flags. node-gyp Make can inherit flags. [.github/workflows/publish.yml:18](https://github.com/tree-sitter/tree-sitter-typescript/blob/f975a621f4e7f532fe322e13c4f79495e0a7b2e7/.github/workflows/publish.yml#L18) · [binding.gyp:11](https://github.com/tree-sitter/tree-sitter-typescript/blob/f975a621f4e7f532fe322e13c4f79495e0a7b2e7/binding.gyp#L11) · [Release-window reusable workflow](https://github.com/tree-sitter/workflows/blob/0e20b8cd78e836da18835f7d9c666226cdc939d7/.github/workflows/package-npm.yml#L78-L114)

### pypi · apache-tvm-ffi 0.1.16

**Independent** `toolchain_default` / `scikit_build_core_cmake` / `yes` (high confidence). **Shard** `toolchain_default` / `scikit_build_core_cmake` / `yes`. **Agrees on all three fields.** [s07.jsonl:24](attribution/s07.jsonl#L24)

**Artifact** `apache_tvm_ffi-0.1.16-cp315-cp315-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`, `GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-28)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision v0.1.16](https://github.com/apache/tvm-ffi/tree/e2179b2e82d39be91076da07d840720b6e706359)

`.github/workflows/publish_wheel.yml:34,88` selects the 2.28 x64 row and publishes. `.github/actions/build-wheel-for-publish/action.yml:87–95` passes the image to cibuildwheel. `pyproject.toml:115,251–264` puts scikit-build-core in charge. `CMakeLists.txt:98–112,129–138,304–323` builds the first-party libraries/module with standard CMake targets. Compiler flags can enter CMake at configuration. GCC 8.5 appears only as a secondary comment on the shared library. [.github/workflows/publish_wheel.yml:34](https://github.com/apache/tvm-ffi/blob/e2179b2e82d39be91076da07d840720b6e706359/.github/workflows/publish_wheel.yml#L34) · [.github/actions/build-wheel-for-publish/action.yml:87](https://github.com/apache/tvm-ffi/blob/e2179b2e82d39be91076da07d840720b6e706359/.github/actions/build-wheel-for-publish/action.yml#L87) · [pyproject.toml:115](https://github.com/apache/tvm-ffi/blob/e2179b2e82d39be91076da07d840720b6e706359/pyproject.toml#L115) · [CMakeLists.txt:98](https://github.com/apache/tvm-ffi/blob/e2179b2e82d39be91076da07d840720b6e706359/CMakeLists.txt#L98)

### pypi · argon2-cffi-bindings 26.2.0

**Independent** `toolchain_default` / `scikit_build_core_cmake` / `yes` (high confidence). **Shard** `toolchain_default` / `scikit_build_core_cmake` / `yes`. **Agrees on all three fields.** [s02.jsonl:10](attribution/s02.jsonl#L10)

**Artifact** `argon2_cffi_bindings-26.2.0-cp314-cp314t-manylinux_2_26_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision 26.2.0](https://github.com/hynek/argon2-cffi-bindings/tree/47e3f1a7bb5475f8576b4c2a09cd6eb4987e67e7)

`.github/workflows/wheels.yml:49–58,117–142` builds and publishes with cibuildwheel. `pyproject.toml:6,96–119` picks scikit-build-core and keeps the standard x64 manylinux image. `CMakeLists.txt:29–33,58–79,108–123` compiles the wrapper and bundled Argon2 source, with additive definitions and SIMD options. Initial CMake configuration takes compiler and linker flags. [.github/workflows/wheels.yml:49](https://github.com/hynek/argon2-cffi-bindings/blob/47e3f1a7bb5475f8576b4c2a09cd6eb4987e67e7/.github/workflows/wheels.yml#L49) · [pyproject.toml:6](https://github.com/hynek/argon2-cffi-bindings/blob/47e3f1a7bb5475f8576b4c2a09cd6eb4987e67e7/pyproject.toml#L6) · [CMakeLists.txt:29](https://github.com/hynek/argon2-cffi-bindings/blob/47e3f1a7bb5475f8576b4c2a09cd6eb4987e67e7/CMakeLists.txt#L29)

### pypi · backports-zstd 1.8.1

**Independent** `toolchain_default` / `manylinux_image` / `yes` (high confidence). **Shard** `toolchain_default` / `manylinux_image` / `yes`. **Agrees on all three fields.** [s02.jsonl:22](attribution/s02.jsonl#L22)

**Artifact** `backports_zstd-1.8.1-cp313-cp313-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64 inferred. **cibuildwheel** yes. [Source revision v1.8.1](https://github.com/rogdham/backports.zstd/tree/9c49addf6ec9595904fb86937f296e188e02d075)

`.github/workflows/build.yml:88–90,119–142,335–341` builds the source distribution in cibuildwheel and publishes it. `setup.py:44–70,90–106` applies additive LTO and debug-info flags and compiles bundled zstd source. Setuptools inherits ambient flags. The release installs an unpinned cibuildwheel, and the wheel's GCC build identifies the environment alongside the manylinux tag. [.github/workflows/build.yml:88](https://github.com/rogdham/backports.zstd/blob/9c49addf6ec9595904fb86937f296e188e02d075/.github/workflows/build.yml#L88) · [setup.py:44](https://github.com/rogdham/backports.zstd/blob/9c49addf6ec9595904fb86937f296e188e02d075/setup.py#L44)

### pypi · brotli 1.2.1

**Independent** `toolchain_default` / `manylinux_image` / `yes` (medium confidence). **Shard** `toolchain_default` / `manylinux_image` / `yes`. **Agrees on all three fields.** [s02.jsonl:1](attribution/s02.jsonl#L1)

**Artifact** `brotli-1.2.1-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 10.2.1 20210130 (Red Hat 10.2.1-11)`.

**Build** PyPI release CI unverified. **Image** manylinux2014 x86_64 inferred. **cibuildwheel** unknown. [Source revision v1.2.1](https://github.com/google/brotli/tree/db24a98aed38a16de78cc05ca15cdd8dc2a0d92d)

`pyproject.toml:1–3` uses setuptools. The custom `setup.py:105–113,129–140,197–228` delegates Linux compilation and linking to the configured compiler with ordinary arguments. The original wheel carries the manylinux2014 compiler signature and the stock manylinux_2_28 build reproduced the gaps. The public release workflow builds separate release assets, leaving the PyPI wheel command unverified. [pyproject.toml:1](https://github.com/google/brotli/blob/db24a98aed38a16de78cc05ca15cdd8dc2a0d92d/pyproject.toml#L1) · [setup.py:105](https://github.com/google/brotli/blob/db24a98aed38a16de78cc05ca15cdd8dc2a0d92d/setup.py#L105) · [Public release workflow](https://github.com/google/brotli/blob/db24a98aed38a16de78cc05ca15cdd8dc2a0d92d/.github/workflows/release.yaml#L26-L48) · [Paired rebuilds](fix-REPORT.md#results)

### pypi · can-ada 3.1.0

**Independent** `toolchain_default` / `scikit_build_core_cmake` / `yes` (high confidence). **Shard** `toolchain_default` / `scikit_build_core_cmake` / `yes`. **Agrees on all three fields.** [s11.jsonl:1](attribution/s11.jsonl#L1)

**Artifact** `can_ada-3.1.0-cp315-cp315-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision v3.1.0](https://github.com/tktech/can_ada/tree/62f7ed9e54341f0c996fe04a226b4f26c1474574)

`.github/workflows/ci.yml:112–118,137` builds with cibuildwheel and publishes. `pyproject.toml:1–3` selects scikit-build-core. `CMakeLists.txt:4–13` uses the nanobind module helper and adds a version define. The default CMake flag initialization remains in the compile and link path. [.github/workflows/ci.yml:112](https://github.com/tktech/can_ada/blob/62f7ed9e54341f0c996fe04a226b4f26c1474574/.github/workflows/ci.yml#L112) · [pyproject.toml:1](https://github.com/tktech/can_ada/blob/62f7ed9e54341f0c996fe04a226b4f26c1474574/pyproject.toml#L1) · [CMakeLists.txt:4](https://github.com/tktech/can_ada/blob/62f7ed9e54341f0c996fe04a226b4f26c1474574/CMakeLists.txt#L4)

### pypi · faiss-cpu 1.16.1

**Independent** `toolchain_default` / `scikit_build_core_cmake` / `yes` (high confidence). **Shard** `project_override` / `scikit_build_core_cmake` / `no`. **Differs on `root_cause`, `fixable_by_toolchain`.** [s06.jsonl:17](attribution/s06.jsonl#L17)

**Artifact** `faiss_cpu-1.16.1-cp310-abi3-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision v1.16.1](https://github.com/facebookresearch/faiss/tree/44f29b1cbd60a48af764a37d2eacf3fbe3bd004f)

`.github/workflows/build-pip.yml:51–53,61–81` builds and publishes the CPU wheel. `pyproject.toml:8,120–151` selects scikit-build-core, abi3, and installs OpenBLAS for the manylinux build. `CMakeLists.txt:137–151` builds the Faiss and Python targets. In the blinded pass I inferred that the first-party SWIG module and libfaiss would take ambient CMake flags. The follow-up above supersedes that inference. [.github/workflows/build-pip.yml:51](https://github.com/facebookresearch/faiss/blob/44f29b1cbd60a48af764a37d2eacf3fbe3bd004f/.github/workflows/build-pip.yml#L51) · [pyproject.toml:8](https://github.com/facebookresearch/faiss/blob/44f29b1cbd60a48af764a37d2eacf3fbe3bd004f/pyproject.toml#L8) · [CMakeLists.txt:137](https://github.com/facebookresearch/faiss/blob/44f29b1cbd60a48af764a37d2eacf3fbe3bd004f/CMakeLists.txt#L137)

### pypi · fastparquet 2026.11.0

**Independent** `toolchain_default` / `manylinux_image` / `yes` (medium confidence). **Shard** `toolchain_default` / `manylinux_image` / `yes`. **Agrees on all three fields.** [s07.jsonl:8](attribution/s07.jsonl#L8)

**Artifact** `fastparquet-2026.11.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions build, PyPI upload link inferred. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision 2026.11.0](https://github.com/dask/fastparquet/tree/1d7c4da44d24162f2fe4c58d3b08eabc6814c92d)

`.github/workflows/wheel.yml:127–147,174–186` runs the x86_64 tag build with cibuildwheel 4.3.5. `setup.py:43–57` appends optimization/architecture arguments via setuptools. The two published extension compiler strings agree with the selected image. The workflow stores wheel artifacts and the final PyPI upload is unverified. [.github/workflows/wheel.yml:127](https://github.com/dask/fastparquet/blob/1d7c4da44d24162f2fe4c58d3b08eabc6814c92d/.github/workflows/wheel.yml#L127) · [setup.py:43](https://github.com/dask/fastparquet/blob/1d7c4da44d24162f2fe4c58d3b08eabc6814c92d/setup.py#L43)

### pypi · isort 10.0.0b3

**Independent** `toolchain_default` / `other_tool` / `yes` (high confidence). **Shard** `toolchain_default` / `manylinux_image` / `yes`. **Differs on `tool`.** [s02.jsonl:8](attribution/s02.jsonl#L8)

**Artifact** `isort-10.0.0b3-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision 10.0.0b3](https://github.com/PyCQA/isort/tree/eb62da318ea543b82340f3d0a52bc0509c7e626e)

`.github/workflows/release.yml:10–33` calls the build and publishes the downloaded distributions. `.github/workflows/build.yml:85–89` enables the mypyc hook in cibuildwheel. `pyproject.toml:88–106` selects Hatchling plus hatch-mypyc. The hatch-mypyc helper compiles the generated C extensions using setuptools for the native build, which supplies the flag propagation path. [.github/workflows/release.yml:10](https://github.com/PyCQA/isort/blob/eb62da318ea543b82340f3d0a52bc0509c7e626e/.github/workflows/release.yml#L10) · [.github/workflows/build.yml:85](https://github.com/PyCQA/isort/blob/eb62da318ea543b82340f3d0a52bc0509c7e626e/.github/workflows/build.yml#L85) · [pyproject.toml:88](https://github.com/PyCQA/isort/blob/eb62da318ea543b82340f3d0a52bc0509c7e626e/pyproject.toml#L88) · [hatch-mypyc invokes setuptools](https://github.com/ofek/hatch-mypyc/blob/5a198c0ba8660494d02716cfc9d79ce4adfb1442/hatch_mypyc/utils.py#L10-L22)

### pypi · multimark 0.5.0

**Independent** `toolchain_default` / `manylinux_image` / `yes` (high confidence). **Shard** `toolchain_default` / `manylinux_image` / `yes`. **Agrees on all three fields.** [s11.jsonl:3](attribution/s11.jsonl#L3)

**Artifact** `multimark-0.5.0-cp39-abi3-manylinux_2_17_x86_64.manylinux2014_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 10.2.1 20210130 (Red Hat 10.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux2014 x86_64. **cibuildwheel** yes. [Source revision v0.5.0](https://github.com/posit-dev/multimark/tree/4558101edecc9aaf49555e864996de8a121c6a04)

`.github/workflows/ci.yml:72–76,125–147` builds with cibuildwheel 2.23.4 and publishes. `setup.py:2–6` calls setuptools with a CFFI module. `src/multimark/_build_cmark.py:20–36,68–69` compiles local C sources for that module. The standard Linux setuptools build inherits flags. [.github/workflows/ci.yml:72](https://github.com/posit-dev/multimark/blob/4558101edecc9aaf49555e864996de8a121c6a04/.github/workflows/ci.yml#L72) · [setup.py:2](https://github.com/posit-dev/multimark/blob/4558101edecc9aaf49555e864996de8a121c6a04/setup.py#L2) · [src/multimark/_build_cmark.py:20](https://github.com/posit-dev/multimark/blob/4558101edecc9aaf49555e864996de8a121c6a04/src/multimark/_build_cmark.py#L20)

### pypi · numpy 2.6.0rc1

**Independent** `toolchain_default` / `meson_python` / `yes` (high confidence). **Shard** `toolchain_default` / `meson_python` / `yes`. **Agrees on all three fields.** [s00.jsonl:4](attribution/s00.jsonl#L4)

**Artifact** `numpy-2.6.0rc1-cp315-cp315-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions via numpy/numpy-release. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision v2.6.0rc1](https://github.com/numpy/numpy/tree/590ea44bf1bbcf761cdb8e66865a7e118d87cbde)

`pyproject.toml:1–3` selects meson-python. PyPI provenance names numpy/numpy-release. The attested release workflow checks out NumPy’s `maintenance/2.6.x` branch and builds wheels with cibuildwheel. The release config sets the stock 2.28 image and BLAS options. The C/C++ NumPy modules are built by Meson, which accepts the requested environment flags. [pyproject.toml:1](https://github.com/numpy/numpy/blob/590ea44bf1bbcf761cdb8e66865a7e118d87cbde/pyproject.toml#L1) · [Release checkout](https://github.com/numpy/numpy-release/blob/09d67171226e2a9e263492ff377fc53f171fd0ba/.github/workflows/wheels.yml#L147-L156) · [Release build](https://github.com/numpy/numpy-release/blob/09d67171226e2a9e263492ff377fc53f171fd0ba/.github/workflows/wheels.yml#L238-L244) · [Release image and flags](https://github.com/numpy/numpy-release/blob/09d67171226e2a9e263492ff377fc53f171fd0ba/cibuildwheel.toml#L19-L39) · [Publisher run](https://github.com/numpy/numpy-release/actions/runs/47921787059/attempts/1)

### pypi · opencv-contrib-python 5.1.0.95

**Independent** `project_override` / `cmake_custom` / `no` (high confidence). **Shard** `project_override` / `null` / `no`. **Differs on `tool`.** [s07.jsonl:6](attribution/s07.jsonl#L6)

**Artifact** `opencv_contrib_python-5.1.0.95-cp37-abi3-manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`, `GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-29)`, `Intel(R) oneAPI DPC++/C++ Compiler 2026.2.0 (2026.2.0.20260915)`.

**Build** GitHub Actions. **Image** quay.io/opencv-ci/opencv-python-manylinux_2_28-x86-64:20261111. **cibuildwheel** no. [Source revision 95](https://github.com/opencv/opencv-python/tree/329633e9cd653b68e412c800966bd2d79cd1991e)

`.github/workflows/build_wheels_manylinux.yml:41–42,76–84,259–278` selects the custom x86-64 image, calls multibuild and publishes the contrib wheel. `docker/manylinux_2_28/Dockerfile_x86_64:4,138` inherits the PyPA image and replaces its LDFLAGS with `-L/ffmpeg_build/lib`. That replacement would discard full RELRO flags added to the parent image’s LDFLAGS. `setup.py:10,149–150` uses classic scikit-build/CMake for cv2. The Qt plugin is a separate target, so the case for the primary label rests on cv2 itself. [.github/workflows/build_wheels_manylinux.yml:41](https://github.com/opencv/opencv-python/blob/329633e9cd653b68e412c800966bd2d79cd1991e/.github/workflows/build_wheels_manylinux.yml#L41) · [Dockerfile_x86_64:138](https://github.com/opencv/opencv-python/blob/329633e9cd653b68e412c800966bd2d79cd1991e/docker/manylinux_2_28/Dockerfile_x86_64#L138) · [setup.py:10](https://github.com/opencv/opencv-python/blob/329633e9cd653b68e412c800966bd2d79cd1991e/setup.py#L10)

### pypi · oracledb 26.2.0

**Independent** `toolchain_default` / `manylinux_image` / `yes` (medium confidence). **Shard** `toolchain_default` / `manylinux_image` / `yes`. **Agrees on all three fields.** [s05.jsonl:13](attribution/s05.jsonl#L13)

**Artifact** `oracledb-26.2.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`, `GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-30)`.

**Build** GitHub Actions build, PyPI upload link inferred. **Image** manylinux_2_28 x86_64. **cibuildwheel** no. [Source revision v26.2.0](https://github.com/oracle/python-oracledb/tree/89b3154580bb3e90e8538d59c5a62c8df2f5bf2e)

`.github/workflows/build.yaml:59,75–78,98–116` invokes the stock image for cp315. The only project compile setting there is `PYO_COMPILE_ARGS=-g0`, appended via `setup.py:100–144`. Standard setuptools can accept the hardening flags. The public job supplies the expected wheel through GitHub Actions artifact upload. The final PyPI handoff remains unverified. The GCC 8.5 secondary string is confined to thick_impl. [.github/workflows/build.yaml:59](https://github.com/oracle/python-oracledb/blob/89b3154580bb3e90e8538d59c5a62c8df2f5bf2e/.github/workflows/build.yaml#L59) · [setup.py:100](https://github.com/oracle/python-oracledb/blob/89b3154580bb3e90e8538d59c5a62c8df2f5bf2e/setup.py#L100)

### pypi · protobuf 8.38.0rc1

**Independent** `vendored_build` / `bazel` / `no` (medium confidence). **Shard** `project_override` / `bazel` / `no`. **Differs on `root_cause`.** [s00.jsonl:6](attribution/s00.jsonl#L6)

**Artifact** `protobuf-8.38.0rc1-cp311-abi3-manylinux2014_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 10.2.1 20210130 (Red Hat 10.2.1-11)`, `clang version 18.0.0git (https://github.com/llvm/llvm-project 337597e3783fdf51a66b35b5902ff5d8c9edb9d0)`.

**Build** Separate release builder. **Image** manylinux2014 ABI with mixed GCC and Clang. **cibuildwheel** no. [Source revision v38.0-rc1](https://github.com/protocolbuffers/protobuf/tree/c7dc28b23ff55778f32fe20c6ed4d8a9b7daf478)

`version.json:3,13` maps PyPI 8.38.0rc1 to upstream v38.0-rc1. `python/dist/BUILD.bazel:388–447,508–534` matches the native cp311/abi3 Bazel target and release platform. `.github/workflows/test_python.yml:59–74` uses a separate Bazel container for tests. The public repository exposes the distribution recipe while the publish job and actual compiler action flags remain unverified. The stock manylinux or cibuildwheel variables alone do not propagate to these Bazel actions. See the follow-up above for the project-controlled release toolchain. [version.json:3](https://github.com/protocolbuffers/protobuf/blob/c7dc28b23ff55778f32fe20c6ed4d8a9b7daf478/version.json#L3) · [python/dist/BUILD.bazel:388](https://github.com/protocolbuffers/protobuf/blob/c7dc28b23ff55778f32fe20c6ed4d8a9b7daf478/python/dist/BUILD.bazel#L388) · [.github/workflows/test_python.yml:59](https://github.com/protocolbuffers/protobuf/blob/c7dc28b23ff55778f32fe20c6ed4d8a9b7daf478/.github/workflows/test_python.yml#L59)

### pypi · pymssql 2.4.7

**Independent** `project_override` / `manylinux_image` / `no` (high confidence). **Shard** `project_override` / `null` / `no`. **Differs on `tool`.** [s03.jsonl:13](attribution/s03.jsonl#L13)

**Artifact** `pymssql-2.4.7-cp315-cp315-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision v2.4.7](https://github.com/pymssql/pymssql/tree/be10b7d5a1f8029269f2635c19ae946bd48d86f4)

`.github/workflows/build_wheels.yml:99–105,251` runs cibuildwheel and publishes. `pyproject.toml:69–74` replaces Linux CFLAGS with `-Wno-incompatible-pointer-types`. `setup.py:296–307` adds arguments to the two extensions. The unconditional CFLAGS assignment blocks the image compile flags, even though LDFLAGS can still reach linking. [.github/workflows/build_wheels.yml:99](https://github.com/pymssql/pymssql/blob/be10b7d5a1f8029269f2635c19ae946bd48d86f4/.github/workflows/build_wheels.yml#L99) · [pyproject.toml:69](https://github.com/pymssql/pymssql/blob/be10b7d5a1f8029269f2635c19ae946bd48d86f4/pyproject.toml#L69) · [setup.py:296](https://github.com/pymssql/pymssql/blob/be10b7d5a1f8029269f2635c19ae946bd48d86f4/setup.py#L296)

### pypi · pywavelets 1.10.0

**Independent** `toolchain_default` / `meson_python` / `yes` (high confidence). **Shard** `toolchain_default` / `meson_python` / `yes`. **Agrees on all three fields.** [s06.jsonl:16](attribution/s06.jsonl#L16)

**Artifact** `pywavelets-1.10.0-cp315-cp315-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision v1.10.0](https://github.com/PyWavelets/pywt/tree/4bd3a5f935ce53a06a531af6fbb0ab941e753adc)

`.github/workflows/wheel_tests_and_release.yml:24–27,49–54,235–240` builds and uploads with no hardening-specific override. `pyproject.toml:8` selects meson-python. `pywt/_extensions/meson.build:79–108` builds the affected extensions with the usual Meson path, which accepts compile and linker environment flags. [.github/workflows/wheel_tests_and_release.yml:24](https://github.com/PyWavelets/pywt/blob/4bd3a5f935ce53a06a531af6fbb0ab941e753adc/.github/workflows/wheel_tests_and_release.yml#L24) · [pyproject.toml:8](https://github.com/PyWavelets/pywt/blob/4bd3a5f935ce53a06a531af6fbb0ab941e753adc/pyproject.toml#L8) · [pywt/_extensions/meson.build:79](https://github.com/PyWavelets/pywt/blob/4bd3a5f935ce53a06a531af6fbb0ab941e753adc/pywt/_extensions/meson.build#L79)

### pypi · quantlib 1.44

**Independent** `project_override` / `manylinux_image` / `no` (high confidence). **Shard** `project_override` / `null` / `no`. **Differs on `tool`.** [s11.jsonl:7](attribution/s11.jsonl#L7)

**Artifact** `quantlib-1.44-cp315-cp315t-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision v1.44](https://github.com/lballabio/QuantLib-SWIG/tree/9ac98fab4c1a7df769f715d95f2661b452898d27)

`.github/workflows/wheels.yml:355–394` compiles the free-threaded wheel and replaces x64 CXXFLAGS with `-O3 -g0`. `.ci/wheels/before_all_linux_nogil.sh:13–14` passes fixed CXXQLFLAGS to core QuantLib, and `Python/setup.py:163–170,195–202` consumes the rewritten CXXFLAGS for the SWIG wrapper. Ambient CXXFLAGS alone cannot reach either compilation unchanged. [.github/workflows/wheels.yml:355](https://github.com/lballabio/QuantLib-SWIG/blob/9ac98fab4c1a7df769f715d95f2661b452898d27/.github/workflows/wheels.yml#L355) · [.ci/wheels/before_all_linux_nogil.sh:13](https://github.com/lballabio/QuantLib-SWIG/blob/9ac98fab4c1a7df769f715d95f2661b452898d27/.ci/wheels/before_all_linux_nogil.sh#L13) · [Python/setup.py:163](https://github.com/lballabio/QuantLib-SWIG/blob/9ac98fab4c1a7df769f715d95f2661b452898d27/Python/setup.py#L163)

### pypi · semgrep 1.189.0

**Independent** `vendored_build` / `other_tool` / `no` (high confidence). **Shard** `vendored_build` / `null` / `no`. **Differs on `tool`.** [s05.jsonl:7](attribution/s05.jsonl#L7)

**Artifact** `semgrep-1.189.0-cp310.cp311.cp312.cp313.cp314.cp315.py310.py311.py312.py313.py314.py315-none-manylinux_2_34_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 11.5.0 20240719 (Red Hat 11.5.0-16)`, `GCC: (GNU) 11.5.0 20240719 (Red Hat 11.5.0-17)`.

**Build** GitHub Actions in semgrep/semgrep-proprietary. **Image** Enterprise Linux 9 family inferred from GCC and wheel tag. **cibuildwheel** no. [Source revision v1.189.0](https://github.com/semgrep/semgrep/tree/aa20ece06c260b325a7c0657bd6da380d87b1711)

PyPI provenance names `semgrep/semgrep-proprietary` and `pro-release.yml`. The public `cli/setup.py:22–24,49–59` assumes an existing semgrep-core and sets the ABI tag. `scripts/build-wheels.sh:8–13` packages that binary. Setting wheel-build flags cannot change the already built native core. The proprietary release workflow could not be inspected with the public source. [cli/setup.py:22](https://github.com/semgrep/semgrep/blob/aa20ece06c260b325a7c0657bd6da380d87b1711/cli/setup.py#L22) · [scripts/build-wheels.sh:8](https://github.com/semgrep/semgrep/blob/aa20ece06c260b325a7c0657bd6da380d87b1711/scripts/build-wheels.sh#L8) · [PyPI provenance](https://pypi.org/integrity/semgrep/1.189.0/semgrep-1.189.0-cp310.cp311.cp312.cp313.cp314.cp315.py310.py311.py312.py313.py314.py315-none-manylinux_2_34_x86_64.whl/provenance)

### pypi · snowflake-connector-python 5.3.0

**Independent** `toolchain_default` / `manylinux_image` / `yes` (medium confidence). **Shard** `toolchain_default` / `manylinux_image` / `yes`. **Agrees on all three fields.** [s02.jsonl:4](attribution/s02.jsonl#L4)

**Artifact** `snowflake_connector_python-5.3.0-cp315-cp315-manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`, `GCC: (GNU) 8.5.0 20210514 (Red Hat 8.5.0-30)`, `Linker: LLD 21.1.8 (/checkout/src/llvm-project/llvm 00d23d10dc48c6bb9d57ba96d4a748d85d77d0c7)`, `rustc version 1.94.1 (e408947bf 2026-03-25)`.

**Build** GitHub Actions build, PyPI upload link inferred. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision snowflake-connector-python/5.3.0](https://github.com/snowflakedb/drivers/tree/7add78d39d8f3eed8266d4d4eed0005c5aedfbb8)

`.github/workflows/_build-python-wheels.yml:508–519` builds the wheel under 2.28. `python/hatch_build.py:122–124,290–321,323–355` compiles the affected Arrow extension with setuptools, preserving ambient flags besides selecting a C or C++ standard. The separate Cargo step at workflow lines 377–384 explains Rust/LLD comments elsewhere in the wheel. [.github/workflows/_build-python-wheels.yml:508](https://github.com/snowflakedb/drivers/blob/7add78d39d8f3eed8266d4d4eed0005c5aedfbb8/.github/workflows/_build-python-wheels.yml#L508) · [python/hatch_build.py:122](https://github.com/snowflakedb/drivers/blob/7add78d39d8f3eed8266d4d4eed0005c5aedfbb8/python/hatch_build.py#L122)

### pypi · statsmodels 0.15.0

**Independent** `toolchain_default` / `meson_python` / `yes` (medium confidence). **Shard** `toolchain_default` / `meson_python` / `yes`. **Agrees on all three fields.** [s03.jsonl:9](attribution/s03.jsonl#L9)

**Artifact** `statsmodels-0.15.0-cp315-cp315-manylinux_2_27_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions in MacPython/statsmodels-wheels candidate. **Image** manylinux_2_28 x86_64 inferred. **cibuildwheel** yes. [Source revision v0.15.0](https://github.com/statsmodels/statsmodels/tree/278ff9950636cdd4939b4055e339a8e681d79cab)

The release-window wheel workflow builds cp315 x64 from `v0.15.0` using cibuildwheel. `pyproject.toml:1–3` selects meson-python and `statsmodels/nonparametric/meson.build:1–16` compiles the affected extensions. Meson honors the proposed flags. The auxiliary workflow stages wheels on Anaconda. The specific PyPI upload could not be tied to that run. [pyproject.toml:1](https://github.com/statsmodels/statsmodels/blob/278ff9950636cdd4939b4055e339a8e681d79cab/pyproject.toml#L1) · [statsmodels/nonparametric/meson.build:1](https://github.com/statsmodels/statsmodels/blob/278ff9950636cdd4939b4055e339a8e681d79cab/statsmodels/nonparametric/meson.build#L1) · [Release-window wheel matrix](https://github.com/MacPython/statsmodels-wheels/blob/93228b727b13852b01410ed937a48ebd5b4f1448/.github/workflows/build-wheels.yml#L21-L49) · [Build invocation](https://github.com/MacPython/statsmodels-wheels/blob/93228b727b13852b01410ed937a48ebd5b4f1448/.github/workflows/build-wheels.yml#L70-L79)

### pypi · tree-sitter-go 0.25.0

**Independent** `toolchain_default` / `manylinux_image` / `yes` (medium confidence). **Shard** `toolchain_default` / `manylinux_image` / `yes`. **Agrees on all three fields.** [s07.jsonl:21](attribution/s07.jsonl#L21)

**Artifact** `tree_sitter_go-0.25.0-cp310-abi3-manylinux1_x86_64.manylinux_2_28_x86_64.manylinux_2_5_x86_64.whl`. **Gaps** canary, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-7)`.

**Build** GitHub Actions via tree-sitter/workflows. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision v0.25.0](https://github.com/tree-sitter/tree-sitter-go/tree/1547678a9da59885853f5f5cc8a99cc203fa2e2c)

`.github/workflows/publish.yml:30–35` delegates PyPI builds. The release-window reusable workflow uses cibuildwheel 3.1. `pyproject.toml:1–3,30–32` selects setuptools/cp310 and `setup.py:10–25,61–69` appends language and visibility options. Setuptools can consume the compiler/linker environment. The 2.28 tag and GCC 14.2.1-7 are consistent with that image. [.github/workflows/publish.yml:30](https://github.com/tree-sitter/tree-sitter-go/blob/1547678a9da59885853f5f5cc8a99cc203fa2e2c/.github/workflows/publish.yml#L30) · [pyproject.toml:1](https://github.com/tree-sitter/tree-sitter-go/blob/1547678a9da59885853f5f5cc8a99cc203fa2e2c/pyproject.toml#L1) · [setup.py:10](https://github.com/tree-sitter/tree-sitter-go/blob/1547678a9da59885853f5f5cc8a99cc203fa2e2c/setup.py#L10) · [Release-window cibuildwheel job](https://github.com/tree-sitter/workflows/blob/4496d01d44b1c60efe484a98756b5544f07f1db2/.github/workflows/package-pypi.yml#L117-L135)

### pypi · xxhash 4.1.0

**Independent** `toolchain_default` / `manylinux_image` / `yes` (high confidence). **Shard** `toolchain_default` / `manylinux_image` / `yes`. **Agrees on all three fields.** [s01.jsonl:20](attribution/s01.jsonl#L20)

**Artifact** `xxhash-4.1.0-cp315-cp315-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl`. **Gaps** canary, FORTIFY, full RELRO. **Compiler** `GCC: (GNU) 14.2.1 20250110 (Red Hat 14.2.1-11)`.

**Build** GitHub Actions. **Image** manylinux_2_28 x86_64. **cibuildwheel** yes. [Source revision v4.1.0](https://github.com/ifduyue/python-xxhash/tree/fee71df086d9a065ec648b1b47ae8a5ae8b4c5a0)

`.github/workflows/build.yml:57–67,151–169,257` builds and uploads with cibuildwheel 4.3.5. `setup.py:29–45` builds the C binding and xxHash source via a standard setuptools Extension. `pyproject.toml:1–16` leaves Linux hardening flags to the environment. [.github/workflows/build.yml:57](https://github.com/ifduyue/python-xxhash/blob/fee71df086d9a065ec648b1b47ae8a5ae8b4c5a0/.github/workflows/build.yml#L57) · [setup.py:29](https://github.com/ifduyue/python-xxhash/blob/fee71df086d9a065ec648b1b47ae8a5ae8b4c5a0/setup.py#L29) · [pyproject.toml:1](https://github.com/ifduyue/python-xxhash/blob/fee71df086d9a065ec648b1b47ae8a5ae8b4c5a0/pyproject.toml#L1) · [Paired rebuilds](fix-REPORT.md#results)

## Verification

- `python3 -I` under the project Python 3.12 environment drew the sample, joined versions and digests, and calculated the Wilson intervals.
- `git ls-remote`, `git clone --depth 1 --filter=blob:limit=2m --no-checkout --no-recurse-submodules`, `git rev-parse`, `git ls-tree`, and `git cat-file` established source revisions and read the published build definitions.
- `readelf --wide -p .comment` checked the manifest-matched artifacts. `openssl x509 -inform DER -noout -text` read certificate identity from PyPI provenance.
