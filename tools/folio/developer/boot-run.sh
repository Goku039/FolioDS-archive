#!/bin/bash
# Only the disposable raw SD media may go in tmpfs. Keep QEMU's SDHCI device,
# default write barriers, guest fsync, readback and real cold boots.
set -euo pipefail
umask 077
unset FOLIO_MEDIA
case "${FOLIO_PAD_TESTS:?}" in
    system|controls) ;;
    *) echo "Unrecognised boot lane" >&2; exit 2 ;;
esac
if [[ ${FOLIO_RAM_CARD:-auto} == auto && -w /dev/shm ]] &&
    [[ $(stat -fc %T /dev/shm) == tmpfs ]] &&
    (( $(df -Pk /dev/shm | awk 'END{print $4}') >= 5*1024*1024 )) &&
    (( $(awk '/^MemAvailable:/ {print $2}' /proc/meminfo) >= 7*1024*1024 )); then
    FOLIO_MEDIA=$(mktemp -d /dev/shm/folio-card.XXXXXXXX)
    export FOLIO_MEDIA
    trap 'rm -f -- "$FOLIO_MEDIA/card.img"; rmdir "$FOLIO_MEDIA"' EXIT
    echo 'Disposable SD backing: tmpfs'
else
    echo 'Disposable SD backing: runner disk'
fi
mkdir qemu-out
export FOLIO_READY=events
"$@" qemu-out | tee qemu-out/checks.log
log=qemu-out/checks.log
if [[ $FOLIO_PAD_TESTS == controls ]]; then
    for action in select resume menu; do
        grep -Fx "PASS SuperDrastic controller $action" "$log"
    done
    grep -Fx 'PASS all three SuperDrastic controller exits, setup copy unchanged' "$log"
else
    count=$(awk '/^qemu boot test: [0-9]+ passed, 0 failed /{print $4}' "$log")
    [[ $count =~ ^[0-9]+$ && $count -ge 84 ]]
    grep -F 'UI wrote and verified slot B' "$log"
    grep -F 'fourth: trial confirmed' "$log"
    grep -F 'fifth: trial confirmed' "$log"
    [[ $(grep -Fc 'BananaDS Test.resume.mst: OK' "$log") -ge 2 ]]
fi
