#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")"
mkdir -p tmp/setup/home tmp/setup/home-seed logs/colo1
export TMPDIR="$PWD/tmp"
image=ghcr.io/homebrew/brew@sha256:a86cbcbaf0f2386dc9ff4bce963f96124cfee8612234bf9218a216a6841d8d9e
stock=2c01a698fbf5bfb7b5bca2c510ebf179097263fb
patched=218654aac4988ff71a188f65fa060cd8844b52e6
core=ecf7e9edd12b39eb25fbde38c53cd0073f0331a9
common=(--rm --pull=never --platform linux/amd64 --log-driver none --label org.homebrew.census=brew-top100-colo1 --cap-drop ALL --security-opt no-new-privileges)
suffix=${PREPARE_LOG_SUFFIX:-}

df -Pk / /work | awk 'NR == 2 { root=$4 } NR == 3 { work=$4 } END { exit !(root >= 15*1024^2 && work >= 60*1024^2) }'
if ! docker image inspect "$image" >/dev/null 2>&1; then
  docker pull --platform linux/amd64 "$image"
fi

if [[ ! -s tmp/setup/candidate.bundle || ! -d tmp/setup/core/.git ]]; then
  docker run "${common[@]}" --name census100-colo1-pins --read-only --user "$(id -u):$(id -g)" \
    --env GIT_CONFIG_GLOBAL=/workspace/home/gitconfig --env TMPDIR=/workspace/home \
    --mount "type=bind,src=$PWD/tmp/setup,dst=/workspace" \
    "$image" /bin/bash -euc '
      cd /workspace
      stock=$1
      patched=$2
      core=$3
      git init -q brew
      git -C brew fetch --no-tags --depth=2 https://github.com/DicksonWu654/brew.git "$patched"
      test "$(git -C brew rev-parse FETCH_HEAD)" = "$patched"
      test "$(git -C brew rev-parse FETCH_HEAD^)" = "$stock"
      git -C brew update-ref refs/heads/candidate "$patched"
      git -C brew diff --stat "$stock" "$patched"
      git -C brew bundle create /workspace/candidate.bundle "$stock"..candidate
      git init -q core
      git -C core config remote.origin.url https://github.com/Homebrew/homebrew-core.git
      git -C core fetch --no-tags --depth=1 origin "$core"
      git -C core checkout --detach FETCH_HEAD
      test "$(git -C core rev-parse HEAD)" = "$core"
      printf "stock %s\npatched %s\ncore %s\n" "$stock" "$patched" "$core"
    ' pins "$stock" "$patched" "$core" 2>&1 | gzip -c > "logs/colo1/preparation$suffix.log.gz"
fi

if [[ ! -d tmp/setup/home-seed/.linuxbrew/Homebrew/.git ]]; then
  setfacl -m "u:1000:rwx,d:u:1000:rwx,d:u:$(id -u):rwx" tmp/setup/home-seed
  docker run "${common[@]}" --name census100-colo1-home-seed --read-only --network none \
    --mount "type=bind,src=$PWD/tmp/setup/home-seed,dst=/study-home-seed" \
    "$image" /bin/bash -euo pipefail -c '
      cd /home/linuxbrew
      tar --exclude=.linuxbrew/Homebrew/Library/Taps/homebrew/homebrew-core -cf - .linuxbrew |
        tar --no-same-owner -C /study-home-seed -xf -
      brew_repo=/study-home-seed/.linuxbrew/Homebrew
      test "$(git -C "$brew_repo" rev-parse HEAD)" = "$1"
      git -C "$brew_repo" diff --quiet HEAD --
      test -z "$(find /study-home-seed/.linuxbrew/Cellar -mindepth 1 -maxdepth 1 -print -quit)"
      printf "Pinned image stock worktree %s\n" "$1"
    ' verify "$stock" 2>&1 | gzip -c > "logs/colo1/image-home$suffix.log.gz"
fi
