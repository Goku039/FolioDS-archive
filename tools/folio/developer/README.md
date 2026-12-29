# RG DS Plus developer tools

Use a trusted Linux checkout. Run the commands from its root. Python 3.11+, Pillow, ImageMagick, a C++17 compiler, Make, pkg-config, libdrm, FreeType and zlib development headers cover the host checks. Keep card images, keys and private themes outside the checkout.

## Short development loop

```sh
export FOLIO_DEV_CACHE="$HOME/.cache/folio-local"
python3 tools/folio/dev-build.py host --smoke
bin="$FOLIO_DEV_CACHE/host/ui/banana-ui"
python3 tools/folio/developer/test-tools.py
tools/folio/developer/profile.sh bench "$bin"
```

Use a cache per checkout and SDK. The normal benchmark drives the native launcher, measures frame times and memory, and checks button sequences, animation cues and cartridge artwork on synthetic data. For CPU counters use `profile.sh perf "$bin"` where Linux perf is permitted. For interactive tracing, start a local Tracy collector and run `profile.sh tracy /absolute/path/to/tracy` with a trusted source checkout. This isolated host build enables on-demand localhost-only zones. Release builds have no Tracy client.

The source workflow also runs seven existing DS and launcher fixture targets under Clang, libFuzzer, ASan and UBSan. Reproduce with a fresh output directory to avoid stale object files.

```sh
OUT="$(mktemp -d)" FUZZ_SECONDS=4 sh ui/fuzz/run.sh json expr cardfiles romicon layout ndsrom gamecomp
```

## Visual gate

The source workflow renders the reference commit and the candidate with the same clock, browser and synthetic cartridges. It compares decoded pixels on 296 panels across 640×480 and 1024×768. It checks both Home pages, Play Time, Settings, opening the cart, switching chips, closing, scrolling and the first four frames back at Home. Motion is sampled in 17 ms steps on the simulated clock. A missing frame, wrong dimensions, unstable return or one changed pixel fails the gate. See the folio-visual-diff artifact for both sets, results.json and up to twelve highlighted changes. Review intentional changes before updating the pinned commit in folio-source-checks.yml.

To reproduce the public comparison install Playwright, Pillow and Chromium on PATH. Build the candidate first and use clean, disposable output paths.

```sh
make -C ui -j4 ALSA=0 CXXFLAGS=-O1 banana-ui
git worktree add --detach ../visual-reference 682297123e7264eaab9a46588e4e85a440ac909d
tools/folio/developer/check-visual.sh ../visual-reference ../visual-results
```

For a private local comparison run `visual.py capture BINARY THEME_JSON NEW_DIRECTORY` with Python for each build. Then run `visual.py compare REFERENCE CANDIDATE NEW_REPORT`. Keep these captures private. The public job uses exported panels and a substitute font. Pixel equality measures regression against the selected reference. It cannot prove fidelity to another console or physical frame timing.

## Reusable QEMU setup

Use a trusted, fresh Plus image with the current first-run flow. Install qemu-system-aarch64, qemu-img, mtools, sfdisk, lz4, squashfs-tools, gzip and Python 3. Keep roughly 3 GiB free per concurrent run. Use fresh paths without spaces.

```sh
vm=tools/folio/qemu-snapshot.sh
"$vm" create "$image" snapshot cold
"$vm" test "$image" snapshot attempt-1
"$vm" test "$image" snapshot attempt-2
```

Create exercises first boot, setup, both displays and graceful shutdown. It saves a powered-off qcow2 layer and checksums. Each test recreates a read-only base, verifies the image and layer, boots a separate writable child, checks that setup stayed complete, captures Home, enters Settings, shuts down and checks disk consistency. Only the snapshot directory and original image are needed between runs. Use a fresh snapshot for each new image. Keep all layers local. The cold release suite in tools/qemu-boot.sh remains required for boot, launchers and update testing.

## Temporary launcher over SSH

Use only your own reviewed binaries. The launcher runs as root and can access card data. RAM staging does not sandbox its actions. Use a spare development card with backups or a disposable VM. A standard release has no receiver.

1. Configure the target SDK as for dev-build.py. Build with `FOLIO_DEVELOPER=1 python3 tools/folio/dev-build.py arm64`. Stage the resulting launcher and normal dependencies in a fresh private staging tree. Pass `--developer` as the fourth argument to classic-image.py. This creates a separate development image without a signed update. The ordinary `--development` option leaves the receiver out.
2. On that image only, configure the built-in SSH service with your public key and verify the host fingerprint independently. Use a trusted network and a known SSH alias. The tools never enable SSH or install a key. Return to idle Home.
3. Run the following from a matching version checkout. Set the host alias and launcher path first.

```sh
dev=tools/folio/developer/deploy.py
python3 "$dev" "$host" status
python3 "$dev" "$host" enable
python3 "$dev" "$host" push "$FOLIO_DEV_CACHE/arm64/ui/banana-ui"
python3 "$dev" "$host" off
```

Plain SSH works with the built-in server. Add --rsync to push only if both ends have rsync. A successful push replaces the launcher process for a trial. Check status and use off at Home before the next push. The helper checks board, version, ELF architecture, size, digest, active launcher and storage state. The running launcher must approve the change. A consumed trial cannot restart itself through init. Reboot restores the built-in executable and disables trials. Turn off SSH separately when finished.

## Persistent Linux builder

Use a dedicated clean checkout and an empty path on a separate volume with space for a full Buildroot tree. Keep the toolchain and environment stable. Run `python3 tools/folio/developer/incremental.py /path/to/cache REVIEWED_FULL_COMMIT` to inspect the plan. Append `--execute` to run it on demand. It accepts the exact reviewed local HEAD, uses a lock and records the resulting compressed image digest. A cold build invokes make rgds-plus. UI source changes rebuild banana-ui from fresh sources and regenerate the image while retaining the kernel, toolchain, downloads and compiler cache. Changes elsewhere, an interrupted build or an altered image require a fresh directory. Preserve earlier images separately before reusing a build tree. This produces a development Buildroot image, separate from private Classic packaging.

No public self-hosted runner, listening service, automatic checkout or release upload is installed. Keep untrusted pull requests on isolated hosted runners. A full candidate still needs clean CI and hardware checks.
