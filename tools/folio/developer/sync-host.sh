#!/bin/bash
# Ubuntu 24.04 x86 hosted runners. Limit only network work, never dpkg or a test.
set -euo pipefail
packages=(g++ make pkg-config libfreetype-dev libdrm-dev zlib1g-dev imagemagick curl openssl)
options=(-o Acquire::Retries=1 -o Acquire::Languages=none)

fetch() {
    sudo timeout -k 10s "$1" apt-get "${options[@]}" update --error-on=any &&
        sudo timeout -k 10s "$1" apt-get "${options[@]}" --download-only install -y "${packages[@]}"
}

# A slow trickle never trips APT's connection timeout. Retry once on an
# independent mirror with a fresh signed index and the same package list.
if ! fetch 90s; then
    echo '::warning::Runner mirror slow or unavailable. Retrying from Ubuntu.'
    sources=${RUNNER_TEMP:?}/folio-sync.list
    cat > "$sources" <<'LIST'
deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://archive.ubuntu.com/ubuntu noble main restricted universe multiverse
deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://archive.ubuntu.com/ubuntu noble-updates main restricted universe multiverse
deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://archive.ubuntu.com/ubuntu noble-backports main restricted universe multiverse
deb [signed-by=/usr/share/keyrings/ubuntu-archive-keyring.gpg] https://security.ubuntu.com/ubuntu noble-security main restricted universe multiverse
LIST
    options+=(-o "Dir::Etc::sourcelist=$sources" -o Dir::Etc::sourceparts=-)
    fetch 180s
fi
sudo apt-get "${options[@]}" --no-download install -y "${packages[@]}"
