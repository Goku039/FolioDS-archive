#!/bin/bash
# Fast feedback only. The cold, sequential update and rollback gate remains mandatory.
set -euo pipefail
umask 077
vm=$(realpath "$(dirname "$0")/../qemu-snapshot.sh")
img=$(realpath "${1:?image}")
out=$(realpath -m "${2:?new evidence directory}")
mkdir "$out"
work=$(mktemp -d)
pids=()
cleanup() {
    for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
    wait || true
    for mode in create drastic bananads; do
        if [[ -d "$work/$mode" ]]; then
            mkdir -p "$out/$mode"
            cp "$work/$mode/"*.log "$work/$mode/"*.png "$out/$mode/" 2>/dev/null || true
        fi
    done
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 1' TERM INT
sha256sum "$img" > "$out/image.sha256"
snapshot=${3:-"$work/setup"}
if [[ ! -e "$snapshot" ]]; then
    echo "Cold setup"
    timeout 600 "$vm" create "$img" "$work/seed" "$work/create" >"$out/create.log" 2>&1
    mv -T "$work/seed" "$snapshot"
fi
echo "Testing emulators in separate children at ${SECONDS}s"
for mode in drastic bananads; do
    timeout 600 "$vm" "$mode" "$img" "$snapshot" "$work/$mode" >"$out/$mode.log" 2>&1 &
    pids+=("$!")
done
failed=0
for pid in "${pids[@]}"; do wait "$pid" || failed=1; done
pids=()
(( failed == 0 )) || { echo 'Emulator check failed, inspect both logs' >&2; exit 1; }
sha256sum -c "$out/image.sha256"
echo "PASS development emulators in ${SECONDS}s. Release checks still required."
