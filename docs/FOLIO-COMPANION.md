# Optional Pokémon companion

The RG DS Plus launcher starts with the DS companion off. To enable it, open
**Settings → Folio → Games → Nintendo DS → Pokémon companion** and select
**On**. In a supported game, tap the top-right icon on the lower screen.
Select **Off** to hide it on subsequent launches.

BananaDS and SuperDrastic share the same check. The reader recognises supported
editions of Diamond, Pearl, Platinum, HeartGold, SoulSilver, Black, White,
Black 2 and White 2. The existing HeartGold and SoulSilver variant check
also remains. Support depends on the game's data and language. A read error
never opens a generic guide.

An explicit Pokémon-only choice (`nds_companion = on`) survives an upgrade.
Old all-games and debug modes revert to off. Old per-game Companion choices
no longer take effect. The launcher leaves personal files and saves alone.
The U1 menu can still read your own text guide beside a game.

## Archived generic Companion

The [last tree with the generic Companion](https://github.com/Goku039/FolioDS/tree/archive/generic-companion)
preserves the code and build instructions. The host fixtures and catalogue
remain available for development. The launcher and RG DS Plus images no
longer include the generic DS reader or its catalogue.

The following historical notes cover earlier builds only.

For developer-only memory discovery and replay tests, see [Offline progress lab](FOLIO-PROGRESS-LAB.md).

## Longer guides after Test 13

Choose **Guide**. As in the Pokémon Companion, **Next** gives the objective and **Along the way** shows the steps. **Previous** and **Next** browse without following changes. Tap **Follow game** to return to the detected page. A manual page is always labeled. If a sample is missing, invalid or from a different revision, the guide stops reporting a live objective. Notes and Sketch remain available. Existing two-page introductions remain as a fallback when no long guide loads.

| Guide | Pages | Automatic selection in source | Other codes with the same English text |
| --- | ---: | --- | --- |
| Mario Kart DS | 100 | AMCE and AMCP revision 0 follow the current course or mission, experimentally | AMCJ, AMCK |
| New Super Mario Bros. | 83 | A2DE revision 0 follows all 80 courses, the map and title screen | A2DP, A2DJ, A2DK |
| Super Mario 64 DS | 117 | ASMP revision 0 follows the seven selected missions for each of 15 courses plus 12 Bowser and character rescue areas | ASME, ASMJ, ASMK |
| Pokémon Mystery Dungeon Explorers of Sky | 77 | C2SE and C2SP revision 0 follow dungeon IDs 1–69 from Beach Cave to Dark Crater Pit | C2SJ |
| The Legend of Zelda Spirit Tracks | 36 | BKIE revision 0 and BKIP revisions 0 and 1 use 31 saved story milestones | Other revisions of these codes can browse |

These are main-route instructions with selected optional paths. They do not track every collectible, secret, side quest, dialogue choice or special episode. Re-entering a dungeon can show the original story advice again. A course, boss room or selected star never proves completion. English instructions may differ from localized labels. Live matching is experimental and has only been tested using synthetic data. Standard gameplay requires no internet, login, third-party activity data or guide downloads.

### Following a route

Scroll below **Along the way** to see **The road**. Tap a row to browse that objective. Where there is a live reader, **In game** marks the detected page and **Follow game** returns to it. Kirby, the longer guides and the two-page opening routes use the same road markers as the Pokémon Companion. Browsing an area or seeing a high course number never awards a check mark.

The upstream [Pokémon logic](https://github.com/Bananalinux/BananaLinux/blob/main/ui/src/nds/logic.cpp) checks badges, party, event flags and trainer wins against authored milestones. Its [Guide page](https://github.com/Bananalinux/BananaLinux/blob/main/ui/src/nds/pages.cpp) filters finished steps and favors the player's current area. Other titles can now use their own event flags for step visibility and check marks. A level ID alone gives location only. Each reader still has to validate the release and interpret its own game data.

### Spirit Tracks checkpoint reader

The **Story** tab shows the slot and route from the in-memory checkpoint. Use the game's save feature to refresh progress. The game may retain the last snapshot until it saves or reloads. Neither emulator adapter opens a save file for the guide. The reader sends read-only CompLink requests for the cartridge header, selected slot, manager state and the location of the game's checkpoint. The next request includes the same fields and the 128 flag bytes inside the previous valid slot. A changed address or slot discards the previous result even if its flags are plausible. The guest address must be aligned and the complete slot must fit within the 4 MiB DS main memory. No native pointer is used. The same release and slot checks run after a rewind.

The [release tables](https://github.com/zeldaret/st/tree/6910ddc9adac34a44d04f5031fe2ecdc8d1efd85/config) provide the Game and SaveManager locations for usa, eur and eur1. The [Game layout](https://github.com/zeldaret/st/blob/6910ddc9adac34a44d04f5031fe2ecdc8d1efd85/include/Game/Game.hpp), [save data definitions and flags](https://github.com/zeldaret/st/tree/6910ddc9adac34a44d04f5031fe2ecdc8d1efd85/include/Save), [slot load](https://github.com/zeldaret/st/blob/6910ddc9adac34a44d04f5031fe2ecdc8d1efd85/src/001_SceneInit/Save/SaveManager_001.cpp) and [checkpoint copy](https://github.com/zeldaret/st/blob/6910ddc9adac34a44d04f5031fe2ecdc8d1efd85/src/017_CourseExec/Save/SaveManager_017.cpp) document this data. No US revision 1 layout was inferred. Actual in-game update timing and flag order still need to be compared against both emulators on hardware.

Two additional flags select **Tower / Two travelers** after first Phantom possession and **Papuchia / Find Carben** after reading Carben's sign. 26 stages have step or completion rules. For example, obtaining the train cannon retires the Aboda instruction. Defeating the Snow Realm Rocktite leaves the sanctuary and duet instruction. Manual browsing shows all three directions. A rewind can restore earlier steps. Unavailable or mismatched data clears the live marks.

### Maintaining route data

Each firmware .walk file starts with the exact cartridge codes, explicit reader revisions and source links. Rows contain a stable key, objective and three original instructions separated by vertical bars. A dash key allows browsing only. Grouped releases share prose only. The existing ASMP-0.steps file also supplies its own browsable pages. Only the corresponding firmware reader can select its pages automatically. Run `python3 tools/folio/walks.py --write` after changing a pack. The command updates both the native index and offline checker. Running without the flag checks those generated files. The image packager includes all the packs independently of which games are on any card.

For a verified event reader, add a line like `# progress Snow map|31|98|10` to the bundled .walk file. The key names the page. The three decimal bit numbers in the reader's event block mark the first task, both initial tasks and the entire objective respectively. Use a dash for an unknown condition. Bits run from 0 to 1023, least significant bit first in each byte. The page key must exist and must have only one rule. The reader passes the corresponding bytes to `Book::observe` in the same sample as its location. Files cannot specify addresses or execute code. A rule alone never selects a live page. Add fixtures covering the correct and incorrect releases, a rewind and any relevant slot transitions.

References for course and dungeon facts include [New Super Mario Bros. and its individual level pages](https://www.mariowiki.com/New_Super_Mario_Bros.), [Super Mario 64 DS missions](https://www.mariowiki.com/Super_Mario_64_DS), the [Sky dungeon list](https://www.serebii.net/dungeonsky/dungeon/), [dungeon identifiers](https://github.com/UsernameFodder/pmdsky-debug/blob/master/headers/types/common/enums.h), the [shared story](https://bulbapedia.bulbagarden.net/wiki/Pok%C3%A9mon_Mystery_Dungeon:_Explorers_of_Time_and_Explorers_of_Darkness), [Spirit Tracks progression](https://zeldacentral.com/games/spirit-tracks/walkthrough/) and [boss tactics](https://zeldacentral.com/games/spirit-tracks/bosses/).

## Guide changes after Test 12a

All games mode now uses the Pokémon Guide renderer for the header, Next panel, Along the way rows, scroll gestures, tabs and Back to game button. Drag inside the guide to read longer directions. Previous and Next change manual pages. Kirby retains its Follow game button, Powers and Chests.

The layout is shared. Story knowledge is specific to each game. Only recognized game states can advance the objective automatically. Manual opening guides are labelled, and the hollow diamond marks reference advice. If no guide matches, the screen identifies the code and revision and explains how to save and return. That screen does not count as walkthrough coverage. See the coverage table below.

## On the handheld

The Test 11 firmware includes every available Folio DS reader, profile, objective rule and guide. Launch any DS game offline. No profile manager, separate file installation, network connection, account or coverage scan is required. Matching is local and automatic. Story tracking is limited to the games and releases listed below. Additional readers ship with future OS versions.

Set **Settings → R → Games → Nintendo DS → Game companion** to **All games**. New installations default to All games. Existing Off and Pokémon only choices are preserved. The earlier On setting remains available as Pokémon only. To change a single game, open its X menu in a Folio theme, turn to Companion and choose On, Off or As in Settings. Selecting Companion alone leaves the emulator unchanged.

Tap the upper-right DS and star icon on the lower panel to open the companion. The game continues to run, and the game still receives its physical buttons. Tap Game to get the lower game screen back. The Anbernic button keeps its usual emulator menu function.

Supported Pokémon games keep the existing party, location, battle and guide experience. Kirby Super Star Ultra has six tabs. Location readers and objective packs add an automatic Guide and move local text to Notes. Games without these features use four general touch tabs.

* **Status** shows cartridge code, time and a sampled frame rate. BananaDS counts emulated frames. SuperDrastic counts SDL frame presentations, estimates display time at 59.8261 presents per second and shows Display FPS. Frame skipping, fast forward and the desktop test environment can change these numbers. The first reading takes about a second. Additional counters need a verified game profile.
* **Record** shows previous sessions, previous play time, last play and the active emulator’s save and resume file modification times. A dash means no matching nonempty regular file or no usable timestamp. The game record uses the launcher’s history and file metadata. It never opens or edits saves. Files with the same basename share the emulator's naming limitations, and writes or syncs do not establish mission progress.
* **Guide** displays built-in guidance. Without a matching walkthrough it offers basic advice about saving and resuming. Existing personal .txt or .md notes beside the game are optional and still readable, up to 128 KiB. Use Previous and Next to change pages.
* **Sketch** keeps a session-only drawing in memory. It survives closing and reopening the overlay. Undo supports 12 actions including clearing. Leaving the game discards the drawing.

These features make no save-file changes. Per-game choices use nds-per-game-companion.conf on the settings card. SuperDrastic stays the default. A RetroAchievements login is unnecessary. The changes require a rebuilt launcher and SuperDrastic library. Existing stock installations cannot use them just by changing themes.

For Pokémon on SuperDrastic use a direct .nds file for testing. DraStic can open ZIPs directly, while the specialized ROM reader looks for an extracted copy in the BananaDS cache. A zipped title can therefore wait for that copy and lack specialist data. Do not change an existing game's file name or save location to test this. The two emulators have independent save states. Pokémon Black has not been verified on SuperDrastic.

## Kirby Super Star Ultra

The [upstream Pokémon session](https://github.com/Bananalinux/BananaLinux/blob/main/ui/src/nds/session.cpp#L37) reads game state. Its [objective rules](https://github.com/Bananalinux/BananaLinux/blob/main/ui/src/nds/logic.cpp#L275-L325) use badges, flags, party and defeated trainer records. The [Guide](https://github.com/Bananalinux/BananaLinux/blob/main/ui/src/nds/pages.cpp#L2360-L2441) selects the first unfinished milestone and prioritizes nearby steps. Kirby has a separate reader. Pokémon rules cannot identify a Kirby save.

Folio recognizes YKWE, YKWP, YKWJ and YKWK, even if the file is renamed. The Guide opens first.

- **Kirby** displays lives, score, mode and ability from the running game when available. The stock libretro DS database identifies regional anchors. No cheat codes run. The [Japanese practice map](https://github.com/slash-naf/KSSU-Practice/blob/99067c3c304f3983cbc963e799f910044322dfb0/src/symbols.h) documents the state block, ability, switch and treasure fields. For revision zero, YKWJ uses the documented state address. The YKWE, YKWP and YKWK state offsets are inferred from their score addresses and marked as test layouts. All stage mappings still need gameplay validation.
- **Guide** has 32 browsable pages. While the companion is visible, play and pause samples can select a page from mode and stage, including after a rewind. Some modes have only mode-level directions. Previous and Next pause following. Tap Follow game to resume. Browse guide indicates no live match. No login, achievement text or network is involved. A stage alone never counts as a clear.
- **Powers** follows changes to a recognized copy ability and supports manual browsing. **Chests** reads 60 treasure flags only during Great Cave play in YKWJ revision zero, with a count cross-check. The guide suggests an uncollected treasure in the area. Other cases use an independent session checklist. Dyna Blade switch hints also require YKWJ revision zero.
- **Notes** reads local text. **Sketch** keeps the session drawing.

Synthetic tests exercise the read path and touch controls at both panel sizes, including conflicting activity text. No retail cartridge playthrough was used. Check a known stage, pause, transition, reload and compare the game and Guide on each emulator before relying on a layout.

The loader tries the matching .txt and then .md beside the game. Next it checks TF1's banana folder and finally the firmware. Within each root it tries the exact CODE-REV.txt before the shared Kirby guide. Blank and binary files are skipped. To use an earlier launcher, copy the guide next to the ROM and match its basename, leaving the ROM and save names unchanged. Relaunch the game after adding the guide.

Reference material includes WiKirby's [mode unlocks](https://wikirby.com/wiki/Kirby_Super_Star_Ultra), [Dyna Blade switches](https://wikirby.com/wiki/Dyna_Blade_(main_game)), [race scoring](https://wikirby.com/wiki/Gourmet_Race), [treasure totals](https://wikirby.com/wiki/The_Great_Cave_Offensive) and [planet abilities](https://wikirby.com/wiki/Milky_Way_Wishes).

## Automatic recognition

The companion opens on first contact with the small DS and star icon in the upper-right corner of the lower game viewport. Lifting the finger after opening it cannot activate a page control. A stylus stroke that starts outside the icon remains a game gesture. The Anbernic button opens the emulator menu. The browser shortcut **Companion** starts on a captured Star Orchard frame. Tap the small icon to try the interaction.

The launcher reads the four-byte game code and revision from the DS header when available. Direct .nds files can supply an English banner title even after a rename. A library title is the fallback. Archives with no readable header can still display the general page. No file selection or per-game setup is needed during play.

| Coverage | What the Status page can show | Evidence |
| --- | --- | --- |
| Nine supported mainline Pokémon releases | Existing specialized party, guide, map and battle pages | Existing BananaDS readers. SuperDrastic retail verification pending |
| Kirby Super Star Ultra, YKWE, YKWP, YKWJ and YKWK revision 0 | See above | Experimental, regional assumptions documented above |
| Super Mario 64 DS, European ASMP revision 0 | Stars, Guide, Notes and Sketch. Three-step directions for 105 selected missions in the 15 main courses and 12 additional Bowser and character rescue areas | Experimental. ARM64 synthetic memory fixtures at both screen sizes |
| Mario Kart DS, AMCE, AMCP, AMCJ and AMCK | Grand Prix cup order, practice and mission directions in Guide | Test 13 has a manual guide. See the development reader below |
| New Super Mario Bros., US A2DE revision 0 | Course tips, stage or map, lives, coins, score and power-up in supported scenes | Experimental. Synthetic data at both screen sizes |
| Explorers of Sky, North American C2SE and European C2SP revision 0 | Active roster names and levels, play time, dungeon and floor tips when available | Experimental. Synthetic data at both screen sizes |
| Other recognized RetroAchievements titles | Unlocked achievement count and any current activity text supplied by the set | Both adapters compiled for ARM64. Simulated progress tested, no live account tested |
| Built-in opening guides (US and European codes below) | Two pages of three steps each, available offline even without a live location | Manual navigation. Synthetic header and touch tests only |
| Other games | Game title, code, timing, history, save activity, offline tips and sketch pad | General fallback. No story, team or location inferred |
| Star Orchard FORC revision 1 | Stars caught, stars remaining and basket position | SuperDrastic running the supplied homebrew in a disposable QEMU session |

The first 23 games below shipped in Test 13. The next 24 are additions after Test 13. All 94 codes were checked against the Nintendo DS serial list in the 2026.11.14 libretro database. Matching uses the full cartridge code across revisions. The fallback routes are two-page manual introductions, with three instructions per page. Only validated game readers can replace them with a live objective. Personal notes take precedence in the general Guide tab.

| Cartridge codes | US title | European title |
| --- | --- | --- |
| YGXE / YGXP | Grand Theft Auto - Chinatown Wars | Same title |
| BGTE / BGTP | Ghost Trick - Phantom Detective | Same title |
| YKGE / YKGP | Kingdom Hearts - 358-2 Days | Same title |
| YLGE / YLGP | LEGO Star Wars - The Complete Saga | Same title |
| ARME / ARMP | Mario & Luigi - Partners in Time | Same title |
| ASCE / ASCP | Sonic Rush | Same title |
| ASTE / ASTP | Star Wars - Episode III - Revenge of the Sith | Same title |
| YFEE / YFEP | Fire Emblem - Shadow Dragon | Same title |
| ASME / ASMP | Super Mario 64 DS | Same title |
| A2DE / A2DP | New Super Mario Bros. | Same title |
| C2SE / C2SP | Pokemon Mystery Dungeon - Explorers of Sky | Same title |
| AZEE / AZEP | Legend of Zelda, The - Phantom Hourglass | Same title |
| BKIE / BKIP | Legend of Zelda, The - Spirit Tracks | Same title |
| ADME / ADMP | Animal Crossing - Wild World | Same title |
| YQUE / YQUP | Chrono Trigger | Same title |
| AGYE / AGYP | Phoenix Wright - Ace Attorney | Same title |
| A5FE / A5FP | Professor Layton and the Curious Village | Same title |
| A8TE / A8TP | Mario Party DS | Same title |
| BWBE / BWBP | Plants vs. Zombies | Same title |
| CLJE / CLJP | Mario & Luigi - Bowser's Inside Story | Same title |
| AKWE / AKWP | Kirby - Squeak Squad | Kirby - Mouse Attack |
| AYWE / AYWP | Yoshi's Island DS | Same title |
| ASPE / ASPP | Super Princess Peach | Same title |
| ATRE / ATRP | Tetris DS | Same title |
| AZWE / AZWP | WarioWare - Touched! | Same title |
| YLZE / YLZP | Rhythm Heaven | Rhythm Paradise |
| AOSE / AOSP | Elite Beat Agents | Same title |
| AWRE / AWRP | Advance Wars - Dual Strike | Same title |
| AMHE / AMHP | Metroid Prime - Hunters | Same title |
| ATKE / ATKP | Kirby - Canvas Curse | Kirby - Power Paintbrush |
| AMQE / AMQP | Mario vs. Donkey Kong 2 - March of the Minis | Same title |
| A3YE / A3YP | Sonic Rush Adventure | Same title |
| AWLE / AWLP | World Ends with You, The | Same title |
| BSLE / BSLP | Scribblenauts | Same title |
| A2GE / A2GP | Phoenix Wright - Ace Attorney - Justice for All | Same title |
| YG3E / YG3P | Phoenix Wright - Ace Attorney - Trials and Tribulations | Same title |
| AGCE / AGCP | Apollo Justice - Ace Attorney | Same title |
| C32E / C32P | Ace Attorney Investigations - Miles Edgeworth | Same title |
| YLTE / YLTP | Professor Layton and the Diabolical Box | Professor Layton and Pandora's Box |
| C3JE / C3JP | Professor Layton and the Unwound Future | Professor Layton and the Lost Future |
| AWIE / AWIP | Hotel Dusk - Room 215 | Same title |
| ACVE / ACVP | Castlevania - Dawn of Sorrow | Same title |
| ACBE / ACBP | Castlevania - Portrait of Ruin | Same title |
| YR9E / YR9P | Castlevania - Order of Ecclesia | Same title |
| ARGE / ARGP | Pokemon Ranger | Same title |
| AKYE / AKYP | Etrian Odyssey | Same title |
| YDQE / YDQP | Dragon Quest IX - Sentinels of the Starry Skies | Same title |

Only the generic Status fallback can show an existing RetroAchievements session. No guide uses it. If enabled and connected already, the adapters reuse the emulator's current session. They do not turn the service on or create a second login. Its activity text can describe an area, mission or score, depending on the set. Achievement counts measure unlocks for the account. They do not establish the current save's completion. No game saves are uploaded by this companion. The browser uses only examples.

### Mario Kart DS

The Guide matches four [documented cartridge codes](https://github.com/DS-Homebrew/nds-bootstrap/blob/388fda5b0214089dc821b2712929111c9a3e7d78/retail/preLoadSettings/Title%20list.txt) offline. The original AMC.txt has short cup notes. The development Guide has a shared English walkthrough for 32 courses and 63 missions including bosses. Five manual pages cover progression, practice and mission unlocks. Objectives and time limits were checked against the [course and mission tables](https://www.mariowiki.com/Mario_Kart_DS).

The [US and European symbol maps](https://github.com/RonyxDumb/mkds/tree/4837cbcc00cb30b9efc6c3ba003478f00b2124e9/config) locate gSceneNumbers and gRaceSetup. See [scene handling](https://github.com/RonyxDumb/mkds/blob/4837cbcc00cb30b9efc6c3ba003478f00b2124e9/src/Main/Scene/run_scenes.c), [race fields](https://github.com/RonyxDumb/mkds/blob/4837cbcc00cb30b9efc6c3ba003478f00b2124e9/include/Main/Race/race_setup_block.h) and an [independent European reference](https://github.com/XorTroll/mkds-re/tree/4124540cfc0526f4febed62fe3227518f0f64f47/re-export). Only the active race scene with normal race kind qualifies. GP, Time Trials and VS use the internal course ID. Mission mode uses one-based row and column with column nine for a boss. Opening scenes, demos, replays, award scenes and unsupported modes clear the live match.

The Race tab identifies the event. The Guide follows it until the player browses away. Trophy ownership, collected coins, time remaining, ranks and mission completion are unknown. Revision-zero layouts are experimental and have synthetic coverage only. Check them with independent gameplay observations before relying on them.

### Super Mario 64 DS

The firmware pack uses the [European cartridge identifier](https://github.com/Gota7/SM64DSe-Ultimate/blob/069442d74ad9004224ed8e0b9a976a41a469539d/src/core/NitroROM.cs), the [European reference](https://github.com/pants64DS/SM64DS-ASM-Reference), and the SM64DS Programming Interface [symbols](https://github.com/pants64DS/SM64DS-PI/blob/d7fcd195cbd24fd18f6cbd29ba2ff9860e91232e/symbols9.x), [field definitions](https://github.com/pants64DS/SM64DS-PI/blob/d7fcd195cbd24fd18f6cbd29ba2ff9860e91232e/include/SM64DS_PI.h) and [level IDs](https://github.com/pants64DS/SM64DS-PI/blob/d7fcd195cbd24fd18f6cbd29ba2ff9860e91232e/include/Lists/LevelList.h). ASMP-0 reads LEVEL_ID, STAR_ID and NUM_LIVES as individual bytes. Selecting a different mission changes the directions. Bowser and character rescue stages use the level alone. Unsupported combinations clear the objective. Notes explain how to start as Yoshi and find Mario. The selected mission can persist in memory during transitions and does not establish completion or the total collected. Retail RAM and mission numbering still need validation. No addresses are extrapolated to other regions.

### Adding coverage

The same ui/src/nds/title_status.h area readers work through both emulators. Each declares a bounded set of main RAM ranges, sampled together at most four times per second while the companion is visible. The game code and revision in the emulated header must agree with the selected reader. Invalid, missing and mismatched replies fall back. A code and revision cannot uniquely identify a modified ROM. The roster pointer is checked against the expected table and is never followed. Levels are roster snapshots, usually updated at floor entry. Names outside printable ASCII use a member number. Dungeons after the first 69 are identified by number. This version does not infer completed missions or parse save files.

Developers can open [the optional local coverage checker](../tools/folio/companion-coverage.html) in a current browser. Choose a DS library folder and save the CSV. It groups cartridge codes and revisions without paths, titles, ROM data or saves. Cartridge codes can still identify games. It checks for built-in readers, skips multi-game ZIPs and 7z archives, and cannot validate gameplay. Group related games by engine and prioritize the regional releases people play. Test each revision independently. Use an existing fixed counter profile for simple values. For structured data, add a plan, decoder and representative snapshots to ui/tests/folio-companion.cpp. Check transitions, loading a state and changing areas against the actual game before calling that reader verified. An installed counter profile takes precedence over the experimental reader. A matching CODE-REV.txt in the same folder as the profiles can provide a guide across filenames. A guide beside the game wins.

Memory map references include [the US stage declarations](https://github.com/MammaMiaTeam/NSMB-Code-Reference/blob/f0d558928cc0ba879c0f7f822251788773e89254/include/nsmb/game/game.hpp), [the symbol table](https://github.com/MammaMiaTeam/NSMB-Code-Reference/blob/f0d558928cc0ba879c0f7f822251788773e89254/symbols9.x), [Explorers RAM](https://github.com/UsernameFodder/pmdsky-debug/blob/master/symbols/ram.yml), [roster structure](https://github.com/UsernameFodder/pmdsky-debug/blob/master/headers/types/common/common.h) and [dungeon structure](https://github.com/UsernameFodder/pmdsky-debug/blob/master/headers/types/dungeon_mode/dungeon.h).

### Checking batches of guides

Run `c++ -std=c++17 -Iui/src tools/folio/test-guide-catalog.cpp -o /tmp/guide-check && /tmp/guide-check` from the repository root. The source workflow also runs this test. All data comes from the firmware tree. Keep opening instructions in `starter_guide.h` separate from live directions. Share prose between verified regional releases and check the actual code and revision before attaching memory fields.

For every new `.steps` file, add rows to `tools/folio/guide-cases.tsv`. The tab-separated columns are the exact CODE-REV, decimal values in profile order separated by commas, and the expected heading. Include an unknown state with a dash as the heading. Exercise transitions in both directions. The test checks field bounds and evaluates the production matcher over all combinations of referenced counters up to one million combinations per pack. Larger domains need a dedicated test. It rejects shadowed rules and missing profiles. These synthetic inputs establish which instructions appear for given fields. Verifying the field addresses and the accuracy of the instructions still requires title-specific evidence.

## Source map and scope

The FolioDS base is 6bb5256e. The BananaLinux upstream snapshot inspected was 644f9793. The build pins the BananaDS sources at b735f96 and SuperDrastic at 38ddea8 in the Bananalinux/SuperDrastic repository.

* ui/src/main.cpp chooses the overlay at launch. ui/src/nds/model.cpp recognizes nine Pokémon game families and specific cartridge language codes. ui/src/nds/rom.cpp and guide.cpp load game resources. ui/src/nds/ram.cpp, session.cpp and logic.cpp provide the live data and advice for those supported games. A failed ROM decode falls back to the general page in All games mode.
* ui/src/nds/overlay.cpp and bananads/src/compoverlay.cpp exchange pixels and touches. BananaDS uses bananads/src/companion.cpp and frontend_kms.cpp to publish frame counts and answer read requests through CompLink. A game definition for a different platform cannot supply these DS fields.
* buildroot/package/superdrastic/0003-folio-companion.patch and folio_companion.c add a presenter to the pinned SuperDrastic build. Only an enabled launcher session provides the overlay. The adapter uses read-only views of DraStic's emulated main RAM and DTCM through its existing memory file. It serves requested ranges via bcomp, copies new page frames to the lower menu buffer, and leaves the upper game display running. It yields to the emulator menu. The core game binary, shader selection and save paths are unchanged.
* ui/src/nds/game_page.cpp implements the four general pages. Status reads attached producer data only when visible. The sketch pad uses a bounded bitmap, with no separate graphics shader. Browser samples are illustrations of these pages. Real hardware checks are outstanding for latency, storage, lid transitions, frame pacing and heat.

## Bundled read-only profiles for developers

Add profiles to system/rootfs/usr/share/banana/companions/nds. The root filesystem overlay and private Classic image include the entire directory. The Classic image builder checks filenames, revision ranges, sizes and missing counter files, then verifies each staged file against the resulting filesystem. Keep these data files in source control with the firmware. No per-library packaging is needed.


Use a file named CODE-REV.tsv under banana/companions/nds on the settings card, or under /usr/share/banana/companions/nds in the image. CODE is the exact four-character cartridge code. REV is the decimal revision byte. A match alone cannot verify a patched ROM. Check the specific version before trusting values.

Each line lists a hexadecimal main RAM address, a width of 1, 2 or 4 bytes, a decimal maximum and a short label. Separate fields with tabs. Only unsigned little-endian counters wholly inside the first 4 MiB of DS main RAM are supported. Each profile is limited to 4 KiB and three fields. No scripting, writes or memory searches are supported. Unavailable or out-of-range results show two dashes. No profile is required for the three tabs.

FORC-1.tsv is for the supplied Star Orchard revision 1 demo. Its source deliberately publishes stars caught, stars left and basket position. The older revision 0 has no such fields. The paired FORC-1.steps file provides the live guide. This is a separate GPL-3.0 homebrew example. Use Python 3 with clang, ld.lld and llvm-objcopy on PATH to rebuild it with python3 build.py.

STRS-0.tsv is an example for the BananaDS stressrom configuration in stressrom/crt9.s. It shows test configuration values. No retail game counters are bundled for the generic overlay. More complex per-title advice needs game-specific readers and tested guide data.

### Offline objective packs

For simple progress changes, add a CODE-REV.steps next to a matching CODE-REV.tsv. Ship the pair in the firmware directory above. A developer can also test an override locally on the settings card. Built-in specialist Pokémon and Kirby guides have separate logic. A card counter profile takes precedence over the firmware and never inherits another profile's rules.

Each row has five tab-separated fields. The first is a comma-separated list of up to eight conditions. Next come a heading and three instructions. Use short lines up to 80 bytes each. A condition uses four decimal integers in the form field:mask:minimum:maximum. The field index starts at zero. Each value is ANDed with the mask, then compared against the inclusive bounds. All conditions must match the same sample. The first matching row wins. See the [Star Orchard example](../system/rootfs/usr/share/banana/companions/nds/FORC-1.steps).

The parser accepts up to 256 rules and 64 KiB, skips empty lines and lines starting with #, and rejects a malformed pack as a whole. It cannot run scripts. A matching mirrored game code and revision and valid values for all fields are required. Unknown samples clear the current objective. On a new sample, conditions are evaluated again from scratch to allow for loading another save or rewinding.

Three counters cannot describe every game. For example, a party structure, variable-length inventory or a table of mission flags can require a dedicated reader. Validate with known checkpoints, failed objectives, fresh saves and state loads before claiming exact progression.

## Host checks

Build banana-ui for the host and run python3 tools/folio/test-game-options.py from the project root. From ui, build and run the companion and normalization tests with a temporary output directory.

    make tests/folio-companion tests/settings-test
    tests/folio-companion "$(mktemp -d)"
    tests/settings-test

The overlay test substitutes a local memory producer and a synthetic cartridge. It checks both panel sizes, a changed value, an unmatched revision, an invalid profile, guide paging, sketch undo and the request to return to gameplay. A native test image shows synthetic readings. The Pokémon guide and page tests use the existing fixtures in ui/tests.


Test the SuperDrastic adapter from the project root with a C compiler and pthreads.

    d=buildroot/package/superdrastic
    cc -Iui/src -I"$d" -pthread tools/folio/test-superdrastic-companion.c "$d"/folio_companion.c ui/src/bovl.c ui/src/bcomp.c -o /tmp/folio-presenter-test
    /tmp/folio-presenter-test 640
    /tmp/folio-presenter-test 1024

These two tests use simulated display buffers and a temporary file as emulated RAM. They cover input ownership, read ranges, presentation, busy buffers, stale frame rejection, menu priority and painter shutdown.

## Virtual display verification

The launcher and companion library were cross-compiled for ARM64. A separate QEMU user-mode run launched Star Orchard with the actual DraStic executable and the patched SuperDrastic library. In a disposable directory, the counters changed from 0 caught and 12 left to 1 caught and 11 left, and simulated right input changed basket position from 128 to 170. A second run connected the native host UI to the ARM64 library through both shared files. A virtual 1024 × 768 panel received nine frames. In Alpha 1.3.10 the guest display adapter also simulated touch-down on the icon, dragged away, then released. Star-Orchard-live.png is the resulting virtual lower panel. A2DE.png, C2SE.png and Progress.png are native renders with synthetic test data. The sample frame rate reflects desktop emulation. No emulator executable, user ROM, save file or firmware image is distributed here.

Before daily use, check both screens, stylus alignment, opening and closing the menu, swapping screens, frame pacing with shaders, lid sleep and resume, and state reloads on an RG DS Plus with disposable saves. Confirm supported Pokémon readers against known party and battle data separately.

### Comparing the library after Test 13

Open the offline coverage checker locally and choose your games folder. The Test 13 column shows the shipped support. The development column includes 24 additional opening guides and the longer guides above. A matched guide cannot identify the current chapter unless the game also has a compatible reader. Run `node tools/folio/test-coverage.mjs` with Node 18 or newer to compare the checker against all built-in starter routes.

Explorers of Sky uses the existing revision-zero readers for C2SE and C2SP. The longer guide covers 69 locations including the postgame quest. The game reports the place and floor. The guide never infers the contents of your bag or whether you won the fight.

### Testing actual SuperDrastic exits

On a Linux QEMU host with the normal boot test dependencies plus `gcc-aarch64-linux-gnu` and `libc6-dev-arm64-cross`, run `FOLIO_PAD_TESTS=all tools/qemu-boot.sh banana-rgds-plus.img.gz`. The extra tests use a virtual gamepad in disposable copies of the powered-off setup card. They do not use a host input device. Use select, resume or menu in place of all for just one extra path.

- **select** holds Start and Select with Quick Resume off.
- **resume** holds F and Start with Quick Resume on and requires a committed nonempty resume file.
- **menu** opens the F menu and chooses Quit with Quick Resume off.

Each path requires status zero and the return of the launcher. The original forced termination test still runs separately and can produce an unexpected-session warning. That warning alone does not diagnose an ordinary exit.
