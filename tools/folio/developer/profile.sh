#!/bin/sh
# Benchmark the same native scrolling and animation workload in each mode.
set -eu
cd "$(dirname "$0")/../../.."
export PYTHONOPTIMIZE=0 PYTHONDONTWRITEBYTECODE=1
case "${1:-}" in
    bench) exec python3 tools/folio/test-stress.py "${2:?host binary}" normal ;;
    perf) exec perf stat -e task-clock,context-switches,page-faults -- python3 tools/folio/test-stress.py "${2:?host binary}" normal ;;
    tracy)
        # A local, trusted checkout of the profiler. Separate cache from normal builds.
        sdk=$(realpath "${2:?Tracy checkout}")/public
        case "$sdk" in *[!a-zA-Z0-9_./-]*) exit 2;; esac
        test -r "$sdk/TracyClient.cpp"
        work=$(mktemp -d)
        trap 'rm -rf -- "$work"' EXIT
        export FOLIO_DEV_CACHE="$work"
        export CXXFLAGS="-O2 -g1 -DFOLIO_TRACY -DTRACY_ENABLE -DTRACY_ON_DEMAND -DTRACY_ONLY_LOCALHOST -I$sdk"
        ${CXX:-c++} -std=c++17 $CXXFLAGS -c "$sdk/TracyClient.cpp" -o "$work/tracy.o"
        export LDFLAGS="$work/tracy.o -ldl -pthread"
        python3 tools/folio/dev-build.py host
        python3 tools/folio/test-stress.py "$work/host/ui/banana-ui" smoke ;;
    *) echo "Usage: $0 bench|perf HOST_LAUNCHER or tracy TRACY_CHECKOUT" >&2; exit 2 ;;
esac
