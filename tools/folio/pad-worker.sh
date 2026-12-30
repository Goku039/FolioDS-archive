#!/bin/sh
# Isolated copy of the powered-off setup card. Run the three real exit paths
# while the primary card goes through forced exit, resume, update and rollback.
set -eu
HERE=$(cd "$(dirname "$0")/../.." && pwd)
OUT=$(realpath "$1")
IMG=$OUT/banana-rgds-plus.setup
test -s "$IMG"
test -s "$OUT/ssh-key"
test -x "$OUT/test-ds-pad"
set +u  # qemu-lib uses unset variables for devices that have not been attached
. "$HERE/tools/qemu-lib.sh"
. "$HERE/tools/folio/setup-vm.sh"
. "$HERE/tools/folio/emulator-vm.sh"
. "$HERE/tools/folio/superdrastic-pad.sh"
for action in select resume menu; do
    pad_exit "$action"
done
cmp "$IMG" "$CARD"
echo "PASS all three SuperDrastic controller exits, setup copy unchanged"
