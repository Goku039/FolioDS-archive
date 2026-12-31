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

The reviewed reference at `5ae4366a` adds the page-three arrow on Home page two and the Switcher control in Play Time. Against `6f9dd09e`, only those two lower panels changed at each resolution. The other 292 frames matched exactly. The comparison still allows zero changed pixels. Separate native fixtures exercise the third page and both resume preview formats in test-play-log.py.
To reproduce the public comparison install Playwright, Pillow and Chromium on PATH. Build the candidate first and use clean, disposable output paths.

```sh
make -C ui -j4 ALSA=0 CXXFLAGS=-O1 banana-ui
git worktree add --detach ../visual-reference 5ae4366a081ff27e18705b399892e33836971794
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

## Timed development checks

For a private UI iteration, run the following in a clean checkout. All five arguments are local directories. Keep the evidence directory new on every invocation.

```sh
python3 tools/folio/developer/quick.py "$kit" "$base" "$reference" "$cache" "$out"
```

- The owner-controlled kit includes a reviewed commit in parent, immutable/bin with the prebuilt ARM helpers and emulator libraries, immutable/themes with all six installed themes, and immutable.sha256 with every file in both directories listed relative to the kit. Check these against the approved foundation before using them. Its executable build wrapper takes host or arm64 and configures dev-build.py with FOLIO_DEV_CACHE set to the kit's cache directory and the corresponding host or cross toolchain. The wrapper must inherit FOLIO_DEVELOPER for ARM. A change to the foundation, the assets or the build configuration requires a new review. The tool never updates the approved kit.
- The base directory holds the pinned private alpha.img required by classic-image.py. The reference is a previously reviewed visual.py capture. Do not point it at a new candidate's screens. The parent of out must already exist. Use a private, trusted cache outside the checkout. The cache holds development images, hashes and powered-off setup layers. Budget room for both 2 GiB virtual cards and packaging scratch. Old images remain in their original directories.
- The tool runs incremental native and ARM builds concurrently. The native tests compare both screens, exercise evictions, stress navigation and check artwork recovery. The ARM path builds the unsigned Developer Mode image using the existing precompiled base, validates the compressed and raw image, then exercises both emulator VMs. A successful development.json explicitly records release as false. The elapsed time depends on build and VM resources.
- A cache hit requires matching firmware inputs, tool and dependency fingerprints, and rechecked image digests. The setup layer is specific to the image bytes and VM harness. A new image always goes through cold setup. A warm run still exercises both emulators, visual comparison and stress tests. No previous pass is copied into the report. These local hashes catch stale or damaged files. Use trusted storage as anyone who can rewrite the inputs and hashes could replace them together.

For VM tests alone, use `tools/folio/developer/parallel-vm.sh IMAGE NEW_RESULTS [SETUP_DIRECTORY]`. This uses QEMU, mtools, an SSH client and the dependencies listed above. The first invocation performs setup on a disposable image. Separate writable children get synthetic games and temporary keys via an offline guest. Each boots independently and checks its own exit and shutdown. SuperDrastic requires the virtual-panel runner message and a live emulator, then a controlled TERM. This does not simulate a normal exit shortcut. BananaDS must display frames, exit through F + Start and leave a nonempty resume file. The children are discarded. Keep the logs and screenshots local.

## Candidate preparation and retests

Push a reviewed commit to a branch under `folio/candidate/` to start the full GitHub workflow immediately. Reserve these branches for actual candidates because they consume the full build and endurance time. Ordinary developer pushes continue to run source tests without building firmware. The normal manual image option remains available. Each full run assembles a new Plus image alongside the other checks, runs eight parallel frame replays, and requires the complete cold boot suite including update, restart, save integrity and rollback on one continuous card.

Run `python3 tools/folio/developer/candidate.py` from a clean checkout to look up the saved full GitHub results for that exact commit. It requires a matching repository and workflow, successful jobs including the candidate gate, and successful rendering steps on all eight replay workers. It never mixes separate runs. Add `--start` on folio/ds-first-run, the developer branch or a candidate branch to request a missing full run using authenticated gh after the remote commit matches. It refuses to dispatch over pending or failed checks. Verify the exact run head if the branch moves. This only covers GitHub's image. Private packaging, private boot tests and hardware confirmation are separate.

For a boot-script correction on the same branch, dispatch ci.yml with the earlier run number from the URL in retest, leaving image disabled. This command uses the numeric Actions run ID in RUN_ID.

```sh
gh workflow run ci.yml --ref "$branch" -f retest="$RUN_ID"
```

Only images produced with the new digest manifest are eligible. The prior image job must have succeeded and its run must have finished. The verifier checks the originating repository, workflow, branch, SHA ancestry, digest and Plus board. Changes outside the boot and controller harness allowlist in `ci-image.py` require a fresh build. An expired artifact fails. A boot-only pass is diagnostic and cannot satisfy the candidate gate. Full verification still requires a clean run for the reviewed revision.

## Image and boot acceleration

Pushes to `folio/ds-first-run` run **Prepare Folio dependencies** in parallel with ordinary CI. A single producer completes its work while the newest pending push waits. It checks for the exact dependency key without downloading a matching tree. On a miss it builds and seals the pre-launcher tree using the same action as the image job. It cannot certify a candidate. To avoid two cold builds, let a missing key finish preparing before requesting a full run. The image job can always build independently if preparation failed, is still running or the cache was evicted.

The Docker tool image is keyed by architecture and the checked-in Dockerfile. Refresh the pinned base or change the Dockerfile deliberately for security updates. Calendar boundaries no longer force unrelated rebuilds. Only a successfully probed tool bundle can be saved. The compiler cache uses one key per architecture, tool recipe, Plus configuration and Makefile. Cold runs only upload missing auxiliary caches up to 2 GiB for compiler data and 3 GiB for downloads, measured before compression. The exact dependency tree is saved last. GitHub handles eviction of old entries. No job needs cache deletion rights.

The image job loads the same tool bundle. It checks the image ID and starts the compiler and QEMU before use. If the environment is unavailable it installs the tools on the hosted runner and does a full build. The GitHub checkout does not persist credentials. No private files belong in either cache.

- Buildroot stops before building banana-ui or applying the root filesystem overlay. The cache key covers the Docker image and repository tree. It excludes VERSION, launcher-only sources, docs/, ui/tests/, direct test scripts and test sources under tools/folio/, and the host tools listed in ci-cache.py. Changes to shared bcomp and bovl inputs, build scripts, or unrecognized paths still force a rebuild. Every test runs against the current checkout. The Actions summary reports cache verification or the reason for a clean rebuild. The time shown covers that step alone, excluding cache transfer. Once warm, avoid restoring the source archives or saving another copy of the full compiler cache. This limits eviction of the matching Docker image. Cache eviction or a new tool image makes the next run cold.
- A SHA-256 manifest covers file names, modes, contents and symlink targets. Missing, changed or finalized trees get a clean build. A failed warm compilation gets one clean attempt. A test failure fails the run. Only use trusted caches. A digest stored alongside a cache detects damaged files but cannot authenticate a malicious replacement.
- Save-sync jobs allow 90 seconds each for index refresh and package download on the hosted runner mirror. On a stall they retry once against signed Ubuntu archives with a 180-second allowance per network phase. Package installation and the suites themselves run normally.
- Both jobs check the same image digest and independently complete cold setup. The system job runs both emulators in sequence, checks a forced exit and verifies the real BananaDS resume file through signed update, trial and rollback on one card. The controller job runs three SuperDrastic exit paths on isolated copies and checks that the original setup card is unchanged. Both jobs must pass. Logs must include all three exit markers, at least 84 system checks with zero failures, both trial confirmations and both resume checksums.
- While the image builds, Ubuntu packages are prefetched and the ARM64 host probes KVM with a diskless four-CPU guest. An available KVM backend selects ARM64. Otherwise the test uses the x86 runner with software emulation. Set the Actions variable `FOLIO_ARM64_BOOT=false` to force the latter. Boot jobs verify package indexes on their own runners and repeat the acceleration check before attaching storage. A guest failure is final.
- Only temporary raw media may use tmpfs when it has at least 5 GiB free and the host has 7 GiB of available memory. Set `FOLIO_RAM_CARD=off` to use disk. SD emulation, flushes, full readback and reboots remain enabled. RAM backing cannot measure physical card durability. Logs and screenshots stay on the runner disk and are the only uploaded VM evidence.
- The boot wrapper enables event-based session, controller and display readiness checks. The monitor waits for acknowledgments. Gameplay observation periods and resource measurements remain mandatory. For local checks `FOLIO_QEMU_ACCEL=tcg` forces translation and `FOLIO_QEMU_ACCEL=kvm` requires KVM.
- Run `python3 tools/folio/developer/test-ci-build.py` for disposable cache, fallback, probe and controller failure tests. Use a full candidate to measure actual build and boot times. Compare the first cold run with a later eligible cache hit, including cache transfer time.

## Time and frame coverage

Use one full CI dispatch on the exact reviewed commit. Source tests, save fixtures, sanitizers, the instrumented launcher, the replay build, extended navigation and the Plus image build start independently. The image must succeed before its own boot test. Every required job must succeed for candidate approval. A plain push to folio/ds-first-run runs development checks without building a release image. Preserve the separate private image checksum and cold boot evidence.

- Extended navigation splits each resolution into two disjoint 25-batch jobs. Each job consumes the same seeded random stream as the original sequential test. The direct `test-stress.py BINARY extended` command still runs all 100 batches.
- The `clock` test advances headless UI timestamps through a long idle period and an interrupted scroll. The alarm fixture feeds four years of minute boundaries to the real reminder logic. Neither changes system time. The quick smoke run also tests memory and frame latency with a real clock.
- Every full candidate requires eight replay workers. They share one host renderer compiled for this run. Each checks the executable against the SHA-256 emitted by the build job. Actual concurrency depends on available runners.
- The separate leak check builds a clean host launcher with ASan, LeakSanitizer and UBSan. It first confirms the runtime rejects a deliberate 123-byte leak. It then exercises broken artwork recovery and 12 successive cartridge switches, Home returns and Settings visits per resolution with disposable data. Run `tools/folio/test-launcher-leaks.sh` locally on Linux with GCC and the host dependencies. Leak detection runs on normal exit. Uninstrumented replay jobs still measure memory and frame timing because sanitizer overhead changes both.
- For an independent replay diagnostic, select **Folio DS source checks** on the working branch, enable **replay**, and leave **extended** off. This uses a renderer build and eight workers plus normal source and sanitizer jobs. Full candidates already include this work. Avoid a second dispatch.

```sh
gh workflow run folio-source-checks.yml --ref folio/ds-first-run -f replay=true
```

Each replay worker measures 54,000 full 1024×768 frames using batches of 600, checks p95 frame time and resident memory and requires final screenshots of both panels. All eight workers together render 432,000 frames. There is no minimum elapsed time. Each worker starts a fresh process, so faults that depend on a long uninterrupted session can escape this check. For a single process run `python3 tools/folio/test-stress.py /path/to/banana-ui replay`. A separate diagnostic run cannot supply missing results.
