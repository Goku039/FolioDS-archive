#!/bin/sh
# A powered-off setup snapshot with no host mounts and no persistent SSH credentials.
# create|test|drastic|bananads <Plus image.gz> <snapshot dir> <new scratch dir>
set -e
umask 077
[ "$#" = 4 ] || { echo "Usage: $0 create|test|drastic|bananads IMAGE SNAPSHOT NEW_WORKDIR" >&2; exit 2; }
mode=$1
IMG=$(realpath "$2")
case "$mode" in
    create) mkdir "$3" ;;
    test|drastic|bananads) test -d "$3" ;;
    *) exit 2 ;;
esac
snapshot=$(realpath "$3")
mkdir "$4"
OUT=$(realpath "$4")
case "$OUT" in *[!a-zA-Z0-9_./-]*) echo "Use a simple scratch path" >&2; exit 2;; esac
HERE=$(cd "$(dirname "$0")/../.." && pwd)
digest=$(sha256sum "$IMG" | cut -d' ' -f1)
[ "${#digest}" = 64 ]
if [ "$mode" != create ]; then
    [ "$digest" = "$(cat "$snapshot/image.sha256")" ] || { echo 'Different source image' >&2; exit 1; }
    (cd "$snapshot" && sha256sum -c setup.sha256)
fi
. "$HERE/tools/qemu-lib.sh"
. "$HERE/tools/folio/setup-vm.sh"
# Read the kernel from the immutable raw image. Only the qcow2 child is writable.
case "$ROOT" in
    root=PARTLABEL=banana-root-a) part=2 ;;
    root=PARTLABEL=banana-root-b) part=3 ;;
    *) echo 'Unknown boot partition' >&2; exit 1 ;;
esac
unsquashfs -o "$(part_offset "$part")" -cat "$CARD" etc/banana/board | grep -qx rgds-plus
chmod 400 "$CARD"
cd "$OUT"
raw=$(sha256sum card.img | cut -d' ' -f1)
[ "${#raw}" = 64 ]
run_qemu() { run_qemu_drive "$OUT/$child" qcow2 "$@"; }
if [ "$mode" = create ]; then
    qemu-img create -q -f qcow2 -F raw -b card.img setup.qcow2
    child=setup.qcow2
    setup_folio
    [ "$fail" = 0 ]
    qemu-img check setup.qcow2
    cp setup.qcow2 "$snapshot/"
    printf '%s\n' "$raw" > "$snapshot/raw.sha256"
    printf '%s\n' "$digest" > "$snapshot/image.sha256"
    (cd "$snapshot" && sha256sum setup.qcow2 > setup.sha256)
else
    [ "$raw" = "$(cat "$snapshot/raw.sha256")" ] || { echo 'Base bytes changed' >&2; exit 1; }
    cp "$snapshot/setup.qcow2" .
    chmod 400 setup.qcow2
    qemu-img create -q -f qcow2 -F qcow2 -b setup.qcow2 session.qcow2
    child=session.qcow2
    if [ "$mode" = test ]; then
        boot restored
        wait_for "Folio: session ready" 60 "restored menu"
        grep -q "rcS: data partition ready" serial.log
        ! grep -q 'banana-ui: first-time setup' serial.log || { echo 'Unexpected first run' >&2; exit 1; }
        shot restored
        shutdown_folio restored
    else
        . "$HERE/tools/folio/emulator-vm.sh"
        ssh-keygen -q -t ed25519 -N '' -f ssh-key
        truncate -s 64M fixtures
        mformat -i fixtures -F ::
        mcopy -i fixtures ssh-key.pub ::key.pub
        mcopy -i fixtures "$HERE/tools/test-roms/ds2dtest.nds" ::test.nds
        python3 "$HERE/tools/folio/developer/guest.py" "$mode" "$ROOT"
        if [ "$mode" = drastic ]; then
            superdrastic_vm
        else
            bananads_vm
            python3 "$HERE/tools/folio/developer/guest.py" check "$ROOT"
        fi
        ! grep -q 'banana-ui: first-time setup' serial.log || exit 1
        grep -q 'rcS: data partition ready' serial.log
    fi
    [ "$fail" = 0 ]
    qemu-img check session.qcow2
    sha256sum -c "$snapshot/setup.sha256"
fi
[ "$raw" = "$(sha256sum card.img | cut -d' ' -f1)" ]
echo "PASS $mode: unchanged RG DS Plus base"
