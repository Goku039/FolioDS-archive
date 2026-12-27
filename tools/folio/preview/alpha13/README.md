# Folio DS settings preview 1.3.11

Open FolioDS-Settings-HD.html in a modern desktop browser. The page includes all the fonts, sound samples and artwork. It works offline. Refresh the page to clear the demo profile. Enter sample text only.

## Settings and setup

The screen picker lets you inspect individual pages without running first setup. Press S on Home to open settings, R to visit the device groups and L to go back. In a group, L and R change pages. Use Y for more help, A to select or confirm and B to leave a pending choice unchanged. The small square identifies the saved choice. The blue corners follow the cursor. The touch display opens from the center as you change pages. The preview respects the browser’s reduced motion preference for this effect.

First setup has a language screen, five DS profile steps and five device steps. In the device steps, use the small Skip button or Start to continue without configuring a service. Review shows the profile and service selections together. All credentials, game saves, time changes and service calls in this HTML are simulated.

## First visit

- Click **First setup** to hear the startup chime and configure the profile. Choose English and confirm. Type a sample nickname. Use Enter to save it. Choose a color, date, time and birthday. Continue through Wi-Fi, time zone, RetroAchievements and box art. Start skips the current device step. The review uses your existing language and DS name. Choose Finish, confirm the restart, then tap the lower screen.
- Click **Startup** to play the ordinary boot sequence at any time.
- Use the arrows and Enter or the lower touchscreen. Escape goes back. The handheld's B button erases the last character while typing. **S** opens Settings from Home. **M** opens a simulated game menu.
- In Settings, choose the blue clock, then the small clock to its right. Change a value and cancel or confirm. Under the green icon you can edit the profile. On the gold target page, tap three targets, test the corners, then confirm.
- **Original DS** shows the cartridge arrangement, a local drawing demonstration and a simulated wireless search. **Folio layout** shows the DS library, Favorites, Recent and Resume. On either layout, B or Escape leaves Settings for Home. First setup keeps its restart prompt.
- **Sound effects** lists 13 samples. The sound button cycles through normal, quiet and muted playback.

## Game Library

On Original DS, tap **Game Library** below PictoChat and Download Play, or press Down twice and A from the top tile. The top tile keeps the last game available. The slot uses the space reserved for a Game Pak in the original firmware. The upper screen shows a simulated DS card with a printed label. The lower screen shows one game at a time in Nintendo DS BIOS Regular. Its icon, title, banner credit, game code and emulator update with the highlighted cartridge.

- Use the D-pad, on-screen arrows, scroll wheel or a swipe to move the upper carousel. Tap the game details or press A to insert its card and enter a sample pause menu. B returns to the library and ejects the card. The animation follows the system’s reduced motion preference.
- Use L and R or touch the tabs for All games, Favorites and Recent. Press Y to toggle the yellow pixel star on the top-right corner of the cartridge. X opens game options. Use SELECT or the magnifying glass to search. B exits to Home.
- Under **Try your games & artwork**, select your own uncompressed .nds files. The preview reads a 512-byte header and, when available, 576 bytes of banner and palette data for a static 32 × 32 icon plus the 256-byte English title block. Search and file matching use the filename, which also serves as a fallback when banner text is missing. It skips repeated local file stems and distinguishes titles that match demo entries with a local suffix. Five illustrated examples remain available.
- Select matching artwork together with the games or afterwards. For example, choose Race.nds with Race.png. PNG, JPEG and WebP files up to 16 MiB each are supported. Wide labels work best. Art is scaled to fit. Without an image the card uses the banner icon and title, with a generic DS icon for unreadable banners. No online artwork lookup is performed.
- Refresh or Reset to clear the imported list and sample data. Nothing is written to your game or save files. This walkthrough does not run the game. The save slots on imported cards are empty examples in memory.

The card movement was inspired by the [Slot homepage demo](https://slot-cfw.fyi/). The five sample labels and card graphics are drawn in this project. No Slot footage or game art is embedded.

## Cartridge options

Select a game, press **X** and use **L** and **R** to turn pages. Use the D-pad or tap a tile, then choose **A** to accept or **B** to cancel. The check mark in Emulator shows the committed choice.

1. **This game** holds Emulator, Shader, 3D resolution, Microphone, Performance and Favorite. Try Shader, turn to page two and select LCD grid + colours. The upper screen compares sample artwork with an approximation of the effect. The actual launcher applies shaders only in games. The browser lists 30 bundled choices including None and can list names from .frag files without reading or executing their contents. Some filters look alike in the illustration.
2. **Library** holds the displayed name, sort title, art for each screen, local art search and a guide. Try Race.nds with Race.png, Race.igdb.png and Race.txt. Provider suffixes include .libretro, .twilightboxart and .igdb. The guide reads the first 128 KiB of a matching .txt or .md file as plain text.
3. **Extras** includes the per-game Companion switch. Reset overrides clears this game's gameplay choices. The achievement list, Save Manager, sync and removal flow are demonstrations. No game, save or account is changed.

## Game companion

Click **Companion** in the sidebar to start with Star Orchard. Tap the small DS and star icon in the top-right corner of the lower screen, then tap Status, Guide or Sketch. Click or drag inside the sketch pad. Try Clear, then Undo. Tap Game to return to the game view, then tap the top-right icon to reopen the overlay. Escape twice returns to the library. The preview also maps L and R to tabs. On the handheld, use touch so the physical buttons remain with the game.

To use the normal path, select a cartridge and launch with A. All games is the default. Press X on a cartridge and R twice for its Companion override. Tap the DS and star icon on the lower screen. Open the Anbernic menu with M. The offline browser uses sample values and artwork. A local game will never be executed. The native Pokémon pages require the actual emulator and supported game.

**SuperDrastic** offers Threaded 3D and renders at most 2×. **BananaDS** offers timing and emulated DS CPU speed, with experimental 3× and 4× rendering. The 4× prompt starts on Cancel. A higher setting can cost speed and battery life. The default is to follow Settings.

## Per-game emulator

Highlight a cartridge in Game Library. Press **X** or tap **Options**, then choose **Emulator**. The top screen shows the game and current emulator. The check mark indicates the saved choice. Move the brackets with the D-pad or tap one of the three options. Press **A** to confirm right away or **B** to cancel the pending change.

- **As in Settings** follows the current Nintendo DS default, including later changes. Select this to clear an override.
- **SuperDrastic** or **BananaDS** pins the selected game to that emulator. Other titles retain their own choices.
- To change the default, open Settings and press R, then choose Games, Nintendo DS and Emulator.

The game details, preview pause menu, emulator options and eight simulated state slots follow the selected emulator. States are kept separately for each game and emulator. The preview checks the unit code at byte 18 in a selected .nds header. DSi-only titles use BananaDS automatically, while DSi-enhanced titles still allow both choices.

Choices last until Reset or reload in the offline walkthrough. The native BananaOS launcher already reads per-game choices by ROM filename from banana/nds-per-game.conf. It uses the default from banana/settings.conf if no override is present. This HTML does not write either file or start an emulator.

## Home screen, PictoChat and updates

The home screen draws its two wireless tiles, Game Library slot and three footer icons on the DS pixel grid. In PictoChat select a room, then tap or drag within the white drawing area. X clears the canvas and A sends the message to the top screen. Contact, motion, clear and send reuse menu recordings from the supplied clips. Drawing audio is limited by time and distance and follows the sound setting. Messages stay in this tab.

Select **DS Download Play** and then **Check for updates**. If prompted, enable demo Wi-Fi. Select **Download sample** and then **Review installation**. Cancel is selected first. Move down to install the sample and choose **Restart preview** to see the startup sequence. The sample switches from slot A to B in memory. The same demo opens from Device under Updates. **Packages on TF1** skips the download, and **Search for a game** shows a local simulation. Neither contacts a server, scans a card or verifies a real package.

## Two settings pages

Open Settings and press R to slide from DS to Folio. Press L to go back. Both hints in the top strip respond to touch. Left and right on the D-pad only move the selection. Each page remembers its selected icon when switching. B returns from either main page to Home and backs out one level in submenus.

Folio uses violet, orange, teal and slate. The original four DS colours remain on the first page. The key badges use a shared pixel grid in menus, the library, setup, save screens and the pause overlay.

| Group | Settings |
| --- | --- |
| Games | Nintendo DS defaults, SuperDrastic, BananaDS, DS button assignments and Other systems |
| Display & audio | Screens, sound, theme and artwork |
| Connections | Wi-Fi, Bluetooth, sample access points, file sharing and home server |
| Device | System, sleep and power, Save Manager, recovery, updates and power actions |

Use the D-pad to move, A to open a setting, or tap the setting. Select a value, then press A to keep it or B to cancel. For brightness and volume use the up and down arrows. Y shows more information on option pages. L and R turn pages. Both routes to any given setting use the same temporary data.

This preview uses the existing Folio settings export based on BananaOS 0.8.1. The grouping, additional symbols and controls are Folio designs. The OS itself has no new native screens in this package.

## Scope

This browser walkthrough uses temporary data. It only reads files you select in the browser. It never scans either card or accesses accounts or wireless services. The sample game opens its menu. No emulator executes. The interface remains in English. Time zones use the browser’s representative city rules at selection time. Sample labels are included from the first launch. The artwork lookup in Setup is illustrative. Returning to First setup during the device steps resumes the step in this tab. Reset clears the profile. No network or account credentials are needed. Alarm, calibration, GBA screen selection, shutdown, installation and recovery are simulations. The test does not validate battery use, gameplay, real saves or reliability on the RG DS Plus.

The older two-screen startup used 57 frames sampled at 20 frames per second from the supplied Initial Boot Set Up and Quick Menu video, starting at 57.1 seconds. The HD renderer uses separate paths for the lettering, moving display outlines and seal, and draws the warning, prompts and settings icons on 1024 × 768 canvases. Other pages still use some Folio theme images and menu captures. Timing, typography and additional pages are approximations. Sound timings in timings.json give the recording index, extraction window origin, source start and end in seconds and target peak level. Sources in order are the 2004 startup clip, Initial Boot Set Up and Quick Menu, Evolution of Nintendo System Settings, and Evolution of Nintendo DS Menus & Interfaces. The samples include recording artifacts. Some actions share a cue.

The embedded reference assets are for this personal prototype. Review third-party permissions before distribution. The included MIT notice applies to the BananaLinux code.

## Credits

Folio DS is based on BananaLinux. The MIT copyright and permission notices are included in the standalone file and in LICENSE. See THIRD_PARTY.md for upstream component notices. These do not grant distribution rights for Nintendo recordings, logos, fonts or other third-party assets included for private reference.

## Handheld launcher changes

FolioDS-Companion.patch is a cumulative native patch for the clean FolioDS base at 6bb5256e. Apply once there using `git apply FolioDS-Companion.patch`. If the previous per-game patch is already applied, use a fresh checkout of that base. See FOLIO-COMPANION.md for supported features, source references and tests. Native.png shows the native panel with a simulated game profile. Native-Standard.png shows the general fallback.

The browser groups some options differently. The native grid includes distinct threading, timing and CPU tiles and uses the launcher's existing artwork and save services. The native shader selector describes each effect in text. This source package contains no flashable image.

## Developer workflow

In the extracted source package, rebuild from the existing HTML with Python 3.

    python tools/folio/preview/alpha13/build.py FolioDS-Alpha-1.3.10.html revised.html

With Playwright for Python and Chromium installed, run the offline checks.

    python tools/folio/preview/alpha13/test.py revised.html

Pass an existing directory as a second argument to save screenshots.

### Classic HD

To keep the Alpha 1.3.3 menu structure including the inactive GBA slot, use the original offline HTML as input. The script removes the embedded startup frames and reference crops and preserves the existing audio.

    python tools/folio/preview/alpha13/restore.py FolioDS-Alpha-1.3.3.html FolioDS-Classic-HD.html

To build the optional native layers, use a local copy of the BIOS typeface from the theme. The exporter only loads the drawing functions in this repository. It requires Python Playwright and Chromium. Run from the repository root.

    python tools/folio/preview/alpha13/export.py Nintendo-DS-BIOS.ttf layers
    python tools/folio-theme.py hardware.zip classic.zip --classic-art layers
    python -m zipfile -e classic.zip themes
    python tools/folio/test-launcher.py ui/banana-ui /path/to/rootfs themes/folio-blue.json

Keep the shared classic directory next to the theme JSON files. The launcher falls back to the earlier graphics for themes without these layers. The first setup screen uses the translations installed on the card with six choices per page. First-time setup is available again through Device → System. The native launcher retains Game Library, the device clock, real settings actions and the offline boot timeout. The HTML alone does not replace the launcher.

Keep source recordings, extracted media and generated personal themes outside the public repository.


### Native settings behavior

With the classic layers installed, the launcher uses the native item table for each settings grid. Choice changes stay pending until A. A committed choice uses the existing settings handler, including its parental controls, heat warnings and persistence. A separate touch selects a previously unselected action or service. Dedicated screens such as the keyboard, network scanner, file manager and recovery tools retain their own controls. They share the DS styling where they use the common panel renderer.

The wizard resumes from the saved step name and accepts the earlier setup marker. A device confirmation of an edited date or time sets the local system clock. Start skips the step. A later network clock sync can replace a manual time. The headless launcher never sets the host clock. The native Finish action opens the menu. The browser simulates a restart.

Run the launcher tests with disposable fixture paths as above. The tests cover draft cancellation, language touch, page movement, clock controls, setup completion and returning home. A device test is still required for frame pacing, clock persistence, translations, network authentication and actual writes.

### Classic device tools

Build the offline walkthrough from the local Alpha 1.3.3 HTML with `build.py`, then run `test.py` against the resulting HTML. Use Browse all menus to open Wi-Fi networks, File manager or Recovery. Choose the first locked network to try masked typing with a made-up password. Tap a row to highlight it, then tap it again to open it. Press X in a folder for file actions.

The browser uses in-memory examples. Its scanner, card operations and recovery actions do not affect a device. The launcher uses the existing Wi-Fi service, card browser and Folio manager. Both interfaces draw the companion shortcut from the same pixel grid in `ui/src/nds/folio_icon.inc`.
