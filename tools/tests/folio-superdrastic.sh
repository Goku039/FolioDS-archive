#!/bin/sh
# Usage: sh tools/tests/folio-superdrastic.sh /path/to/SuperDrastic
# Reads the pinned commit, without touching the caller's checkout.
set -eu
cd "$(dirname "$0")/../.."
pkg=buildroot/package/superdrastic
rev=$(sed -n 's/^SUPERDRASTIC_VERSION = //p' "$pkg/superdrastic.mk")
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git -C "${1:?supply a SuperDrastic clone}" archive "$rev" src/lid.c src/resume.c src/menu.c > "$tmp/src.tar"
tar -C "$tmp" -xf "$tmp/src.tar"
patch -d "$tmp" -p1 --fuzz=0 < "$pkg/0001-guard-lid-and-state-loads.patch"
patch -d "$tmp" -p1 --fuzz=0 < "$pkg/0002-folio-menu.patch"
patch -d "$tmp" -p1 --fuzz=0 < "$pkg/0005-validate-state-before-replace.patch"
for test in lid resume; do
    "${HOSTCC:-cc}" -I"$tmp/src" "tools/tests/folio-$test.c" -o "$tmp/$test" -ldl -lz -pthread
    (cd "$tmp" && "./$test")
done
