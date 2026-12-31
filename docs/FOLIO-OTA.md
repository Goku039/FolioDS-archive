# Folio DS updates for RG DS Plus

The handheld reads GitHub Releases from [Goku039/FolioDS](https://github.com/Goku039/FolioDS/releases). A successful Actions run alone does not put an update on the device. The system needs a newer signed release and its checksum. Test 15a reports `0.9.0-folio.21`, so another build with that number cannot upgrade it.

## On the handheld

1. Back up TF1 and current saves. Connect power, charge to at least 40% and join Wi-Fi.
2. Open Download Play on Home, or **Settings → Folio → Device → Updates → Update**. Choose **Check for updates**. Under Updates, **Test versions** includes prereleases by default. **Update check** defaults to manual. Daily checks run when Wi-Fi connects, normally after at least 20 hours. They only look for available versions.
3. Review the version, notes and size. Choose **Download**. B leaves the transfer running. A during download cancels it and keeps partial data for the next attempt. To install offline, copy the signed update TAR into `banana/updates` on TF1 and refresh the list.
4. Select the package, press A to install and A again to confirm. Leave power connected. The installer verifies the signed contents and writes and checks the inactive system slot. Restart when prompted.
5. The new slot boots on trial. The boot guard checks launcher health and can revert to the old slot on a failed trial. Verify the running version and your saves. For a manual return use **Previous version**. Shut down and remove TF2 before starting an older system. Slot rollback does not undo user data changes.

## Preparing a release offline

Use the exact reviewed source checkout and its successful RG DS Plus image, boot and regression runs. Select a strictly increasing Folio version **before** those builds. Review redistribution rights for the actual payload. Keep private builds, user data and signing material out of releases and CI.

Download the `banana-rgds-plus` artifact. Keep the unsigned update TAR separate from the output directory. Record the TAR's SHA-256 from the image job's artifact checks on the same commit. The digest of the Actions ZIP or the disk image is different.

On a trusted offline Linux machine install a C compiler, OpenSSL development headers, squashfs-tools, Python 3.9+ and python3-cryptography. Use a clean directory on a drive with room for the input copy, extracted payload and signed copies. The following example assumes a future version .22. Supply the actual reviewed digest and path to the matching offline Ed25519 PEM key.

```sh
python3 tools/folio/prepare-ota.py \
    /input/banana-rgds-plus-0.9.0-folio.22.update.tar \
    "$REVIEWED_TAR_SHA256" "$OFFLINE_KEY_PATH" /output/folio-22
```

The tool checks the input digest, member names, sizes and payload hashes, board and version, boot confirmation marker, installed public key, updater, guard and verifier presence. It signs locally, runs the handheld's C verification code on the host and compares the signed manifest to the input payload. Discard incomplete output on error. A new signing key will not work with devices that trust the existing key.

Before distribution, validate the actual signed package on a spare TF1 with TF2 removed. Check upgrade from the previous version, both screens, restart, confirmation, rollback and preservation of disposable saves. A local fixture cannot check power loss or recovery on the physical device.

After review and explicit release approval, the GitHub release tag must match the version with a leading `v`, for example `v0.9.0-folio.22`. The two assets are the **signed output** `banana-rgds-plus-0.9.0-folio.22.update.tar` and `SHA256SUMS-rgds-plus.txt`. The unsigned CI input has the same filename. Never attach it. Preparing the package performs no upload or publication.

## Local verification

With the host launcher built, run these from the repository root. Tests use temporary keys, simulated storage and a local HTTPS feed.

```sh
python3 tools/folio/test-ota-preparation.py
python3 tools/folio/test-ota-contract.py
bash ui/tests/boot-guard.sh
```
