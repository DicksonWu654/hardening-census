# Pilot evidence

Each pilot includes a maintainer summary, a detailed report, a patch and the available build, ELF, runtime and timing records. The checksum manifests identify the original binary artifacts. The binaries are external to this repository. Paths and host labels in the logs have been anonymized. In the Homebrew logs, `/opt/homebrew` stands for the Linuxbrew prefix used in the builds.

| Pilot | Summary | Evidence | Patch | Artifact SHA-256 |
| --- | --- | --- | --- | --- |
| msgpack x86-64 manylinux wheels | [Result](msgpack/RESULT.md) | [Builds, release matrix and timings](msgpack/EVIDENCE.md) | [NOW-only](msgpack/logs/msgpack-evidence/setup-now.diff) | [Wheel hashes](msgpack/artifacts/SHA256SUMS) |
| Parcel watcher x64 glibc prebuild | [Result](parcel/RESULT.md) | [ELF, Node floor and dependent tests](parcel/EVIDENCE.md) | [Release workflow](parcel/logs/parcel-release.patch) | [Tarball and addon hashes](parcel/artifacts/SHA256SUMS) |
| Fedora shadow stack | [Result](fedora-shstk/RESULT.md) | [Runtime matrix and ELF checks](fedora-shstk/EVIDENCE.md) | [msgpack CET](fedora-shstk/logs/msgpack-cet.patch) | [Wheel hashes](fedora-shstk/artifacts/SHA256SUMS) |
| Homebrew Linux bottles | [Result](homebrew/RESULT.md) | [Paired builds, bottle scans and timings](homebrew/EVIDENCE.md) | [Superenv shared links](homebrew/evidence/shared-now.patch) | [Bottle hashes](homebrew/artifacts/SHA256SUMS) |
| Homebrew top 100, immediate binding for shared links | [Results](homebrew-top100/RESULTS.md) | [Machine-readable results](homebrew-top100/results.json) and [paired build logs](homebrew-top100/logs/) | [Brew shim change](https://github.com/Homebrew/brew/pull/25040) | Pinned image and core revisions in the results |
| manylinux_2_28 with full RELRO by default, 40 top PyPI projects | [Results](manylinux-default-now/RESULTS.md) | [Machine-readable results](manylinux-default-now/results.json) and [build, test and timing logs](manylinux-default-now/logs/) | [GCC specs change](manylinux-default-now/gcc-now.specs) and [image recipe](manylinux-default-now/Dockerfile) | Pinned image digest in the results |
| node-gyp with full RELRO by default, 22 top npm addons | [Results](npm-node-gyp-default/RESULTS.md) | [Machine-readable results](npm-node-gyp-default/results.json) and [build, test and load logs](npm-node-gyp-default/logs/) | [node-gyp addon.gypi change](https://github.com/nodejs/node-gyp/issues/3406) | Release commits in the results |

The published [msgpack wheel](../scanner-cli/samples/msgpack-published-cp314.json) and [Parcel addon](../scanner-cli/samples/parcel-watcher-published-2.6.0.json) also have standalone scanner reports. The [Fedora census](../reports/eco/fedora.md), [Homebrew census](../reports/eco/homebrew.md) and [toolchain probes](../reports/toolchain-matrix.md#measured-matrix) provide the wider context.
