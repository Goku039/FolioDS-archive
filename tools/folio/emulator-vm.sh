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

launch_ds() {
    # The empty slot is disabled. Move from PictoChat to Game Library.
    shot "$1-home"
    key down ret; sleep 2; shot "$1-library"
    key ret
    wait_for "starting nds: .*run-nds .*/$2[.]nds" 30 "$1: launched the selected DS fixture"
}

superdrastic_vm() {
    echo "2. SuperDrastic from Game Library"
    boot second
    wait_for "Folio: session ready" 30 "second: Folio ready"
    grep -q "rcS: data partition ready" "$OUT/serial.log" && ok "the data partition mounted again" || bad "no data partition the second time"
    grep -q "banana-ui: first-time setup" "$OUT/serial.log" && bad "the first-time setup opened again" || ok "no setup the second time"
    measure second-menu
    vm 'test -x /usr/bin/bananads'
    launch_ds second 'Boot Test'
    # The launch log precedes first-use installation. Under CPU contention
    # the shell can still be copying files at ten seconds. Require the actual
    # emulator and VM adapter before sampling and terminating this fixture.
    vm 'for i in $(seq 1 90); do
        if grep -q "run-drastic: virtual panels" /data/banana/logs/game.log &&
           pidof drastic >/dev/null; then echo "SuperDrastic process ready"; exit 0; fi
        sleep 1
    done
    tail -20 /data/banana/logs/game.log >&2
    exit 1'
    sleep 10
    vm 'pidof drastic >/dev/null'
    shot second-game
    # The virtual keyboard cannot send SuperDrastic’s gamepad-only exit chord.
    vm 'read -r G _ < /run/banana/game.pid; test "$G" -gt 1 && kill -TERM "$G"'
    wait_for "game ended" 60 "a TERM ended the DS game"
    wait_for "run-drastic:" 10 "SuperDrastic runner used"
    wait_for "game end: the menu back" 30 "panels returned to the menu"
    sleep 2; shot second-after-game
    key backspace; sleep 2
    shutdown_folio second
}

bananads_vm() {
    echo "2b. BananaDS on both panels, F + Start and resume"
    boot bananads
    wait_for "Folio: session ready" 30 "BananaDS test: Folio ready"
    wait_ssh bananads
    if [ "${FOLIO_READY:-}" != events ]; then sleep 3; fi
    launch_ds bananads 'BananaDS Test'
    observation_end=$(( $(date +%s%N) + 20000000000 ))
    # Require real display output. Retain the play interval and CPU sample.
    if [ "${FOLIO_READY:-}" = events ]; then
        vm 'for i in $(seq 1 90); do
            if pidof bananads >/dev/null && grep -q "frames shown in" /data/banana/logs/bananads/bananads.log; then
                exit 0
            fi
            sleep 1
        done
        exit 1'
    fi
    remaining=$(( (observation_end - $(date +%s%N) + 999999999) / 1000000000 ))
    if [ "$remaining" -gt 0 ]; then sleep "$remaining"; fi
    shot bananads-game
    measure bananads-game
    vm 'pidof bananads' && ok "BananaDS is running" || bad "no BananaDS process during the game"
    key f1-s
    wait_for 'game ended .*status 0)' 60 "F + Start quit BananaDS normally"
    wait_for "game end: the menu back" 30 "BananaDS returned the panels"
    sleep 2; shot bananads-after
    key backspace; sleep 2
    shutdown_folio bananads
}
