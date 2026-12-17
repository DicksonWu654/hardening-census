#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8
find /etc/apt/sources.list.d -maxdepth 1 -type f -delete
cat > /etc/apt/sources.list.d/sid.sources <<'SOURCES'
Types: deb deb-src
URIs: http://snapshot.debian.org/archive/debian/20261216T145523Z/
Suites: sid
Components: main
Signed-By: /usr/share/keyrings/debian-archive-keyring.gpg
Check-Valid-Until: no
SOURCES
cat > /etc/apt/apt.conf.d/90census <<'APT'
Acquire::Retries "2";
Acquire::http::Timeout "30";
Acquire::https::Timeout "30";
Acquire::Languages "none";
Acquire::PDiffs "false";
APT
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d
chmod 755 /usr/sbin/policy-rc.d
apt-get update
apt-get -y dist-upgrade
apt-get install -y --no-install-recommends build-essential dpkg-dev debhelper fakeroot     autopkgtest autodep8 apt-utils binutils ca-certificates procps python3 file dctrl-tools zstd xz-utils
useradd -m -s /bin/bash builder
apt-get clean
dpkg-query -W -f='${binary:Package}\t${Version}\n'
gcc --version
ld --version
sha256sum /var/lib/apt/lists/*InRelease
dpkg --print-architecture
dpkg-buildflags --query
