#!/usr/bin/env bash
# Disposable Linux host tests. No partition or production keys are used.
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONOPTIMIZE=0 PYTHONDONTWRITEBYTECODE=1
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
fail=0
run() {
    printf '\n== %s ==\n' "$*"
    if timeout 600 "$@" >"$work/log" 2>&1; then
        tail -n 6 "$work/log"
        printf 'PASS %s\n' "$*"
    else
        printf 'FAIL %s (exit %s)\n' "$*" "$?"
        tail -n 100 "$work/log"
        fail=1
    fi
}
run c++ -std=c++17 -O2 -Wall -Wextra tools/folio/test-home.cpp -o "$work/home"
run "$work/home"
run bash tools/folio/test-media.sh
run c++ -std=c++17 -Wall -Wextra -Iui/src tools/folio/test-shelf.cpp -o "$work/shelf"
run "$work/shelf" "$work"
run c++ -std=c++17 -Wall -Wextra -Iui/src -Ibuildroot/package tools/folio/test-switch.cpp -o "$work/switch"
run "$work/switch" "$work"
run c++ -std=c++17 -Wall -Wextra -Iui/src tools/folio/test-letters.cpp -o "$work/letters"
run "$work/letters"
run c++ -std=c++17 -Wall -Wextra -Iui/src tools/folio/test-battery.cpp -o "$work/battery"
run "$work/battery"
run c++ -std=c++17 -Wall -Wextra -pthread -Iui/src tools/folio/test-diagnostics.cpp -o "$work/diagnostics"
run "$work/diagnostics" "$work"
run c++ -std=c++17 -O2 -Iui/src ui/tests/folio-alarm.cpp -o "$work/alarm"
run "$work/alarm"
run c++ -std=c++17 -Wall -Wextra -Iui/src tools/folio/test-guide-catalog.cpp -o "$work/guide-catalog"
run "$work/guide-catalog"
run python3 tools/folio/walks.py
run cc -O2 -Wall -Wextra -Iui/src tools/folio/progress-capture.c ui/src/bcomp.c ui/src/bovl.c -o "$work/capture"
run cc -O2 -Wall -Wextra -Iui/src tools/folio/test-progress-producer.c ui/src/bcomp.c -o "$work/producer"
run c++ -std=c++17 -Wall -Wextra -Iui/src tools/folio/test-route-reader.cpp -o "$work/replay"
run python3 tools/folio/test-progress.py "$work/capture" "$work/producer" "$work/guide-catalog" "$work/replay"
run python3 tools/folio/test-replays.py
run /usr/bin/python3 tools/folio/test-catalog.py
run python3 tools/folio/test-route-compiler.py
run python3 tools/folio/test-source-tables.py
run c++ -std=c++17 -O2 -Wall -Wextra -Iui/src tools/folio/test-source-matrix.cpp -o "$work/matrix"
run python3 tools/folio/test-source-matrix.py "$work/matrix"
run python3 tools/folio/test-verify-releases.py "$work/replay"
run node tools/folio/test-coverage.mjs
adapter=buildroot/package/superdrastic
run cc -Iui/src -I"$adapter" -pthread tools/folio/test-superdrastic-companion.c \
    "$adapter/folio_companion.c" ui/src/bovl.c ui/src/bcomp.c -o "$work/presenter"
for width in 640 1024; do
    run "$work/presenter" "$width"
done
for test in boot saves save-transitions manager; do
    run python3 "tools/folio/test-${test}.py"
done
for test in settings input playtime away wav sd2-race gamesync sound-reload kms-retry nds-rom nds-logic; do
    run make -s -C ui "tests/$test-test"
    case "$test" in
        gamesync) run "ui/tests/$test-test" "$work/gamesync" ;;
        sd2-race|wav) run "ui/tests/$test-test" "$work" ;;
        *) run "ui/tests/$test-test" ;;
    esac
done
run make -s -C ui -j4 CXXFLAGS=-O1 host
run make -s -C ui -j4 CXXFLAGS=-O1 banana-scrape
run python3 tools/folio/test-card-scans.py ui/banana-scrape
run python3 tools/folio/test-card-picker.py ui/banana-ui
run python3 tools/folio/test-home-return.py ui/banana-ui
run python3 tools/folio/test-stress.py ui/banana-ui
run python3 tools/folio/test-visual-path.py
run python3 tools/folio/test-library-tabs.py ui/banana-ui
run python3 tools/folio/test-indicators.py ui/banana-ui
run make -s -C ui -j4 CXXFLAGS=-O1 tests/folio-companion
run bash -c 'cd ui && tests/folio-companion "$1"' _ "$work/companion"
run python3 ui/tests/folio.py
run python3 tools/folio/test-game-options.py ui/banana-ui
if [[ $# == 2 ]]; then
    run python3 tools/folio/test-launcher.py ui/banana-ui "$1" "$2"
    run python3 tools/folio/test-alignment.py ui/banana-ui "$2"
elif [[ $# != 0 ]]; then
    echo 'Expected both an extracted root and generated theme.' >&2
    exit 2
else
    echo 'SKIP private theme verification (needs staged root and generated Classic theme)'
fi
echo 'Separate checks required for ARM image, virtual games, updates and physical device.'
exit "$fail"
