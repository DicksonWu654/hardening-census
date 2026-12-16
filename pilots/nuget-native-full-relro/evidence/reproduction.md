# Reproducing the NuGet RELRO checks

Run from this job directory. The input preparer fetches pinned release checkouts, source archives and the published NuGet assets. It applies each mail patch to the release checkout. The commit bundles use active upstream branch bases recorded in each target's commit.txt.

```bash
bash evidence/prepare-build-inputs.sh
```

To import an exact commit, fetch the base in commit.txt into a fork checkout, then fetch refs/heads/nuget/full-relro from commit.bundle. Each patch.diff can also be applied with git am to its recorded base.

Run every image pull and build against the 85 GiB gate in build-space.sh. The scripts use three compile jobs. The Magick.Native recipe also needs a three-CPU Docker cpuset because ImageMagick's release script uses nproc. Image digests are in build-inputs.tsv. The evidence scripts take the workspace at /job and write the comparison records under targets.

| Target | Release source and build entry point | Managed verification |
| --- | --- | --- |
| PlatformHeads | DiffEngine 21.2.2 with PlatformHeads 0.18.1, raylib 6.0 and ImGui v1.92.9b. Run platformheads-build.sh in the pinned manylinux_2_28 image. | Run platformheads-suites.sh for PlatformHeads and the DiffEngine solution. Run diffengine-viewer-pair.sh for the unprivileged paired viewer and Xvfb suites. |
| Magick.Native | Magick.Native 2026.1207.1204, ImageMagick at the linked source pin and the publisher's static dependencies. Run magick-build.sh in the pinned Ubuntu 20.04 image with a three-CPU cpuset. | Run magick-managed-suite.sh in the pinned .NET SDK image. |
| libmongocrypt | Run mongocrypt-build.sh 1.21.1 in the pinned Bullseye buildpack image. Use the centos7 argument in the manylinux2014 image to record an older glibc pair. | The native runner invokes the offline CTest suite and repeats it under LD_BIND_NOW. |
| LibGit2Sharp.NativeBinaries | Run libgit2sharp-bundled-regex.sh in the pinned Bullseye buildpack image. It invokes the package build script, then rebuilds with the native Clar harness enabled. | Run libgit2sharp-managed-suite.sh in the pinned .NET SDK image. |
| New Relic | No build is needed for the published profiler probe. Run newrelic-load.py in a Debian Python container against the x64 asset with RTLD_LAZY and RTLD_NOW. | The separate CoreCLR log captures startup with the published profiler and both binding modes. |

Check the exit code, readelf excerpts and export, glibc and dependency diffs. Compare the entire version-needs record, including the highest GLIBC requirement. Check logs to verify that managed test processes loaded the rebuilt asset. Each target directory contains the maintainer draft and the evidence for its verdict. [Build inputs](build-inputs.tsv) · [Results](../RESULT.md)
