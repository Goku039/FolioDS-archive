# Folio DS private release tools

The RG DS Plus Alpha 1.2 overlay is derived from the private Test 1 image. Its upstream base is BananaOS v0.8.1. This directory contains only source and tests. A retail game, user save or key is never required for the tests of save handling.

## Creating a subsequent update

1. Increase the numeric suffix of `0.9.0-folio.N` in VERSION. Set the stage, build name and version in the firmware. Keep the target and public verification key consistent across upgrades. Use the original publisher key for every upgrade. Keep a secure backup of that key outside the project. If lost, preparing a replacement image and reflashing will be necessary.
2. Rebuild the RG DS Plus root, including the launcher and libsuperdrastic, against the pinned ARM64 runtime. The verification helper needs OpenSSL 3 libcrypto and the public key `/etc/banana/folio.pub`. Verify the helper and public key in the actual root before signing. The private overlay builder `image.py` expects the original Test 1 pseudo-file dump, Test 1 image, new ARM64 banana-ui, the private staging tree and an empty output directory. Run `python3 tools/folio/image.py BASE WORK OUTPUT PRIVATE_KEY`. BASE contains folio.pf, test.img and banana-ui. WORK contains the staged bin, meta and boot directories. Keep the key outside the repository and check that it matches the deployed public key. The normal Buildroot update producer emits unsigned upstream packages, which the Alpha client refuses.
3. Stage board, VERSION, boot-confirm containing 1, Image, rk3568-anbernic-rg-ds-plus.dtb and rootfs.squashfs in one directory. The version in that directory must match the version inside the root. Run `python3 tools/folio/package.py STAGING PRIVATE_KEY OUTPUT` with Python cryptography installed. The signer uses Ed25519 over the SHA-256 digest of the preceding fixed-order USTAR records. Never use the deployed publisher key for test fixtures. All new firmware must come from a trusted build.
4. Verify the signed package with `folio-unpack PUBLIC_KEY PACKAGE`. It prints the signed manifest. A third argument of an empty directory enables staging. Discard the entire staging directory on failure. The updater also validates files against the signed manifest, validates the power, active slot, system card and boot entries, and compares the actual bytes written to the inactive slot with the expected hashes.
5. For a private update, transfer the newer signed TAR using File sharing. For OTA discovery, only after checking release rights and obtaining publication approval, use tag `v0.9.0-folio.N` in Goku039/FolioDS with the unchanged TAR and SHA256SUMS-rgds-plus.txt from step 3 as assets. Mark alpha builds as pre-releases. The Alpha client looks at the first ten public releases. No release is published by these scripts. The channel ships full replacement system slots, so no user data partition is included.

## Checks

Run `python3 tools/folio/test-boot.py`, `python3 tools/folio/test-saves.py` and `python3 tools/folio/test-update.py WORK SIGNED_TAR`. The latter expects WORK/boot/{a,extlinux}, WORK/meta/{folio.pub,version}, WORK/payload/rootfs.squashfs, the matching SHA256SUMS next to SIGNED_TAR, a native C compiler, libcrypto headers, openssl, curl and Python 3.11+. It maps the production update script's device paths to regular files in a temporary directory and the two GitHub hosts to an ephemeral local TLS service. It simulates a previous Folio version to allow a first-install test. Use only trusted builds and test directories.

Host checks do not exercise actual Wi-Fi, power loss, the flash controller, the kernel's lid event or the physical displays. Use the [handheld checklist](../../docs/FOLIO-ALPHA1.2.md) before migrating any personal data.

## Before reusing TF1

Open `preflight.html` locally in a recent Chrome or Edge browser. It reads a standard full dual-slot BananaOS image, compares a pair of DS saves and checks the compressed RG DS Plus Alpha 1.2 image. Each check works independently. The drive letters are hidden from the page. Select one save on TF1 and its separate copy on the computer. Keep the original and the copy if their contents differ.

The disk check reads both GPT headers and partition tables plus a few filesystem signatures. It cannot verify the entire image, the bootloader or the integrity of game progress. Verify the full backup against the source card with the imaging program before writing to TF1. Keep TF2 disconnected for the first test.

To run the browser checks with Playwright and Chromium, use `python3 tools/folio/test-preflight.py FULL_DISPOSABLE_BANANAOS_IMAGE ALPHA_1_2_IMG_GZ`. Use only a disposable test image. The tests compare synthetic saves, exercise mismatches and verify the release checksum without a remote server.

## Alpha 1.2 additions

Build the new manager with the target C++17 toolchain against the same ARM64 runtime and OpenSSL libcrypto as the image. Store the executable in WORK/bin/folio-manager. An example with a configured cross toolchain follows.

```sh
"$CXX" -std=c++17 -O2 -mcpu=cortex-a55 tools/folio/manager.cpp -lcrypto -o "$WORK/bin/folio-manager"
```

Run `python3 tools/folio/test-manager.py` on the host. Only the test harness should define FOLIO_FIXTURE. It redirects data and lock paths to a temporary directory. The production binary requires writable storage on the actual root disk. The manager acquires BananaOS save.lock before folio-manager.lock. The launcher and sync adapter take the latter around save reconciliation. The original BananaOS vault and home server pages remain independent.

See the [Alpha 1.2 hardware guide](../../docs/FOLIO-ALPHA1.2.md) for recovery, backup, TF2 and migration checks. Recalculate the download hash and file size in the offline checker when repackaging a release.
