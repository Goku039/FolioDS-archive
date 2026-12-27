# Folio DS native launcher progress

RG DS Plus • Alpha 1.5 Test 5 • 0.9.0-folio.10 • Physical verification pending

Use a spare TF1 and disposable data. Keep personal cards offline. The Test 2 setup recovery checks remain documented in the test kit for that build. QEMU loads the packaged kernel directly. Physical boot, device drivers, sleep and game performance remain unverified.

Test 5 validates manual and resume states before replacing the previous copy. It reclaims stale updater files before checking free space. See the [stress tests](FOLIO-STRESS.md).

Stock BananaLinux and Folio Test 2 both failed on the dual virtio display. Test 3 stopped automatic fallback to plain DraStic. Test 4 adds a separate SuperDrastic backend for the two virtual screens. See the [virtual test results and hardware limits](FOLIO-VM.md) and the [original failure comparison](FOLIO-SUPERDRASTIC-QA.md).

### Save synchronization

In Test 1 an erased file or a truncated file with a plausible size could replace a healthy peer after a previous sync. On the handheld, Test 2 checks the changed raw payload before overwriting a different peer. An all-zero, all-FF or smaller candidate requires manual review. Conflicting progress and malformed files now stop before Quick Resume cleanup. Keep a separate backup of both copies and the backup history before choosing a save. These checks cannot detect every form of damage or reconstruct lost progress.

**Native** means the screen runs in the launcher. **Partial** means part of the design remains. **Preview** marks missing editors. **Hardware** marks checks that require a real handheld or a complete image. All screens still need handheld testing.

| Area | Stage | Current behavior | Next check |
| --- | --- | --- | --- |
| Game Library | Native | The lower Game Library tile opens a single moving cartridge row. The fixed lower screen shows the title, play count and emulator. Card artwork comes from local media with an icon fallback. | Check long titles, large collections, ZIP files and real cover art. Compare insertion and return timing on both screens. |
| Home & resume | Native | The last game occupies the top tile. On a fresh card it opens the library. The lower tile always opens Game Library. Search and Settings remain in the footer. | Check the return from a real game and resume with a disposable save. The footer still differs from the original DS. |
| Boot & sound | Partial | The launcher renders the dual-screen startup, health notice and touch prompt. The private theme carries sound clips. The public source omits the reference recordings. | Check the cold-boot handoff, speaker volume, silence mode, cue timing and missed taps on hardware. |
| First-time setup | Native | The classic steps cover language, nickname, color, date, time, birthday, Wi-Fi, time zone, achievements, cover art and review. Online steps can be skipped. Color and birthday are local profile preferences. | Check power interruption and resuming each step. Color adds a small owner stripe. Emulator birthday propagation is unverified. |
| DS settings | Native | Start opens four DS tiles. The upper clock and calendar stay visible. B goes back, with no shutdown prompt. The touch test checks seven targets. | Check stylus accuracy on both physical panels. The test does not change calibration. Some nested editors still use existing layouts. |
| Folio settings | Native | R slides in Games, Display & audio, Connections and Device. L returns to the DS page. The shortcuts use existing BananaOS settings. Y still opens power controls. | Verify the shoulder buttons, lid behavior and every shortcut on the installed build. Check every label in longer languages. |
| Favorites & search | Native | Press Y to star a game. L and R change shelves. The Favorites list now refreshes immediately, including removal of its last game. Select opens search. | Test searching and switching shelves with a large TF2. The screenshots use disposable sample titles. |
| Per-game options | Native | X opens three pages for the selected title, covering emulator, shader, 3D, timing, microphone, CPU speed, titles, artwork, companion and achievements. SuperDrastic stays the default. Shaders remain game-specific. | Confirm the emulator and shader after relaunch. Check that switching games preserves each title’s own choices. |
| PictoChat | Partial | Four local rooms support stylus drawing. A posts a drawing to the upper screen. X clears the pad and B leaves. Ink is temporary. Touch and movement have sound cues. | Verify latency and drawing sounds on hardware. There is no wireless chat or persistent chat history. |
| Download Play & OTA | Partial | The Home tile opens the existing Folio updater. A disposable signed package passed local download, validation, installation to a mock inactive slot, rejection and rollback tests. | Test a full signed OS package on a spare card. The DS-style update flow is still a preview. There is no DS wireless game service or published release. |
| Keyboard | Native | Classic themes use three layers, masked password fields and the existing entry handlers. X toggles capitals, L switches symbols, Y adds a space and Start accepts. | Check a long name, password and server URL with physical buttons and touch. |
| Wi-Fi scanner | Native | X starts another scan. A selects a network. On saved entries, Y asks for a second Y before forgetting. B cancels. | Test open and secured networks, a failed join, a rescan and reconnection after sleep. |
| File manager | Native | Device → System → File manager opens the existing card browser. Y marks items and X opens actions. B at the card list returns to System. | Use disposable data for copy, conflict, cancellation and read-only TF2 checks. |
| Recovery | Native | Device → Recovery includes storage status, Save Manager, theme recovery, reset, previous version, diagnostics and power actions. Press R for page two. | Check installed manager output, rollback to a known good slot and both power options on spare media. |
| Wi-Fi & services | Hardware | Setup and settings use the inherited network, account and artwork controls. Offline setup passed. The test data contains no personal credentials. | Verify Wi-Fi reconnect after sleep, Bluetooth pairing, artwork fetching and achievement sign-in on the actual handheld. |
| Save Manager | Native | Device opens Save Manager and Recovery. File-based tests covered backup rotation, corrupt and blank saves, low space, interrupted restore, conflict preservation and protected copies. | Verify backup and restore with disposable game data on a spare TF1. Keep a verified copy elsewhere. Emulator save states stay separate. |
| TF2 & boot recovery | Hardware | The full-size signed update passed simulated slot selection, confirmation and rollback. TF2 starts read-only and stayed unchanged during a virtual boot. | Check removal, sleep and game saves with a disposable second card. |
| In-game menu | Hardware | The fork retains the Anbernic menu button, save and load slot selection, quick settings and emulator options. The illustration shows the interactive mockup. | Check all eight slots, failed loads, undo and emulator options with disposable saves. Verify rapid lid close and wake under load. |
| Game companion | Partial | The lower-screen corner opens the companion. Native tests cover counters, guides, sketch and closing the overlay. The Pokémon pages shown use synthetic data. Rich information requires a profile for each game and revision. | Test live data, display speed and audio on both emulators. Pokémon Black and the experimental game profiles still need real-device validation. |
| Clock, alarm & message | Native | Clock opens Alarm, Date and Time. The daily alarm uses the existing launcher minute check. User → Message stores up to 26 characters in the local profile. Start saves and Select cancels. | Check notification volume and time zone on hardware. The reminder cannot wake the device or interrupt a game. Messages stay on TF1. |
| Full image & gameplay | Hardware | Cold boot, repeat boot and clean shutdown passed in QEMU. | Use spare media to test real boot, touch, Wi-Fi, lid events, performance and all save slots in both emulators. |

## Local checks

Use a local copy of the six-color DS Hardware pack and an extracted system root. Reference videos, audio clips, ROMs, saves, firmware images and signing material stay outside this repository. Run the following from the repository root with a fresh output directory.

```sh
make -C ui host
python3 tools/folio/preview/alpha13/export.py "$LOCAL_DS_FONT" "$OUT/layers"
python3 tools/folio-theme.py "$HARDWARE_ZIP" "$OUT/themes.zip" --classic-art "$OUT/layers"
python3 -m zipfile -e "$OUT/themes.zip" "$OUT/themes"
python3 tools/folio/test-launcher.py ui/banana-ui "$ROOTFS" "$OUT/themes/folio-blue.json"
python3 tools/folio/test-game-options.py ui/banana-ui
python3 tools/folio/test-boot.py
python3 tools/folio/test-saves.py
python3 tools/folio/test-save-transitions.py
python3 tools/folio/test-manager.py
```

The alarm test checks every combination of time and switch state, malformed values, duplicate notifications and the next day.

```sh
c++ -std=c++17 -Iui/src ui/tests/folio-alarm.cpp -o "$OUT/test-alarm"
"$OUT/test-alarm"
```

## Building a private image

Use the pinned private Alpha 1.2.1 directory with its original `alpha.img`. Supply a clean staging directory containing the generated `themes` folder and ARM64 binaries under `bin` named `banana-ui`, `libsuperdrastic.so`, `folio-manager` and `folio-unpack`. Keep signing material outside the repository. The builder requires Python cryptography, mtools, gzip and SquashFS tools with zstd and pseudo-file support. Use an empty output directory.

```sh
python3 tools/folio/classic-image.py "$BASE" "$STAGE" "$DIST" "$KEY"
python3 tools/folio/test-update.py "$STAGE" "$DIST"/banana-rgds-plus-*.update.tar
```

The image builder checks the base digest, extracts the board boot files, installs the new launcher and themes, and compares all replaced files after compression. It verifies the decompressed download against the expected root and unchanged regions. The separate update TAR is signed. Test 1 passed full-size package verification, a loopback download and file-backed tests of rejection, installation, confirmation and rollback. No public OTA release was made.

For first hardware testing use a spare TF1 and leave TF2 out. Windows format prompts must be declined. Retain both original cards and a verified backup. Complete setup, shut down, restart and use a disposable game before considering a migration. An updated existing data partition may retain older user themes, so this build targets a clean TF1.
