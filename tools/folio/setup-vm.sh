# Shared by the cold boot suite and the disposable snapshot creator.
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

setup_folio() {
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
}
