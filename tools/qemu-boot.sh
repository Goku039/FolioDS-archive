#!/bin/sh
# A Folio DS RG DS Plus card image booted in QEMU: the whole system from the kernel to the menu, with no handheld. The VM is
# QEMU's "virt" machine with the card on a PCI SDHCI (so it is mmcblk0, as on the RG DS Plus: the first boot makes the
# data partition on it), two 640x480 panels on a virtio GPU, a virtio keyboard and tablet for the buttons and the
# touchscreen, and the serial console carrying the boot's progress and the menu's log (banana.console=1).
#
#   tools/qemu-boot.sh <banana-*.img[.gz]> [out dir]       the boot test (below); exit 0 when everything passed
#   tools/qemu-boot.sh <banana-*.img[.gz]> --interactive   a window with the two panels: arrows, Enter = A,
#                                                          Backspace = B, X, Y, PgUp/PgDn = L/R, S = Start, Tab = Select
#
# The test: a first boot (the data partition made, the menu on both panels, screenshots, Classic setup, initial
# power-off), both DS launchers, a UI install and switch back, then boot logs and resume integrity.
# Needs qemu-system-aarch64, qemu-img, mtools, lz4, python3 with cryptography, openssl, sfdisk and
# root (or sudo; without either, udisks: udisksctl) for mounting the card's exFAT partition. QEMU runs the ARM
# code by translation: a boot takes a minute or two on a PC.
set -e
IMG=$1; OUT=${2:-qemu-out}
[ -n "$IMG" ] && [ -f "$IMG" ] || { echo "usage: $0 <banana-*.img[.gz]> [out dir | --interactive]" >&2; exit 2; }
HERE=$(cd "$(dirname "$0")/.." && pwd)
MODE=test; [ "$OUT" = --interactive ] && { MODE=interactive; OUT=qemu-out; }
. "$HERE/tools/qemu-lib.sh"
if [ $MODE = interactive ]; then
    run_qemu -display gtk -serial stdio
    exit $?
fi

# measuring, over the VM's SSH: what the system costs from inside: memory, the menu's and bananad's own, how idle the
# CPUs are
measure() {     # measure <name>: the VM's resources, into $OUT/resources-<name>.txt and the log
    wait_ssh "$1" || return 1
    vm 'sh -s' > "$OUT/resources-$1.txt" <<'VM'
echo "--- memory (kB): total, used by everything, available, free, cached"
awk '/^MemTotal/{t=$2} /^MemAvailable/{a=$2} /^MemFree/{f=$2} /^Cached/{c=$2} END{printf "total %d  used %d  available %d  free %d  cached %d\n", t, t-a, a, f, c}' /proc/meminfo
echo "--- each program's own memory (RSS, kB)"
for p in /proc/[0-9]*; do n=$(cat $p/comm 2>/dev/null); r=$(awk '/^VmRSS/{print $2}' $p/status 2>/dev/null); [ -n "$r" ] && printf '%8d %s\n' "$r" "$n"; done | sort -rn | head -n 8
echo "--- the CPUs over 5 s: idle share"
read c u n s i rest < /proc/stat; sleep 5; read c u2 n2 s2 i2 rest < /proc/stat
echo "idle $(( (i2 - i) * 100 / ((u2 + n2 + s2 + i2) - (u + n + s + i)) ))%  (user+nice+sys $(( (u2 + n2 + s2) - (u + n + s) )) ticks, idle $(( i2 - i )) ticks)"
echo "--- the root, the modules, uptime"
df -h / | tail -n 1 | awk '{print "root " $2 " (" $3 " used)"}'
cut -d' ' -f1,2 /proc/modules | tr '\n' ' '; echo
awk '{print "uptime " $1 " s"}' /proc/uptime
VM
    sed 's/^/    /' "$OUT/resources-$1.txt"
}

# ---- the test ------------------------------------------------------------------------------------------------

wait_poweroff() {
    wait_for "reboot: Power down" 65 "$1: guest powered off"
    wait "$QEMU"
    QEMU=
    cp "$OUT/serial.log" "$OUT/$1-serial.log"
}

shutdown_folio() {
    key s; sleep 2; shot "$1-settings"
    key y; sleep 2; key down; shot "$1-power"
    key ret; sleep 1; key ret
    wait_for 'banana-ui: shutting down' 30 "$1: shut down from Settings"
    wait_poweroff "$1"
}

launch_ds() {
    # The empty slot is disabled. Move from PictoChat to Game Library.
    shot "$1-home"
    key down ret; sleep 2; shot "$1-library"
    key ret
    wait_for "starting nds: .*run-nds .*/$2[.]nds" 30 "$1: launched the selected DS fixture"
}

# Sign a copy of slot A with an ephemeral test key. Keep its version intact.
# Only its public half is copied into the disposable VM. No release key or OTA.
make_update() (
    set -e
    work=$(mktemp -d "$OUT/update.XXXXXX")
    trap 'rm -rf "$work"' EXIT
    src=$work/payload
    mkdir "$src"
    for f in Image boot-confirm rk3568-anbernic-rg-ds-plus.dtb; do
        mcopy -n -o -i "$CARD@@$BOOT_AT" "::/a/$f" "$src/$f"
    done
    off=$(part_offset 2)
    python3 - "$CARD" "$off" "$(part_size 2)" "$src/rootfs.squashfs" <<'PY'
import sys
with open(sys.argv[1], 'rb') as f, open(sys.argv[4], 'xb') as dst:
    pos, limit = map(int, sys.argv[2:4])
    f.seek(pos)
    header = f.read(48)
    size = (int.from_bytes(header[40:48], 'little') + 4095) & ~4095
    if header[:4] != b'hsqs' or not 0 < size <= limit:
        sys.exit('Invalid slot A filesystem')
    f.seek(pos)
    while size:
        chunk = f.read(min(size, 1048576))
        if not chunk:
            sys.exit('Incomplete slot A')
        dst.write(chunk)
        size -= len(chunk)
PY
    echo rgds-plus > "$src/board"
    echo "$next" > "$src/VERSION"
    openssl genpkey -algorithm ED25519 -out "$work/test.pem"
    openssl pkey -in "$work/test.pem" -pubout -out "$OUT/test.pub"
    python3 "$HERE/tools/folio/package.py" "$src" "$work/test.pem" "$work"
    cp "$work/banana-rgds-plus-$next.update.tar" "$1/"
)

# These commands run only in the isolated QEMU guest. virt has no battery.
test_power() {
    vm 'set -e
        test "$(cat /etc/banana/board)" = rgds-plus
        test -e /run/banana/boot-ok
        mkdir -p /run/power/cell
        echo Battery >/run/power/cell/type
        echo 24 >/run/power/cell/capacity
        mount --bind /run/power /sys/class/power_supply
        if /usr/libexec/banana/update switch; then exit 1; fi
        grep -F "charge to at least 40%" /run/banana/update-status
        echo 85 >/run/power/cell/capacity'
}
restart_from_ui() {
    wait_for "banana-ui: restarting" 40 "$1: restart requested"
    wait_for "reboot: Restarting system" 60 "$1: guest reboot"
    wait "$QEMU"
    QEMU=
    cp "$OUT/serial.log" "$OUT/$1-serial.log"
}
check_slot() {
    wait_ssh "$1"
    wait_for "rcS: slot $2 booted" 10 "$1: correct system partition"
    wait_for "slot $2 started: kept" 130 "$1: trial confirmed"
    vm "set -e
        test ! -e /boot/trial
        grep -x '$2' /run/banana/slot
        grep '^DEFAULT $2$' /boot/extlinux/extlinux.conf
        sha256sum -c /data/banana/test-resume.sha256"
}
open_updates() {
    # Start > Folio > Device > Updates. Classic tiles use spatial navigation.
    key s pgdn right right right ret left left ret
    sleep 2
}

echo "1. the first boot: the data partition made, the menu, a shutdown"
boot first
grep -q "rcS: data partition ready" "$OUT/serial.log" && ok "the data partition was made and mounted" || bad "no data partition"
grep -q "panels 640x480" "$OUT/serial.log" && ok "both panels opened at 640x480" || bad "the panels didn't open"
grep -q "banana-ui: first-time setup" "$OUT/serial.log" && ok "the first-time setup opened" || bad "no first-time setup on the first boot"
# Finish goes directly Home. Explicit shutdown below still checks persistence on the next boot.
wait_for "Folio: session ready" 30 "Folio session ready"
shot first-language
key ret right ret                         # English, Yes
sleep 2; key ret                          # Welcome
sleep 2; shot first-keyboard
key ret s                                 # enter a character, Start to confirm
sleep 3; key right right ret               # favorite color
for page in date time birthday; do
    sleep 3; shot "first-$page"; key ret
done
sleep 3; shot first-network
key s s s                                 # skip Wi-Fi, time zone and achievements
sleep 2; shot first-finish
key ret
wait_for "banana-ui: setup finished: home" 30 "setup returned to Home"
sleep 2; shot first-home
shutdown_folio first
add_game() {
    enable_ssh
    mkdir -p "$DATA/roms/nds"
    head -c 65536 /dev/zero > "$DATA/roms/nds/Boot Test.nds"
    [ -f "$DATA/banana/README.txt" ] && ok "the card has its folders and README" || bad "no README on the card"
    [ -s "$DATA/banana/setup-done" ] && ok "setup persisted" || bad "no setup marker"
    grep -qx 'folio_color = 2' "$DATA/banana/settings.conf" && ok "saved color" || bad "wrong setup color"
}
with_data add_game

# Opt in to real SDL joystick quit paths. Never substitute them for the
# existing abnormal termination, BananaDS and rollback checks below.
if [ -n "${FOLIO_PAD_TESTS:-}" ]; then
    . "$HERE/tools/folio/superdrastic-pad.sh"
    aarch64-linux-gnu-gcc -O2 -Wall -Wextra -Werror "$HERE/tools/folio/test-ds-pad.c" -o "$OUT/test-ds-pad"
    case "$FOLIO_PAD_TESTS" in
        all) pad_exit select; pad_exit resume; pad_exit menu ;;
        select|resume|menu) pad_exit "$FOLIO_PAD_TESTS" ;;
        *) echo 'Use all, select, resume or menu for FOLIO_PAD_TESTS' >&2; exit 2 ;;
    esac
fi

echo "2. SuperDrastic from Game Library"
boot second
wait_for "Folio: session ready" 30 "second: Folio ready"
grep -q "rcS: data partition ready" "$OUT/serial.log" && ok "the data partition mounted again" || bad "no data partition the second time"
grep -q "banana-ui: first-time setup" "$OUT/serial.log" && bad "the first-time setup opened again" || ok "no setup the second time"
measure second-menu
vm 'test -x /usr/bin/bananads'
launch_ds second 'Boot Test'
sleep 10; shot second-game
# The virtual keyboard cannot send SuperDrastic’s gamepad-only exit chord.
vm 'read -r G _ < /run/banana/game.pid; test "$G" -gt 1 && kill -TERM "$G"'
wait_for "game ended" 60 "a TERM ended the DS game"
wait_for "run-drastic:" 10 "SuperDrastic runner used"
wait_for "game end: the menu back" 30 "panels returned to the menu"
sleep 2; shot second-after-game
key backspace; sleep 2
shutdown_folio second

ROM=$HERE/tools/test-roms/ds2dtest.nds
prep_bananads() {
    rm -f "$DATA/roms/nds/Boot Test.nds"
    cp "$ROM" "$DATA/roms/nds/BananaDS Test.nds"
    sed -i '/^nds_emulator/d; /^quick_resume/d' "$DATA/banana/settings.conf"
    printf 'nds_emulator = bananads\nquick_resume = on\n' >> "$DATA/banana/settings.conf"
    echo "BANANADS_KMS_STATS=30" > "$DATA/banana/bananads.env"
}
with_data prep_bananads
echo "2b. BananaDS on both panels, F + Start and resume"
boot bananads
wait_for "Folio: session ready" 30 "BananaDS test: Folio ready"
wait_ssh bananads
sleep 3; launch_ds bananads 'BananaDS Test'
sleep 20; shot bananads-game
measure bananads-game
vm 'pidof bananads' && ok "BananaDS is running" || bad "no BananaDS process during the game"
key f1-s
wait_for 'game ended .*status 0)' 60 "F + Start quit BananaDS normally"
wait_for "game end: the menu back" 30 "BananaDS returned the panels"
sleep 2; shot bananads-after
key backspace; sleep 2
shutdown_folio bananads

check_bananads() {
    L=$DATA/banana/logs/bananads/bananads.log
    grep -q "\[kms\] .* top, .* bottom" "$L" && ok "BananaDS opened both panels" || bad "BananaDS didn't open the panels"
    grep -q "\[kms\] .* frames shown in" "$L" && ok "BananaDS displayed frames" || bad "no frames shown by BananaDS"
    test -s "$DATA/states/nds/BananaDS Test.resume.mst"
    ok "BananaDS wrote its resume state"
}
with_data check_bananads

echo "3. Signed self-update from Settings, trial boot and Previous version"
next=$(cat "$HERE/VERSION")
add_update() { mkdir -p "$DATA/banana/updates"; make_update "$DATA/banana/updates"; }
with_data add_update
boot third
wait_ssh third
vm 'set -e; grep -x a /run/banana/slot; test -s "/data/states/nds/BananaDS Test.resume.mst"
    sha256sum "/data/states/nds/BananaDS Test.resume.mst" > /data/banana/test-resume.sha256
    if /usr/libexec/banana/update switch; then exit 1; fi
    grep -F "cannot check battery charge" /run/banana/update-status'
test_power
# The production verifier must reject the fixture before any test trust is installed.
vm 'cat > /run/qemu.pub' < "$OUT/test.pub"
vm 'set -e; set -- /data/banana/updates/*.update.tar; test "$#" = 1; test -s "$1"
    if /usr/libexec/banana/update apply "$1"; then exit 1; fi
    grep -F "invalid Folio signature" /run/banana/update-status
    test ! -e /boot/trial
    grep "^DEFAULT a" /boot/extlinux/extlinux.conf
    rm -f /run/banana/update-status
    mount --bind /run/qemu.pub /etc/banana/folio.pub
    # Simulate an earlier installed version in RAM for this boot only.
    echo 0.9.0-folio.0 >/run/qemu.version
    mount --bind /run/qemu.version /etc/banana/version'
open_updates
key ret down down
shot third-updates
key ret ret
# The UI clears update-status before spawning the installer. Poll inside the
# guest so a slow SD write doesn't require a new SSH connection for every read.
vm 'set -e
    current=
    for i in $(seq 300); do
        status=$(cat /run/banana/update-status 2>/dev/null || true)
        if [ "$status" != "$current" ]; then echo "$status"; current=$status; fi
        case "$status" in
            done*) exit 0 ;;
            failed*) exit 1 ;;
        esac
        sleep 2
    done
    echo "update timed out"; exit 1'
vm "grep -Fx 'done $next' /run/banana/update-status"
vm 'grep "^b a " /boot/trial && grep "^DEFAULT b" /boot/extlinux/extlinux.conf'
ok "UI wrote and verified slot B"
sleep 2; shot third-updated
key ret
restart_from_ui third

boot fourth
check_slot fourth b
shot fourth-menu
test_power
open_updates
key down right
shot fourth-previous
key ret ret
restart_from_ui fourth
boot fifth
check_slot fifth a
shutdown_folio fifth

show_logs() {
    echo "--- the card's logs/boot.txt"; cat "$DATA/banana/logs/boot.txt" 2>/dev/null || true
    [ -f "$DATA/banana/logs/boot.txt" ] && ok "logs/boot.txt written" || bad "no logs/boot.txt"
    for f in boot-progress.txt boot-progress.1.txt; do
        [ -s "$DATA/banana/logs/$f" ] && ok "logs/$f written" || bad "no logs/$f"
    done
    grep -q "boot complete: the menu is up" "$DATA/banana/logs/boot-progress.txt" 2>/dev/null &&
        ok "logs/boot-progress.txt says the menu came up" || bad "logs/boot-progress.txt doesn't say the menu came up"
    ls "$DATA/banana/logs/" | tr '\n' ' '; echo
    echo "--- logs/updates.log"; cat "$DATA/banana/logs/updates.log" 2>/dev/null || echo "(none)"
}
with_data show_logs
echo "qemu boot test: $pass passed, $fail failed ($OUT)"
[ $fail = 0 ]
