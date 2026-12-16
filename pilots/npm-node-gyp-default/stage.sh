set -euo pipefail
cd "$(dirname "$0")"
trial_container=npm-relro-wave3
trial_image=buildpack-deps@sha256:53cc146418fe93a530d1e2dc2deac5ed5b075e3612d5e17ab3b5f6bfaade48fb
trial_space() {
    df -h /
    [ "$(df -B1 --output=avail / | tail -1)" -ge 91268055040 ]
}

if [ -d .trial ]; then
    printf '%s\n' 'The .trial directory already exists.'
    exit 1
fi
trial_space
if ! docker image inspect "$trial_image" >/dev/null 2>&1; then
    docker pull "$trial_image"
fi
mkdir -p .trial/archives logs/packages
python3 -I - <<'PY'
import concurrent.futures
import hashlib
import json
import pathlib
import shutil
import urllib.request

sources = json.loads(pathlib.Path("inputs/sources.json").read_text())
archives = pathlib.Path(".trial/archives")
items = []
for source in sources:
    if "sha256" not in source:
        continue
    items.append((source["id"] + ".tgz", source["url"], source["sha256"]))
    items.extend((sm["archive"], sm["url"], sm["sha256"]) for sm in source.get("submodules", []))

def fetch(item):
    filename, url, expected = item
    target = archives / filename
    request = urllib.request.Request(url, headers={"User-Agent": "hardening-census/0.1"})
    with urllib.request.urlopen(request, timeout=90) as response, target.open("wb") as stream:
        shutil.copyfileobj(response, stream)
    with target.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
    if actual != expected:
        raise RuntimeError(f"Unexpected SHA-256 for {filename}")

with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    list(pool.map(fetch, items))
PY

trial_space
docker run --rm -d --pull=never --init --name "$trial_container" \
    -v "$PWD:/evidence:ro" -v "$PWD/.trial:/trial" -v "$PWD/logs:/logs" "$trial_image" sleep infinity

trial_space
docker exec "$trial_container" bash -euo pipefail -c '
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends libcairo2-dev libpango1.0-dev libjpeg-dev libgif-dev librsvg2-dev libsecret-1-dev gnome-keyring dbus-x11 libzstd-dev liblzma-dev cmake ninja-build brotli
apt-get clean
rm -rf /var/lib/apt/lists/*
' > logs/system-deps.log 2>&1

trial_space
docker exec "$trial_container" bash -euo pipefail -c '
mkdir -p /trial/node /trial/tmp /trial/npm-cache /trial/gyp /trial/home
export TMPDIR=/trial/tmp
cd /trial/node
v=26.15.0
tarfile=node-v$v-linux-x64.tar.xz
curl -fsSL --retry 3 "https://nodejs.org/dist/v$v/$tarfile" -o "$tarfile"
curl -fsSL --retry 3 "https://nodejs.org/dist/v$v/SHASUMS256.txt" | awk -v f="$tarfile" "\$2==f" | sha256sum -c
tar -xJf "$tarfile"
rm "$tarfile"
ln -s "node-v$v-linux-x64" lts
git -c safe.directory=/evidence/node-gyp -C /evidence/node-gyp archive HEAD | tar -x -C /trial/gyp
cmp /trial/gyp/addon.gypi /evidence/inputs/addon-now.gypi
export PATH=/trial/node/lts/bin:$PATH HOME=/trial/home npm_config_cache=/trial/npm-cache
cd /trial/gyp
npm install --ignore-scripts --legacy-peer-deps --no-fund --no-audit
cp -a /trial/gyp /trial/gyp-stock
cp /evidence/inputs/addon-stock.gypi /trial/gyp-stock/addon.gypi
node --version
npm --version
gcc --version | head -1
ldd --version | head -1
node bin/node-gyp.js --version
' > logs/bootstrap.log 2>&1

docker exec "$trial_container" bash -euo pipefail -c '
mkdir -p /trial/watchman
cd /trial/watchman
curl -fsSL --retry 2 https://github.com/facebook/watchman/releases/download/v2024.01.22.00/watchman-v2024.01.22.00-linux.zip -o watchman.zip
printf "%s\n" "b5c3ffa311b3cb321180efbd89268fc8d450443d79732fa308721240ef575192  watchman.zip" | sha256sum -c
unzip -q watchman.zip
curl -fsSL --retry 2 https://archive.ubuntu.com/ubuntu/pool/main/o/openssl/libssl1.1_1.1.1f-1ubuntu2.24_amd64.deb -o libssl.deb
printf "%s\n" "7cf39d70a639017d1dd7c8d36daa2258063608688e449fddf40ffdd46f992a78  libssl.deb" | sha256sum -c
dpkg-deb -x libssl.deb libssl
root=/trial/watchman/watchman-v2024.01.22.00-linux
mkdir -p /usr/local/var/run/watchman
cp "$root"/lib/*.so.* /usr/local/lib/
cp /trial/watchman/libssl/usr/lib/x86_64-linux-gnu/libcrypto.so.1.1 /usr/local/lib/
install "$root/bin/watchman" /usr/local/bin/watchman
ldconfig
watchman --version
rm -rf /trial/watchman
' > logs/watchman-setup.log 2>&1

docker exec "$trial_container" bash -euo pipefail -c '
export PATH=/trial/node/lts/bin:$PATH HOME=/trial/home TMPDIR=/trial/tmp npm_config_cache=/trial/npm-cache
npm install --prefix /trial/pnpm --ignore-scripts --no-fund --no-audit pnpm@10.15.0
' > logs/pnpm-setup.log 2>&1
