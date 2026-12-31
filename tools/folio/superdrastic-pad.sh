# Sourced by tools/qemu-boot.sh after first setup, before the forced-stop test.
# Each positive check starts from the same powered-off card and only writes a copy.
pad_fixture() {
    cp "$HERE/tools/test-roms/ds2dtest.nds" "$DATA/roms/nds/Boot Test.nds"
    cp "$OUT/test-ds-pad" "$DATA/banana/pad"
    sed -i '/^quick_resume/d; /^nds_emulator/d' "$DATA/banana/settings.conf"
    printf 'quick_resume = %s\nnds_emulator = superdrastic\n' "$resume" >> "$DATA/banana/settings.conf"
}

pad_press() {
    vm "timeout 5 sh -c 'echo $1 1 -1 ${2:-125} $1 0 >/tmp/keys'"
    sleep 1
}

pad_exit() (
    set -e
    name=pad-$1
    resume=off
    [ "$1" != resume ] || resume=on
    saved_card=$CARD
    CARD=$(mktemp "${FOLIO_MEDIA:-$OUT}/pad-card.XXXXXX")
    trap 'cleanup; rm -f "$CARD"' EXIT
    cp --reflink=auto --sparse=always "$saved_card" "$CARD"
    with_data pad_fixture
    boot "$name"
    wait_for "Folio: session ready" 60 "$name: Folio ready"
    wait_ssh "$name"
    vm 'set -e
        cp /data/banana/pad /tmp/pad
        chmod +x /tmp/pad
        mkfifo /tmp/keys
        (exec 3<>/tmp/keys; exec /tmp/pad <&3) >/tmp/pad.log 2>&1 </dev/null &
        for i in $(seq 1 15); do
            if grep -q "pad ready" /tmp/pad.log && grep -q "Folio QA pad" /proc/bus/input/devices; then break; fi
            sleep 1
        done
        grep -q "pad ready" /tmp/pad.log
        grep -q "Folio QA pad" /proc/bus/input/devices'
    launch_ds "$name" 'Boot Test'
    vm 'for i in $(seq 1 90); do
        if grep -q "run-drastic: virtual panels" /data/banana/logs/game.log &&
           pidof drastic >/dev/null; then exit 0; fi
        sleep 1
    done
    exit 1'
    sleep 10
    vm 'pidof drastic >/dev/null'
    shot "$name-game"
    case "$1" in
        select) vm 'timeout 5 sh -c "echo 9 1 8 1 -1 1500 8 0 9 0 >/tmp/keys"' ;;
        resume) vm 'timeout 5 sh -c "echo 10 1 9 1 -1 1700 9 0 10 0 >/tmp/keys"' ;;
        menu)
            # A tap saves a switch state. Hold F past the 500 ms menu threshold.
            pad_press 10 900
            sleep 2; shot "$name-open"
            vm 'pidof drastic >/dev/null && grep -F "[menu] open" /data/banana/logs/superdrastic/superdrastic.log'
            pad_press 16; pad_press 16; pad_press 14
            shot "$name-selected"
            pad_press 1; sleep 1; shot "$name-confirm"
            pad_press 1 ;;
        *) exit 2 ;;
    esac
    wait_for 'game ended .*status 0)' 60 "$name: successful SuperDrastic quit"
    wait_for 'game end: the menu back' 30 "$name: returned to library"
    if [ "$1" != menu ]; then
        vm 'grep -F "[resume] exit combo held" /data/banana/logs/superdrastic/superdrastic.log'
    fi
    if [ "$resume" = on ]; then
        vm 'set -e
            grep -E "\[resume\] saved in [0-9]+ ms" /data/banana/logs/superdrastic/superdrastic.log
            test -s "/data/drastic/savestates/Boot Test.resume.dss"'
    else
        vm 'test ! -e "/data/drastic/savestates/Boot Test.resume.dss"'
    fi
    sleep 2; shot "$name-after"
    key backspace; sleep 2
    shutdown_folio "$name"
    # shellcheck disable=SC2154  # qemu-lib.sh owns the failure count
    [ "$fail" = 0 ]
)
