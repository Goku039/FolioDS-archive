#!/usr/bin/env bash
# Test both installed AArch64 libraries from an extracted Folio DS root.
# Supply a trusted root. The test runs its nds-buttons script on a temporary config.
set -euo pipefail
root=$(realpath "${1:?supply an extracted RG DS Plus root}")
here=$(cd "$(dirname "$0")" && pwd)
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
cd "$work"
mkdir config
cp "$root/usr/share/drastic/config/drastic.cfg" config/drastic.cfg
flags=()
if [[ -n ${SYSROOT:-} ]]; then flags+=("--sysroot=$SYSROOT"); fi
"${CC:-aarch64-linux-gnu-gcc}" "${flags[@]}" -O2 -Wall -Wextra -Werror \
    "$here/test-superdrastic-hotkeys.c" -ldl -o hotkeys
export NDS_BUTTONS_SETTINGS="$work/settings.conf"
for mode in default remapped; do
    cp "$root/etc/banana/settings.conf" "$NDS_BUTTONS_SETTINGS"
    save=30 load=31
    if [[ $mode == remapped ]]; then
        printf '\nnds_btn_l2 = save\nnds_btn_r2 = load\n' >> "$NDS_BUTTONS_SETTINGS"
        save=6 load=7
    fi
    swap=$(sh "$root/usr/libexec/banana/nds-buttons" drastic config/drastic.cfg)
    for name in libsuperdrastic.so libsuperdrastic-vm.so; do
        timeout 15 qemu-aarch64 -L "$root" -E LD_LIBRARY_PATH=/usr/lib:/lib \
            -E DSFLIP_SWAP_BUTTONS="$swap" ./hotkeys "$root/usr/lib/superdrastic/$name" "$save" "$load"
    done
done
