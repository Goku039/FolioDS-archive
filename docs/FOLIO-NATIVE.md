# Folio DS native launcher progress

## Changes after Test 5 on folio/ds-first-run

Alpha 1.5 Test 11 candidate, version 0.9.0-folio.16. Test 11 adds Daily Cartridge, Birthday Mode, the revised Settings buttons and more offline guides. Includes the Test 6 changes, the Test 7 cartridge features and Test 8 [Kirby companion](FOLIO-COMPANION.md#kirby-super-star-ultra). Test 10 includes the Test 9 offline guides, bundles all available profiles, and adds local game records and mechanical picker sounds. A passed source workflow does not establish hardware readiness. Keep the existing card and backup intact. Rebuild the launcher **and** regenerate its themes before testing. The old classic theme burns the text “Folio DS” into the second line.

| Input | Home | Game Library |
| --- | --- | --- |
| D-pad | Move to a visible neighbour, skipping the empty card | Browse games or jump by letter |
| L / R | Previous or next tile, including the footer | Switch shelves |
| A | Open the focused tile | Play |
| X | Continue the last played DS title | Per-game settings |
| Y | Toggle the star on the DS system | Toggle the selected game's star |
| Start / Select | Settings / Search | Settings / Search |

These follow the stock [CartMenu controls](https://github.com/Bananalinux/BananaLinux/blob/main/ui/src/carts.cpp#L380-L405) with spatial movement for the split rows. The upper card stays disabled until a game appears in play history. The existing five-second play threshold excludes short failed starts. Continue launches that title through the usual emulator and Quick Resume settings. It never chooses a manual state slot. The bottom Game Library remains available independently.

### Second Home page and Play Time

In the updated Classic pack, tap the lower-right arrow or select it with the D-pad and A. Both pages use the same four tile borders, selection corners and touch regions. Play Time occupies the upper tile. The other three feature positions stay inactive until assigned. B or the reverse arrow returns to the main page. The Recent shelf remains accessible in Game Library.

Play Time reads the existing local DS records for games visible in the current library. The duration bar shows the selected game's share of total time. The lower list starts in library order. Press A or tap Sort to cycle through most time, play count, recent activity and library order. Tap a row or use Up and Down to inspect a title. L and R turn pages. B returns to the feature page. X and Y are inactive in the list.

Regenerate the Classic layers with `tools/folio/preview/alpha13/export.py` before running `tools/folio-theme.py --classic-art`. The new pack includes `classic/home-extra.png`. Earlier packs retain the previous shortcut. Run `python3 tools/folio/test-play-log.py ui/banana-ui /path/to/folio-blue.json` with the regenerated pack. The visual audit also runs this test with disposable records.

### Birthday Mode

On your saved birthday the Classic theme shows a small cake on the upper startup panel and next to the calendar month. It follows the console's local date. First setup keeps the ordinary startup, and a skipped splash stays skipped. The same animation duration, touch prompt and chime are used. February 29 is celebrated only on leap days. To change the date, open Settings → User → Birthday.

### Game Library

After Test 12a the Classic library returns to All games, Favorites and Recent. Tap a tab or cycle with L and R. B returns to Home. Y toggles a favorite and X opens the cartridge. Rebuild the Classic themes with the launcher to remove the old fourth tab. All eight manual save slots remain available.

### Play transition after Test 7

The [SLOT insertion code](https://github.com/slot-cfw/slot/blob/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot/src/app.rs#L5796-L5812) gates gameplay on core readiness. Its [dual-panel path](https://github.com/slot-cfw/slot/blob/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot/src/app.rs#L14897-L14936) starts with the card below. Folio already has the card on top. It follows the [slot lip and catch](https://github.com/slot-cfw/slot/blob/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot-ui/src/slot_chrome.rs) on that panel while the lower panel keeps the game details in place.

The Classic theme requests a launch at 620 ms. During travel a Linux worker hints that the first MiB of the selected ROM will be needed. The hint is optional. The existing sync check, play limit, save lock and display handoff still run before the emulator starts. A launch request and the first playable frame are separate events. Measure both on the handheld with each emulator and a cold TF2 card. Check touch after a long idle, repeated A, audio release and the first image on each display. The theme alone changes the motion and cue timing. The refreshed touch clock and read-ahead require a new launcher.

### Changes after Test 12a (source only)

SuperDrastic keeps its eight menu slots. F with either shoulder no longer saves or loads. See the Game Switcher controls below. Test the menu slots with disposable progress on the next device build. Recheck cold Settings entry, setup completion and fast carousel reversals on hardware.

### Cartridge library and chip picker

The generated Classic pack includes folio-card.png, folio-board.png and folio-board-ir.png shared between all six colours. Rebuild banana-ui, banana-scrape and the theme pack together. Previously copied theme files on TF1 can override a new system theme.

- **Settings → R → Display & audio → Cartridge scans → DS cartridge scans** matches every DS entry on both mounted cards. **X → Down → A → Cart Studio → Find scan** limits the same job to one game. Both operations require Wi-Fi and are user-initiated. Return to the library after completion. Auto prefers an exact product-code scan from TF1, then a local cartridge front, then the game icon and title. Cover and Game icon override the choice per library key. B cancels. No media directories need to be deleted.
- The cartridge job reads the DS header, including supported archives. It reuses validated TF1 cache entries, then requests the region and four-character code from [GameTDB](https://www.gametdb.com/DS/AMCE). If that fails or gives an invalid image, it automatically tries the matching [LaunchBox](https://gamesdb.launchbox-app.com/) cartridge front. The counter and bar show how many library entries have a validated cartridge front, including earlier scans on TF1. Games sharing a cartridge code share a download. Failed attempts, corrupt images and missing matches never advance the counter.
- Each provider waits independently while the other can keep working. For a dropped connection, DNS failure, timeout or temporary server error, Folio retries after 5 seconds and then 15 seconds. For rate limits (429) the defaults are 60 and 120 seconds. A server's requested delay on a 429 or 503 takes precedence. **Cartridge scans** shows the reason and a countdown. Only missing fronts are retried. Folio skips repeat requests for a missing file (404) and stops using a provider that denies access (403) or fails certificate verification.
- If a wait exceeds 15 minutes or retries run out, start another scan later. A new scan respects outstanding server delays until they expire or you reboot. Rebooting ends pending retries. Saved fronts remain on TF1.
- The LaunchBox request uses only the artwork filename in the built-in index. Neither service receives ROMs, local filenames or save data. TF1 stores validated PNGs and JPEG fronts converted to PNG under `banana/cache/nds-cards`. The job does not write beside games on either card. Classic only offers the cartridge scan here. Scan progress appears on the lower panel. Cover is an explicit per-game choice in Cart Studio.
- Regenerate `ui/src/folio_fronts.inc` with `tools/folio/make-card-index.py` using the LaunchBox metadata archive and the libretro No-Intro DS catalog. The index uses normalized title matches with a single database ID and matching region. It only accepts Nintendo DS “Cart - Front” records, excluding fan art and boxes. No game data or images are included. Provider tags can be inaccurate. A shared serial cannot identify every regional printing, revision or hack. A local scan can override the result.
- **X** opens the card on the upper screen. Left and right swap SuperDrastic and BananaDS. The active upper chip carries the selection. Down highlights the large U1 chip. A on U1 opens the other settings on the lower panel. B returns to U1 and Up returns to emulator selection. The lower screen stays on game information until U1 opens. X restores the system default in the preview. A commits and B cancels. Swipes move the focus. The A and B hardware buttons confirm or cancel. Motion off bypasses travel. The two illustrated boards use the same emulator footprints. Known IR families IPK, IPG, IRA, IRB, IRD, IRE and IMW get an additional receiver. These are illustrations of two PCB families.
- The [SLOT picker](https://github.com/slot-cfw/slot/blob/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot/src/core_picker.rs) and [board](https://github.com/slot-cfw/slot/blob/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot-ui/src/board.rs) informed the 160 ms slide, 260 ms lift, five-degree lid tilt, 180 ms hop and 320 ms close. [SLOT artwork jobs](https://github.com/slot-cfw/slot/blob/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot/src/art/jobs.rs) use an indexed artwork collection. Folio looks up DS fronts by game code.

### Cartridge sounds

[SLOT's picker](https://github.com/slot-cfw/slot/blob/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot/src/app.rs#L9413-L9469) does not emit a dedicated chip sound. Its [DS recordings](https://github.com/slot-cfw/slot/blob/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot/src/audio/sfx.rs) are for inserting and ejecting cartridges. Folio uses the first 52 ms of ds_eject.pcm and 84 ms of ds_insert.pcm on the lid and the three chip positions. The original recordings and license are in usr/share/banana/slot-sfx. The launcher prepares the stereo samples once when the theme loads, fading the final 5 ms.

The lid click follows the slide/lift boundary. The chip releases on departure and seats once at the destination. Reversing mid-flight does not restart the release. With motion off a change clicks once. Menu sounds Off and Quiet apply. Theme authors may override boardLift and boardSeat or set them to off. The separate Play transition retains the theme's insert cue.

### DS cartridge artwork

The Classic theme generator requires Pillow and packages one shared `folio-card.png` alongside the six theme JSON files. Copy that PNG too when updating an existing TF1 theme folder. Back up the original folder first.

For `roms/nds/Example.nds`, a tightly cropped front scan in `roms/nds/media/cart/Example.png` or `.jpg` supplies the whole card, including any printed code, rating and publisher marks. The library also supports a cartridge entry in gamelist.xml. Use a scan matching the release and region for an accurate label. Without a scan, Auto displays the game icon and title. Only the Cover setting puts a box image inside the shell. The fallback cannot recover the original printed details. BananaOS saves title screens in `media/label`, so the carousel ignores that directory. No media files need deletion or conversion.

### Checks before a hardware candidate

- Run the native suite below with a freshly generated Classic theme. Preserve the captured frames from test-first-run.py. Check all sixteen swatches, cancel, save and restart. Confirm the chosen colour appears on Settings bars, brackets and the Home cursor.
- In Options move from Language up to Start-up, down to Language, then right to Screens. A blocked direction should keep the cursor still and stay silent. B should return one level each time.
- Try X before a play, after a four-second launch, after a recorded session of the second game, and after removing that game from the fixture. Check card touch and Y persistence independently. Verify on the physical buttons too.
- Record at least ten seconds of the Home clock through speakers and headphones. Check Normal, Quiet, Off, motion off, other pages, game entry, lid close, charging and wake. Check idle power with ticking enabled since the amp can stay awake. A software event alone does not establish audibility.
- Capture both panels during normal shutdown. The menu should fade to white, the boot outlines should gather around the original mark and both screens should reach black together by 1440 ms. The lower panel should have no health notice or touch prompt. Check splash disabled and the post-game bypass. Confirm saves are flushed. No physical checks are recorded as passed.

## Test 5 history

RG DS Plus • Alpha 1.5 Test 5 • 0.9.0-folio.10 • Physical verification pending

Use a spare TF1 and disposable data. Keep personal cards offline. The Test 2 setup recovery checks remain documented in the test kit for that build. QEMU loads the packaged kernel directly. Physical boot, device drivers, sleep and game performance remain unverified.

Test 5 validates manual and resume states before replacing the previous copy. It reclaims stale updater files before checking free space. See the [stress tests](FOLIO-STRESS.md).

Stock BananaLinux and Folio Test 2 both failed on the dual virtio display. Test 3 stopped automatic fallback to plain DraStic. Test 4 adds a separate SuperDrastic backend for the two virtual screens. See the [virtual test results and hardware limits](FOLIO-VM.md) and the [original failure comparison](FOLIO-SUPERDRASTIC-QA.md).

### Save synchronization

In Test 1 an erased file or a truncated file with a plausible size could replace a healthy peer after a previous sync. On the handheld, Test 2 checks the changed raw payload before overwriting a different peer. An all-zero, all-FF or smaller candidate requires manual review. Conflicting progress and malformed files now stop before Quick Resume cleanup. Keep a separate backup of both copies and the backup history before choosing a save. These checks cannot detect every form of damage or reconstruct lost progress.

**Native** means the screen runs in the launcher. **Partial** means part of the design remains. **Preview** marks missing editors. **Hardware** marks checks that require a real handheld or a complete image. All screens still need handheld testing.

| Area | Stage | Current behavior | Next check |
| --- | --- | --- | --- |
| Game Library | Native | The lower Game Library tile opens a single moving cartridge row. The fixed lower screen shows the title, play count and emulator. A local front scan takes priority over a cover, followed by the game icon and title. | Check long titles, large collections, ZIP files and real cover art. Compare insertion and return timing on both screens. |
| Home & resume | Native | The last game occupies the top tile. In Test 5 a fresh card also opens the library from this tile. The branch removes that fallback. The lower tile always opens Game Library. Search and Settings remain in the footer. | Check the return from a real game and resume with a disposable save. The footer still differs from the original DS. |
| Boot & sound | Partial | The launcher renders the dual-screen startup, health notice and touch prompt. The private theme carries sound clips. The public source omits the reference recordings. | Check the cold-boot handoff, speaker volume, silence mode, cue timing and missed taps on hardware. |
| First-time setup | Native | The revised Classic setup asks for language, then shows a welcome screen and five steps for nickname, colour, date, time and birthday. Wi-Fi, time zone, RetroAchievements and optional cartridge scans follow Birthday. Finish or START saves setup and opens Home directly. A failed completion write leaves Finish available. | Check power interruption and resuming each step. Check the colour preview and retained selection. Emulator birthday propagation is unverified. |
| DS settings | Native | Start opens four DS tiles. Both tabs describe the selected category below the clock and calendar. B goes back, with no shutdown prompt. The touch test checks seven targets. | Check stylus accuracy on both physical panels. The test does not change calibration. Some nested editors still use existing layouts. |
| Folio settings | Native | R slides in Games, Display & audio, Connections and Device. L returns to the DS page. The shortcuts use existing BananaOS settings. Y still opens power controls. | Verify the shoulder buttons, lid behavior and every shortcut on the installed build. Check every label in longer languages. |
| Favorites & search | Native | Press Y to star a game. L and R change shelves. The Favorites list now refreshes immediately, including removal of its last game. Select opens search. | Test searching and switching shelves with a large TF2. The screenshots use disposable sample titles. |
| Per-game options | Native | X opens three pages for the selected title, covering emulator, shader, 3D, timing, microphone, CPU speed, titles, artwork and achievements. SuperDrastic stays the default. Shaders remain game-specific. | Confirm the emulator and shader after relaunch. Check that switching games preserves each title’s own choices. |
| PictoChat | Partial | Four local rooms support stylus drawing. A posts a drawing to the upper screen. X clears the pad and B leaves. Ink is temporary. Touch and movement have sound cues. | Verify latency and drawing sounds on hardware. There is no wireless chat or persistent chat history. |
| Download Play & OTA | Implemented, hardware validation pending | [Folio updates](FOLIO-OTA.md) covers signed release preparation, GitHub checks, resumable download and inactive-slot installation. | Validate the first actual upgrade and rollback on a spare TF1 before distribution. DS wireless game service is separate. |
| Keyboard | Native | Classic themes use three layers, masked password fields and the existing entry handlers. X toggles capitals, L switches symbols, Y adds a space and Start accepts. | Check a long name, password and server URL with physical buttons and touch. |
| Wi-Fi scanner | Native | X starts another scan. A selects a network. On saved entries, Y asks for a second Y before forgetting. B cancels. | Test open and secured networks, a failed join, a rescan and reconnection after sleep. |
| File manager | Native | Device → System → File manager opens the existing card browser. Y marks items and X opens actions. B at the card list returns to System. | Use disposable data for copy, conflict, cancellation and read-only TF2 checks. |
| Recovery | Native | Device → Recovery includes storage status, Save Manager, theme recovery, reset, previous version, diagnostics and power actions. Press R for page two. | Check installed manager output, rollback to a known good slot and both power options on spare media. |
| Wi-Fi & services | Hardware | Setup and settings use the inherited network, account and artwork controls. Offline setup passed. The test data contains no personal credentials. | Verify Wi-Fi reconnect after sleep, Bluetooth pairing, artwork fetching and achievement sign-in on the actual handheld. |
| Save Manager | Native | Device opens Save Manager and Recovery. File-based tests covered backup rotation, corrupt and blank saves, low space, interrupted restore, conflict preservation and protected copies. | Verify backup and restore with disposable game data on a spare TF1. Keep a verified copy elsewhere. Emulator save states stay separate. |
| TF2 & boot recovery | Hardware | The full-size signed update passed simulated slot selection, confirmation and rollback. TF2 starts read-only and stayed unchanged during a virtual boot. | Check removal, sleep and game saves with a disposable second card. |
| In-game menu | Hardware | The fork retains the Anbernic menu button, save and load slot selection, quick settings and emulator options. The illustration shows the interactive mockup. | Check all eight slots, failed loads, undo and emulator options with disposable saves. Verify rapid lid close and wake under load. |
| [Pokémon companion](FOLIO-COMPANION.md) | Optional | Off by default. Enable under Folio → Games → Nintendo DS. The generic DS overlay has been retired. | Check the icon stays hidden with the feature off and for unrelated games. Test live data with both emulators on a supported edition. |
| Clock, alarm & message | Native | Clock opens Alarm, Date and Time. The daily alarm uses the existing launcher minute check. User → Message stores up to 26 characters in the local profile. Start saves and Select cancels. | Check notification volume and time zone on hardware. The reminder cannot wake the device or interrupt a game. Messages stay on TF1. |
| Full image & gameplay | Hardware | Cold boot, repeat boot and clean shutdown passed in QEMU. | Use spare media to test real boot, touch, Wi-Fi, lid events, performance and all save slots in both emulators. |

## Repeatable Linux checks

In a disposable Linux build checkout, run `bash tools/folio/check-source.sh`. It runs the host build, fixture-based navigation, both panel sizes, real ALSA file output, input, alarm, clock, boot decisions, save handling and second-card tests. It continues through independent failures and exits nonzero if any command fails. The renderer fixture uses solid tiles. It verifies behaviour without reproducing the private theme's artwork.

Supply the extracted root and actual generated theme as the two arguments to include the real launcher and first-run tests. Retain the commit ID, test logs, output frames and the package digest together. A source-only result cannot certify the installer, both card slots, the audio hardware, lid suspend, physical boot, or game compatibility.

For an image candidate, follow [the stress checks](FOLIO-STRESS.md) with the matching emulator revision and exact signed payload. Record the full update separately from the small interruption fixture. A timeout or skipped check remains open. Use a disposable virtual disk, compare both card images before and after, and run the same package through setup, a cold restart and all eight slot round trips. Compare the generated screens and audio to the reference clips before a device trial.

## Local checks

Use a local copy of the six-color DS Hardware pack and an extracted system root. Reference videos, audio clips, ROMs, saves, firmware images and signing material stay outside this repository. Run the following from the repository root with a fresh output directory.

```sh
make -C ui host
python3 tools/folio/preview/alpha13/export.py "$LOCAL_DS_FONT" "$OUT/layers"
python3 tools/folio-theme.py "$HARDWARE_ZIP" "$OUT/themes.zip" --classic-art "$OUT/layers"
python3 -m zipfile -e "$OUT/themes.zip" "$OUT/themes"
c++ -std=c++17 -O2 tools/folio/test-home.cpp -o /tmp/folio-test-home
/tmp/folio-test-home
python3 tools/folio/test-launcher.py ui/banana-ui "$ROOTFS" "$OUT/themes/folio-blue.json"
python3 tools/folio/test-game-options.py ui/banana-ui
python3 tools/folio/test-card-scans.py ui/banana-scrape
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

Use the pinned private Alpha 1.2.1 directory with its original `alpha.img`. Supply a clean staging directory containing the generated `themes` folder and ARM64 binaries under `bin` named `banana-ui`, `banana-scrape`, `bananads`, `libsuperdrastic.so`, `libsuperdrastic-vm.so`, `folio-manager` and `folio-unpack`. Keep signing material outside the repository. The builder requires Python cryptography, mtools, gzip and SquashFS tools with zstd and pseudo-file support. Use an empty output directory.

```sh
curl -fL https://codeload.github.com/misantronic/RAOfflineProxy/tar.gz/v3.3.0-alpha1 -o "$STAGE/raofflineproxy-3.3.0-alpha1.tar.gz"
python3 tools/folio/hall_package.py "$STAGE/raofflineproxy-3.3.0-alpha1.tar.gz" ui/banana-ui
python3 tools/folio/classic-image.py "$BASE" "$STAGE" "$DIST" "$KEY"
python3 tools/folio/test-update.py "$STAGE" "$DIST"/banana-rgds-plus-*.update.tar
```

The image builder checks the base digest, extracts the board boot files, installs the new launcher and themes, and compares all replaced files after compression. It verifies the decompressed download against the expected root and unchanged regions. The separate update TAR is signed. Test 1 passed full-size package verification, a loopback download and file-backed tests of rejection, installation, confirmation and rollback. No public OTA release was made.

For first hardware testing use a spare TF1 and leave TF2 out. Windows format prompts must be declined. Retain both original cards and a verified backup. Complete setup, shut down, restart and use a disposable game before considering a migration. An updated existing data partition may retain older user themes, so this build targets a clean TF1.


## Classic session controls and Year in Review

Regenerate the Classic theme pack and rebuild both emulators, the SuperDrastic VM variant and the launcher together. The generated pack opts in through its Home input map. A previous pack retains its existing emulator controls.

* Tap F during play. After a 225 ms double-tap window, the emulator writes its own resume state and exits to Game Switcher. Tap F twice to go directly to the previous available session. With only one session the browser opens. Hold F for half a second and release to open the emulator menu. F with Start, Select or volume keeps its existing job.
* From Play Time use X to open the same history. Use Left and Right or the arrows to browse. A, F or the lower preview resumes the selected session through the existing parental, sync and save checks. B goes back. X hides a session without deleting any save. Y toggles full-screen previews. Select toggles the emulator label and title playtime.
* The twelve-entry list in folio-switch.tsv stores successful resume references. Each entry has a library key, emulator and size/mtime fingerprints. Only visible games with a unique state filename and matching files are eligible. The emulator can reject a corrupt state even if its size and timestamp match. No sessions are held in RAM. In-game saves, Quick Resume and the eight manual slots remain separate.
* SuperDrastic uses the existing 120-present startup guard. To test a shorter delay, compile resume.c with -DFOLIO_TEST_RESUME_FRAME=30 on a disposable developer build. Compare 30 and 120 across cold and warm launches, checking both the logged state open and the actual restored screen and inputs. An open by itself does not prove a successful restore. Verify both emulators with disposable progress before trying a valued save.
* On Home page two tap the right arrow or move right from Play Calendar. The upper tile on page three opens Year in Review. Left and Right browse panels, X toggles month and year, L and R change the period and B goes back. The middle tiles open Music and Sound Studio. The bottom tile opens Achievement Hall.
* folio-review.tsv records session seconds on the local end date and manual Game Tracker transitions to Cleared. Multiple clears count once per title per period. Top game share is a fraction of recorded playtime. Previous periods show recorded totals over the whole previous calendar period. Earlier undated totals stay in Play Time. Removed or restricted games are excluded.


## Achievement Hall

Sign in during setup or in Folio Settings → Device → System → RetroAchievements account.
Signing in enables automatic caching. While connected, leave the launcher open with TF2 inserted.
Open page three and select Achievement Hall. Choose a game by touch or with A. Up and Down browse
badges, Left and Right turn pages, X cycles the filters, and B goes back. The Hall reuses local
cartridge and badge art with DS-style fallback icons.

The RG DS Plus package pins [RAOfflineProxy](https://github.com/misantronic/RAOfflineProxy/releases/tag/v3.3.0-alpha1).
The service uses a private Unix socket. With an account configured it sends DS game hashes to
RetroAchievements for the visible library on both cards. The launcher hashes NDS, DSi and ZIP
files locally. Unsupported formats, unknown hashes and missing sets cannot earn offline awards.
The worker pauses bulk caching during gameplay and respects the proxy's persistent request budget.
A successful online login and a cached set are required before offline play.

BananaDS and SuperDrastic evaluate their own Softcore triggers. Pending awards survive restarts
in the proxy database on TF1. Reconnect with the same account for automatic retries. Each queued
unlock is subject to server acceptance. Keep /data/folio-ra private and back it up with TF1
before reflashing. It contains account tokens and pending awards. Never attach it to a bug report.

For a hardware check, cache a supported game, disconnect Wi-Fi, restart, and earn a new achievement.
Check Pending, reboot offline again, then reconnect and compare the Hall with your online profile.
Repeat with the other emulator using a different badge. Check that a different account cannot see
the previous account's pending unlocks. Host fixtures never submit awards to the live service.
