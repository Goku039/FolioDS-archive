#!/usr/bin/env bash
# Workstation only, no changes to user data or the firmware tree.
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
if (( $# != 6 && $# != 7 )) || [[ $# == 7 && $7 != --fetch ]]; then
  echo 'usage: audit-companion.sh DAT DS_METADATA BASELINE_CSV SESSIONS CACHE NEW_OUTPUT [--fetch]' >&2
  exit 2
fi
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
temp=$(mktemp -d)
trap 'rm -rf -- "$temp"' EXIT
python3 "$here/walks.py" --database "$2" --batches "$1" "$6"
python3 "$here/source_references.py" "$3" "$6/english.csv" "$5" "$6/references.csv" "${@:7}"
c++ -std=c++17 -O2 -I"$root/ui/src" "$here/test-source-matrix.cpp" -o "$temp/matrix"
python3 "$here/test-source-matrix.py" "$temp/matrix"
c++ -std=c++17 -O2 -I"$root/ui/src" "$here/test-route-reader.cpp" -o "$temp/reader"
python3 "$here/verify_releases.py" "$6/english.csv" "$4" "$temp/reader" "$6/replays.csv"
