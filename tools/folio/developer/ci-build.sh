#!/bin/bash
# Run only in disposable GitHub-hosted workspaces. No release keys or private overlays.
set -euo pipefail
here=tools/folio/developer
: "${RUNNER_TEMP:?}" "${GITHUB_OUTPUT:?}"
[[ "${GITHUB_ACTIONS:-}" == true && "${GITHUB_WORKSPACE:-}" == "$PWD" ]] || exit 2
bundle=$RUNNER_TEMP/folio-tools
tag=folio-plus:build
out=output/rgds-plus

report_cache() {
    if [[ -n ${GITHUB_STEP_SUMMARY:-} ]]; then
        printf 'RG DS Plus dependencies — **%s** (%ds)\n' "$1" "$SECONDS" >> "$GITHUB_STEP_SUMMARY"
    fi
}

container() {
    mkdir -p "$HOME/.buildroot-ccache" "$RUNNER_TEMP/folio-home/.buildroot-ccache" dl
    docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/work" -w /work \
        -v "$RUNNER_TEMP/folio-home:/home/folio" \
        -v "$HOME/.buildroot-ccache:/home/folio/.buildroot-ccache" \
        -e HOME=/home/folio -e USER=folio -e BR2_DL_DIR=/work/dl "$tag" "$@"
}

run() {
    if [[ ${FOLIO_CONTAINER:-} == yes ]]; then container "$@"; else "$@"; fi
}

restore_tools() {
    [[ -f "$bundle/id" && -f "$bundle/image.tar" ]] &&
    docker load -i "$bundle/image.tar" &&
    [[ $(docker image inspect --format '{{.Id}}' "$tag") == "$(cat "$bundle/id")" ]]
}

build_tools() {
    docker build -t "$tag" - < "$here/ci.Dockerfile" || return 1
    mkdir -p "$bundle"
    docker image inspect --format '{{.Id}}' "$tag" > "$bundle/id" &&
    docker save -o "$bundle/image.tar" "$tag"
}

case "$1" in
tools)
    if { restore_tools || build_tools; } && container sh -ec \
        'make --version; aarch64-linux-gnu-gcc --version; qemu-aarch64 --version; test -w /work; test -w "$HOME"'; then
        echo 'container=yes' >> "$GITHUB_OUTPUT"
        key=$(python3 "$here/ci-cache.py" key "$(cat "$bundle/id")")
        echo "key=$key" >> "$GITHUB_OUTPUT"
    else
        echo "::warning::Prebuilt environment unavailable. Building from scratch on this runner."
        report_cache 'Cache disabled because the build environment was unavailable'
        sudo apt-get -o Acquire::Retries=3 update
        sudo apt-get -o Acquire::Retries=3 install -y build-essential bc bison flex libssl-dev libelf-dev unzip \
            rsync cpio file wget python3-dev swig libgnutls28-dev qemu-user gcc-aarch64-linux-gnu libc6-dev-arm64-cross
        echo 'container=no' >> "$GITHUB_OUTPUT"
    fi
    ;;
deps)
    : "${FOLIO_DEPS_KEY:?}"
    if python3 "$here/ci-cache.py" verify "$FOLIO_DEPS_KEY"; then
        echo 'Verified complete pre-launcher dependency tree'
        report_cache 'Cache hit verified'
        echo 'warm=yes' >> "$GITHUB_OUTPUT"
    else
        # Never merge an interrupted restore with fresh build files.
        reason='Cache miss'
        if [[ -e "$out" || -L "$out" ]]; then
            reason='Restored files failed verification'
            echo "::warning::Invalid dependency cache. Starting clean."
            mv -T "$out" "$(mktemp -d "$RUNNER_TEMP/rejected.XXXXXXXX")/tree"
        fi
        run make folio-ci-deps-rgds-plus
        python3 "$here/ci-cache.py" seal "$FOLIO_DEPS_KEY"
        report_cache "$reason. Built clean dependencies"
        echo 'warm=no' >> "$GITHUB_OUTPUT"
    fi
    ;;
image)
    # The image and the target overlay are always assembled for this checkout.
    if ! run make rgds-plus; then
        [[ ${FOLIO_WARM:-} == yes ]] || exit 1
        echo "::warning::Incremental build failed. Rebuild the entire target once."
        report_cache 'Incremental build failed. Retrying from scratch'
        mv -T "$out" "$(mktemp -d "$RUNNER_TEMP/rejected.XXXXXXXX")/tree"
        run make rgds-plus
    fi
    ;;
slots) run bash tools/folio/test-superdrastic-hotkeys.sh "$out/target" ;;
*) exit 2 ;;
esac
