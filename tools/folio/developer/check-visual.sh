#!/bin/sh
# Compare independently built themes and launchers, with the same route and clock.
set -eu
cd "$(dirname "$0")/../../.."
export PYTHONDONTWRITEBYTECODE=1 PYTHONOPTIMIZE=0 TZ=UTC
baseline=$(realpath "${1:?reference checkout}")
out=${2:?new report directory}
mkdir "$out"
out=$(realpath "$out")
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
for name in reference candidate; do
    if [ "$name" = reference ]; then
        src=$baseline
        make -s -C "$src/ui" -j4 ALSA=0 CXXFLAGS=-O1 banana-ui
    else
        src=$PWD
    fi
    python3 "$src/tools/folio/audit.py" "$tmp/$name" --export-theme
    FOLIO_SOURCE="$src" python3 tools/folio/developer/visual.py capture \
        "$src/ui/banana-ui" "$tmp/$name/themes/folio-blue.json" "$out/$name"
done
python3 tools/folio/developer/visual.py compare "$out/reference" "$out/candidate" "$out/diff"
