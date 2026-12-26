# Folio DS for the Anbernic RG DS Plus

This branch adds an opt-in DS launcher to BananaOS and includes the v0.8.1 release fixes. It is a development build. See [Alpha 1 installation and recovery](FOLIO-ALPHA1.md) for the private RG DS Plus test image. The Alpha updater requires signed Folio DS packages. The upstream download links elsewhere in this repository still refer to BananaOS.

## Try the launcher on a computer

Install a C++17 compiler, Make, pkg-config, FreeType, libdrm and zlib development headers, Python 3 and ImageMagick. From the repository root, run

```sh
make -C ui host
python3 ui/tests/folio.py
demo=$(mktemp -d)
sh ui/tests/fixture.sh "$demo/library"
ui/banana-ui --headless "$demo/folio-" --size 1024x768 \
  --assets ui/assets/rnds --banana ui/assets/banana \
  --systems system/rootfs/etc/banana/systems.conf \
  --roms "$demo/library/roms" --data "$demo/library/data" \
  --theme system/rootfs/usr/share/banana/themes/folio-ds.json \
  --script 'wait 600; shot home; press y; wait 600; shot library'
echo "$demo"
```

Open the top and bottom PNGs for each view in the printed directory. The sample library contains synthetic data. The headless test checks menu behavior and game launch requests. It does not run emulators.

## How it works

On a build from this branch, choose **Settings → Look & sound → Theme → Folio DS**. Switch to another theme to restore the multi-system menu. Other systems and apps stay installed. The standard settings, emulator configuration, Wi-Fi and save paths remain in place.

| Control | Home | Library |
| --- | --- | --- |
| D-pad | Move between the four panels | Up and down select a game, left and right jump six entries |
| A | Open the selected panel | Launch |
| B | Stay home | Back |
| X | Open the last game | Game options when allowed |
| Y | Open the DS library | Toggle favorite |
| L / R | Favorites / Recent | Previous / next initial |
| START / SELECT | Settings / Search | Settings / Search |

Tap **Nintendo DS** at the top for the library or **Resume** at the bottom for the last game. The footer opens search, settings and recent games. The front-facing DS and purple GBA are the 32-pixel sprites from BananaOS before commit `4339e9da`. Folio keeps these and the associated interface sprites in its own theme directory. Other themes keep their existing icon sets.
Tap a game to select it and tap the selection to launch. The card panel uses the most recently played DS title. With no play history it opens the library. Resuming a saved session depends on the emulator's Quick resume setting. Favorites and Recent occupy the two middle positions. PictoChat and Download Play are outside this build.

The launcher reads the existing DS nickname, game icons, artwork, play statistics and local time. A theme opts into DS shelves with `"folioDS": true`. Search, favorites and recent games operate on those shelves. The calendar uses numeric `rtc.year`, `rtc.month` and `rtc.day` fields independent of the display date format. The clock has `rtc.hour`, `rtc.minute` and `rtc.second`. Reading seconds schedules a redraw on the next tick. The theme also has `dsOwner`, `folioFocus` and the named shelf fields `nds.*`, `favorites.*` and `recent.*`.

## Settings and startup

Press **Start** or tap **Settings**. The lower panel keeps the six BananaOS groups. Select a tile to read the description above, then tap it again or press **A** to open it. In lists, use the D-pad to choose a row and change values. **L** and **R** move a page at a time. **B** goes back. **Y** opens the power options from the grid.

The Folio presentation covers the group picker and standard lists. Specialized screens such as the keyboard, Wi-Fi picker, updates, setup and in-game panel retain their existing controls and layouts. The launcher does not change emulator defaults or apply shaders to the system UI.

**Look & sound → Boot animation** controls the startup screen. With Folio selected, the upper display shows the wordmark and the lower one shows a safety reminder. After the library is ready, tap the lower screen or press **A** or **Start**. The prompt continues automatically after 2.4 seconds. First-run setup skips that wait. **Look & sound → Sound → Menu sounds** controls volume for navigation and startup cues.

To capture these screens, use the headless command above with this script argument.

```sh
--script 'splash boot 970; press start; shot groups; press a; shot ds; press up; press a; shot emulators'
```

## Optional local theme packs

The included theme works on its own. Owners of the DS Hardware pack can also combine its clock, original home panels, focus corners, fonts and launch sequence with the four Folio shortcuts. The side arrows focus Favorites and Recent. Press A to open the selection. The converter expects one or six colors with root files named like `DS Blue Hardware.json` and matching asset directories. Supply a new output filename.

```sh
python3 tools/folio-theme.py DS-Original-Hardware-All-6.zip Folio-colors.zip
```

The converter uses the supplied logo, screen layers and typeface. To use the four interface cues from a local DSi Dark Blue pack, append `--sounds dsi-dark-blue.zip`. The launch cue plays at startup. To substitute your own 16-bit PCM WAV, append `--boot-sound my-startup.wav`. A theme can set `sounds.boot` to `"off"` or a relative WAV file. Without a custom cue, Folio uses the menu's ready sound.

Extract the ZIP into `banana/themes/` on the data card of a Folio development build. Keep each JSON file beside its matching asset directory, then select the colour in the theme picker. The ZIP contains theme assets only.

These layouts require the launcher changes on this branch. Stock BananaOS and the upstream web editor lack the Folio actions and clock fields. Keep third-party packs local unless redistribution is permitted.

## Stability checks

Run `python3 ui/tests/folio.py` with the headless binary. This covers the two-screen launcher, both emulator submenus, touch and button navigation, empty cards, favorites, read errors and failed writes. The test also runs under `make test`. Run `python3 -I system/tests/gpt-test.py` to check the v0.8.1 partition layout on test images. Installing an OTA update does not rewrite an older card’s partition table.

## Before releasing firmware

Test theme switching, empty and populated cards, touch alignment, both DS emulators, saves, lid sleep, power reporting, network access and rollback on an RG DS Plus. Configure and test a separate update channel before distributing images.

## SuperDrastic stability work

The SuperDrastic package patch targets the source revision in `buildroot/package/superdrastic/superdrastic.mk`. Rebuild the package from a clean source directory after adding or changing the patch. Run the host regressions with a C compiler, zlib headers and a clone containing the pinned commit.

```sh
sh tools/tests/folio-superdrastic.sh /path/to/SuperDrastic
```

* When a game has received a lid close, compare the emulated hinge with the Linux switch. Release the hinge on a confirmed open even if its input event went missing during sleep. A failed query leaves the hinge alone.
* Check the DSS header and compressed stream before a menu load or quick resume. This assumes the same DSS format as the thumbnail reader. Older formats and streams exceeding the 64 MiB input or output limits may be rejected. The check cannot establish game compatibility or prove that DraStic restored a state.
* Count a successful read open instead of a file lookup. A failed open alone cannot consume the resume file. Serialize automatic resume and quit saves, abort a load if its undo backup fails and check cross-filesystem copies before replacing the destination.

These changes apply to SuperDrastic. Direct emulator hotkeys bypass the menu preflight. A real sleep cycle, a long session on battery and charging, an in-game save, undo and quick resume all need RG DS Plus testing. Use disposable saves. Record whether the game, the in-game menu or the whole device stops responding. Collect `banana/logs/sleep.log` and relevant files under `banana/logs/superdrastic/` after a clean shutdown if available.
