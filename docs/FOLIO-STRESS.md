# Folio DS 1.5 Test 5 • RG DS Plus

This is a private test build. Use a spare TF1 with the original TF1 and TF2 removed. Make independent backups before bringing over any personal saves.

## Save protection

In Test 4, a managed save could rename an incomplete temporary file over a good state. A regression test reproduced the loss with the original SuperDrastic file handling code. Test 5 checks the header, compressed stream, minimum screen data and v14 length, and flushes the temporary file before replacing a manual slot, undo copy or quick resume. These checks cannot guarantee that a structurally valid state is correct for a specific game or that a physical card survives sudden power loss. The extra work occurs during saving, so check save latency on the handheld. The change covers the managed paths. Raw emulator hotkeys need separate testing.

Test 5 launched Orchard five times and returned to the menu five times. The VM used eight distinct basket positions. Each position was measured from the rendered basket after the save and again after loading. The test loaded slots in the order 4, 1, 6, 3, 8, 5, 2, 7. Test 5 used the packaged kernel and system partition on a previously initialized disposable card. Separate tests used the fresh compressed image.

| Slot | Saved X | Restored X |
| --- | ---: | ---: |
| 1 | 18 | 18 |
| 2 | 231 | 231 |
| 3 | 90 | 90 |
| 4 | 189 | 189 |
| 5 | 69 | 69 |
| 6 | 141 | 141 |
| 7 | 57 | 57 |
| 8 | 135 | 135 |

The host and ARM64 user-mode checks each used eight real Orchard states captured from the Test 4 VM. For each state, 18 damaged copies included missing and partial data, invalid lengths, all-zero and erased files, extra bytes, an undersized compressed payload and changes at eight offsets. The tests rejected all 144 damaged candidates on each architecture. The previous file stayed identical. All eight healthy replacements succeeded. Separate tests covered 12 failed writes across manual and resume saves and 26 cross-emulator save cases.

## Update recovery

Test 4 measured disk space before clearing leftover unpacked files. On a nearly full card this could require a second retry. Test 5 clears the updater's own staging directory under the existing install lock before checking the available space.

The full signed Test 5 package was exercised on file-backed partitions. The test stopped the updater after unpacking, partway through the root write, before readback, between boot files, before switching the default, and after switching but before confirmation. The active partition and sample save stayed intact. Retry with simulated limited free space, rollback, boot confirmation and manual switching passed. The ARM64 verifier checked the full signed package separately.

A second test ran inside QEMU with a small signed test payload, simulated battery and disposable virtual partitions. It stopped after one of two chunks. Folio refused the incomplete slot, accepted a retry and returned the default to A after an unconfirmed B trial. All eight files matched their original checksums after each step. This checks recovery decisions in Linux. It skips the hardware bootloader and does not simulate physical card damage.

An additional full-package VM attempt timed out in the 300-second virtual SD copy step before installation. The smaller payload exercised the updater and rollback inside Linux. End-to-end installation of the full package inside the VM remains unverified. No public OTA release was made.

## Repeating the checks

From the repository root, use the pinned SuperDrastic checkout and a trusted local package. The updater tests create temporary files and use a loopback server. See [release test dependencies](../tools/folio/README.md).

    sh tools/tests/folio-superdrastic.sh /path/to/SuperDrastic
    python3 tools/folio/test-boot.py
    python3 tools/folio/test-saves.py
    python3 tools/folio/test-save-transitions.py
    python3 tools/folio/test-manager.py
    python3 tools/folio/test-update.py WORK SIGNED_TAR --interruptions

[Virtual hardware limits and controls](FOLIO-VM.md) apply. Keep testing physical sleep, speakers, touch, performance, charging and Wi-Fi separately. The virtual machine uses silent audio and software scaling. It cannot establish stability in Pokémon Black or other retail games.
