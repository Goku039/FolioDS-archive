#!/bin/bash
# Populate an authenticated APT download cache while the firmware compiles.
# Re-run APT against the boot runner's own package lists before executing QEMU.
set -euo pipefail
packages=(qemu-system-arm qemu-utils mtools exfatprogs exfat-fuse lz4 fdisk python3-cryptography)
if [[ $(uname -m) == aarch64 ]]; then
    packages+=(gcc)
else
    packages+=(gcc-aarch64-linux-gnu libc6-dev-arm64-cross)
fi
options=()
case "${1:-}" in
    download) options+=(--download-only) ;;
    install) ;;
    *) exit 2 ;;
esac
cache=${RUNNER_TEMP:?}/boot-debs
mkdir -p "$cache"
sudo apt-get -o Acquire::Retries=3 update
sudo apt-get -o Acquire::Retries=3 -o Dir::Cache::archives="$cache" install -y "${options[@]}" "${packages[@]}"
sudo chown -R "$(id -u):$(id -g)" "$cache"
