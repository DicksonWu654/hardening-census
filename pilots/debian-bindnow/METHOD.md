# Trial method

The sample is a targeted set of 58 Sid sources. It covers X11 client libraries and an Xorg driver, GStreamer, PAM, NSS, PKCS#11, GIO, image loaders and coders, SASL, Python, Perl and Ruby extensions, and shared libraries. The cohort records the runtime packages and extra probe for each source. APT authenticated the Debian archive snapshot from 16 December 2026 at 14:55:23 UTC. The source and amd64 index checksums match the snapshot's signed release metadata. The runner selects the latest source version in that snapshot. [Cohort](cohort.tsv) · [Index checks](logs/cohort-index.tsv) · [Signed InRelease](reference/InRelease) · [APT log](logs/provision.log)

Both arms use the same official Debian amd64 image, upgraded to the snapshot. For each source, the runner fetches the source once and installs one set of build dependencies. Each arm extracts a clean copy at the same path and builds the binary packages with the package's normal tests enabled. Both copies get the same local version suffix and changelog timestamp so test dependency resolution can distinguish their binary packages from the archive builds. The build deadline is 45 minutes per arm. [Official image](logs/official-image.log) · [Toolchain versions](logs/provision.log) · [Build runner](build-package.sh)

The stock arm uses unmodified dpkg-buildflags. The bindnow arm changes only the default value of bindnow in the installed Debian vendor module. This matches the executable part of the proposed patch and preserves package-level overrides set by debian/rules. Setting a maintenance environment variable at the container boundary would depend on how each package handles that variable. Each arm records dpkg-buildflags and the behavior under explicit bindnow and RELRO opt-outs. The upstream patch also updates the manual. [Patch](patch.diff)

The ELF scan checks magic bytes in every rebuilt binary and installer package and records the GNU_RELRO header, BIND_NOW or NOW dynamic flag, ELF type and hash. It retains relocatable and debug objects in the inventory. The eligible RELRO population uses dynamically linked executable and DSO members outside debug packages. Matches use binary package name and installed path. Both dynamic flags spellings are recognized. [Readelf scanner](scan.py)

Runtime arms start in fresh Docker containers. Each uses only its own rebuilt binary packages in a local APT repository alongside the same signed Debian snapshot. The runner installs the selected rebuilt packages at their local versions, verifies installed ELF hashes, runs the consumer or plugin probe, and invokes the package's declared tests with autopkgtest's null runner. It repeats installed-package verification afterward. The null runner shares the container filesystem and lacks machine isolation and reboot support. The source-package build tests, autopkgtest outcomes and extra probes are recorded separately. Runtime probes use the binary packages listed in the cohort, allowing for mutually exclusive GSSAPI variants and other unselected flavors. All emitted binary packages, including flavors that the runtime probe does not install, are included in the ELF scan. [Runtime runner](runtime.sh) · [Probes](probes.sh) · [Installed ELF verification](verify-installed.py)

The timing runner stages corresponding DSOs from both rebuilt package sets and pins the worker to one available logical CPU. It warms up both variants and alternates their order in 31 pairs per library. One fresh process times RTLD_LAZY dlopen internally. Another measurement times a fresh true process with the corresponding DSO preloaded. The JSON preserves the raw in-process and end-to-end samples. The host is shared and page caches are warm. [Timing driver](timing.py) · [C load probe](dlopen.c)

## Reproduction

Check the free space on the Docker host. Use a dedicated working directory with at least 85 GiB free on the host root filesystem. Build with at most six compile jobs. Start the pinned image below, provision the snapshot, and save the provisioned container as the local trial image. The image is useful only for the trial and may be removed when done.

```sh
df -h /
docker pull --platform linux/amd64 debian@sha256:06889db0e48042b40d026b4505858812e4cb29f5cf7822189bb5be6522b4bee0
df -h /
docker run --pull never --platform linux/amd64 --init --name wave3-debian-bindnow-base \
    --mount "type=bind,src=$PWD/provision.sh,dst=/provision.sh,readonly" \
    debian@sha256:06889db0e48042b40d026b4505858812e4cb29f5cf7822189bb5be6522b4bee0 bash /provision.sh
docker commit wave3-debian-bindnow-base wave3-debian-bindnow:trial
mkdir -p .scratch logs
python3 -I run.py
python3 -I report.py
```

The runner checks capacity before each build and permits up to two concurrent lanes with three compilation jobs each. It records phase exits and retains compressed build and runtime logs, build receipts and ELF inventories. It deletes each package's container layers and working files. Supplying explicit source names to run.py limits the trial to those sources. The published cohort and index records are included in the pilot. [Capacity and run log](logs/run.jsonl)
