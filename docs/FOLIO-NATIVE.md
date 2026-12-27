# Folio DS native launcher progress

RG DS Plus • Development branch • Not ready to flash

This checklist tracks the native launcher against the interactive design. The private Alpha 1.4 Test 1 image predates this work. The new launcher was cross-compiled and exercised under QEMU. No full OS image with these changes has completed boot testing.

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
| TF2 & boot recovery | Hardware | The inherited protections and rollback paths remain in the fork. File tests covered missing storage, failed starts, recovery and TF2 isolation. Previous virtual boots belong to Test 1. | Rebuild the complete image, boot twice, compare a disposable TF2 before and after, then test failed-boot rollback. Keep both original cards out. |
| In-game menu | Hardware | The fork retains the Anbernic menu button, save and load slot selection, quick settings and emulator options. The illustration shows the interactive mockup. | Check all eight slots, failed loads, undo and emulator options with disposable saves. Verify rapid lid close and wake under load. |
| Game companion | Partial | The lower-screen corner opens the companion. Native tests cover counters, guides, sketch and closing the overlay. The Pokémon pages shown use synthetic data. Rich information requires a profile for each game and revision. | Test live data, display speed and audio on both emulators. Pokémon Black and the experimental game profiles still need real-device validation. |
| Clock, alarm & message | Preview | The classic setup can set the date and time. Check the alarm and message editors separately against the preview. | Finish these editors and test clock synchronization, alarm behavior and profile persistence. The current build does not set a hardware alarm. |
| Full image & gameplay | Hardware | The ARM64 launcher runs under emulation. The older Alpha 1.4 Test 1 image does not contain this new UI. No replacement image or release was published. | Finish the pending UI, integrate the launcher, themes and emulator libraries, run full-image boot and upgrade tests, then use a spare TF1 for gameplay, heat, audio, sleep and save-state testing. |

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
python3 tools/folio/test-manager.py
```

The update harness used a reduced, disposable signed package and file-backed slots. The full-size fixture stopped at the free-space check. A full release upgrade remains unverified.

## Preparing a test image

The legacy image script reads the launcher from the base directory. Before signing, check the ARM64 launcher against the current build and include the generated theme JSON files, hardware sprites and shared classic directory under `/usr/share/banana/themes`. Verify the installed theme on first boot and with an existing data partition. Existing user themes must survive an upgrade.

Stage the RG DS Plus device tree, emulator bridge, recovery utilities and a new version. Check the completed root filesystem, package signature, image checksum, update and rollback on full-size disposable slots. Boot a spare TF1 with TF2 removed first. Keep a verified backup before testing a second card. Exercise sleep, wake, state slots and restore on a disposable save before using an existing library.
