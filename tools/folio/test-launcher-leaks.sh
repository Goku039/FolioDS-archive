#!/bin/bash
# Use a clean, instrumented host build. Never reuse objects from a shipping build.
set -euo pipefail
cd "$(dirname "$0")/../.."
scratch=$(mktemp -d)
trap 'rm -rf -- "$scratch"' EXIT
flags=(-O0 -g1 -fno-omit-frame-pointer -fsanitize=address,undefined -fno-sanitize-recover=all)
export ASAN_OPTIONS=detect_leaks=1:halt_on_error=1
export LSAN_OPTIONS=exitcode=23
export UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1

# Fail closed if the host cannot detect an actual leak at process exit.
g++ "${flags[@]}" -x c++ -o "$scratch/probe" - <<'CPP'
#include <cstdlib>
__attribute__((noinline)) void leak() {
    void *volatile lost = std::malloc(123);
    (void)lost;
}
int main() { leak(); }
CPP
status=0
"$scratch/probe" >"$scratch/probe.log" 2>&1 || status=$?
if [[ "$status" != 23 ]] || ! grep -q 'Direct leak of 123 byte' "$scratch/probe.log"; then
    cat "$scratch/probe.log" >&2
    echo 'LeakSanitizer failed its positive control' >&2
    exit 1
fi
echo 'PASS LeakSanitizer rejected the intentional 123-byte leak'

cp -R ui/{Makefile,third_party,src,rnds} "$scratch/"
make -s -C "$scratch" -j4 ALSA=0 CC=gcc CXX=g++ CXXFLAGS="${flags[*]}" CFLAGS="${flags[*]}" banana-ui
/usr/bin/python3 -u tools/folio/test-stress.py "$scratch/banana-ui" lifecycle
