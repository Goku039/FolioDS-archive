# Folio DS credits

Folio DS is an independent project for the Anbernic RG DS Plus, built on [BananaOS](https://github.com/Bananalinux/BananaLinux). Thank you to the people who built the operating system, made its art and tools, translated its menus, and tested the hardware.

**[Browse the file-by-file asset index](docs/folio-assets.csv)** · [MIT license](LICENSE) · [Third-party notices for the reviewed build](https://github.com/Goku039/FolioDS/blob/b2b11cd5/THIRD_PARTY.md)

## Project and contributors

| Contribution | Credit |
| --- | --- |
| Folio DS direction, interface decisions and RG DS Plus testing | [Goku039](https://github.com/Goku039) |
| Operating system, launcher and integration | JorreFog and the Banana contributors, including Jesussaves-ai and marlupatrocinio |
| Upstream interface design and testing | Numberjerry, Duncan, Majirefy, Smizzle, nigel777 and v |
| Hardware support | ROCKNIX contributors for the kernel, device trees and drivers. VektorKnight for the speaker amplifier fix |

The [original BananaOS credits](https://github.com/Goku039/FolioDS/blob/b2b11cd5/system/rootfs/etc/banana/credits.txt) include additional contributors, testers and community acknowledgements. Upstream credits acknowledge their work on the projects we build on. They do not imply participation in or endorsement of Folio DS.

## Artwork and sound

| What you see or hear | Who made it or where it came from |
| --- | --- |
| Cartridge shell and two circuit board views | Folio DS contributors. The three installed PNGs match the output of the [drawing code](https://github.com/Goku039/FolioDS/blob/b2b11cd5/tools/folio_card.py). |
| Cartridge opening and chip animations | Inspired by the [SLOT CFW team’s cartridge picker](https://github.com/slot-cfw/slot/blob/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot/src/core_picker.rs). Folio uses two emulator chips and a separate options chip. |
| Cartridge insertion and ejection | [SLOT CFW contributors](https://github.com/slot-cfw/slot/tree/b3dbd3ba7b330506cbb50afe3cd345fbc819ae0f/crates/slot/assets), GNU GPL v3. The original recordings are kept intact. The launcher plays short excerpts for the lid and chip actions. [Source identifiers and notice](https://github.com/Goku039/FolioDS/blob/b2b11cd5/system/rootfs/usr/share/banana/slot-sfx/NOTICE) · [License](https://github.com/Goku039/FolioDS/blob/b2b11cd5/system/rootfs/usr/share/banana/slot-sfx/COPYING) |
| Classic layout and navigation | Nintendo DS system interface by Nintendo as the design reference. The [Folio converter](https://github.com/Goku039/FolioDS/blob/b2b11cd5/tools/folio-theme.py) adapts a supplied DS Hardware theme pack. Individual pack artists and distribution terms are still being traced. |
| Clock hands, hardware icons, startup layers and Classic settings art | Six color variants and a shared layer set. The reference build includes an explicit Nintendo DS logo. The pack identifies a source collection, but does not establish the original creator or permission for every layer. |
| Startup and menu cues | Thirteen distinct edits from supplied video recordings, reused across six themes. The recording titles are listed below. Recordist credits and permissions for both the recordings and underlying sounds remain open. |
| Pixel theme | [ROCKNIXDS contributors](https://github.com/Bananalinux/ROCKNIXDS) and BananaOS contributors. The RetroArch icon comes from [libretro/RetroArch](https://github.com/libretro/RetroArch), GPL 3.0. |
| Glass console icons | [Siddy212’s Canvas](https://github.com/Siddy212/canvas-es), CC0 1.0. Trimmed and resized for Glass. |
| Plaza console icons | [libretro’s monochrome set](https://github.com/libretro/retroarch-assets/tree/master/src/xmb/monochrome), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Shapes were cleaned and placed on colored tiles. See the index for BananaOS originals. |
| Other bundled themes, borders, shaders and app images | The index identifies the collection for each file. Some are inherited resources that do not appear during normal DS use. Individual author and license checks remain open where marked. |

### Recording references

| Supplied recording title | Edited cues |
| --- | --- |
| Startup intro (2004) | Boot |
| Initial Boot Set Up and Quick Menu | Continue, scroll, tick, select, confirm, back, collapse, group, key, up and down |
| Evolution of Nintendo DS Menus & Interfaces | Color |

The excerpts were trimmed, level-adjusted and faded. Favorite, ready, insert and notify reuse edits. These are separate from the two SLOT recordings. No clips are included in this index.

## Typefaces

| Typeface | Attribution and terms |
| --- | --- |
| Nintendo DS BIOS Regular 1.0 | © 2013 David Fens. [FontStruct record](https://fontstruct.com/fontstructions/show/875576). The font metadata names the FontStruct Non-Commercial License. Verify the applicable terms before packaging. |
| Pixelify Sans | © 2021 The Pixelify Sans Project Authors. ROCKNIXDS made static instances with legibility changes. [SIL OFL 1.1](https://github.com/Goku039/FolioDS/blob/b2b11cd5/ui/assets/rnds/fonts/OFL.txt) |
| Inter | © 2016 The Inter Project Authors. [SIL OFL 1.1](https://github.com/Goku039/FolioDS/blob/b2b11cd5/ui/assets/banana/fonts/Inter-LICENSE.txt) |
| Nunito | © 2014 The Nunito Project Authors. Static weights and a Latin subset. [SIL OFL 1.1](https://github.com/Goku039/FolioDS/blob/b2b11cd5/system/rootfs/usr/share/banana/themes/plaza/fonts/OFL.txt) |
| Fusion Pixel | TakWolf and the component font authors. [Individual notices](https://github.com/Goku039/FolioDS/tree/b2b11cd5/ui/assets/rnds/fonts/fusion-pixel-licenses) |

## Emulation, words and online services

- **BananaDS** builds on the work of the melonDS and BananaDS contributors. [Build recipe and GPL terms](https://github.com/Goku039/FolioDS/blob/b2b11cd5/buildroot/package/bananads/bananads.mk).
- **SuperDrastic** credits the [SuperDrastic contributors](https://github.com/Bananalinux/SuperDrastic). Its MIT wrapper is separate from **DraStic**, proprietary freeware by Exophase. The [build recipe](https://github.com/Goku039/FolioDS/blob/b2b11cd5/buildroot/package/drastic/drastic.mk) installs the AArch64 binary. Its `DRASTIC_REDISTRIBUTE = NO` setting excludes the source archive from [Buildroot’s legal-info output](https://github.com/buildroot/buildroot/blob/2026.02.3/docs/manual/adding-packages-generic.adoc#L491-L494). The [bundled permission note](https://github.com/knulli-cfw/knulli-linux/blob/57afa662009641d181f57241bcc480119b131530/board/rockchip/rk3566/fsoverlay/usr/share/drastic_aarch64/LICENSE.txt) cites a 2017 RetroPie discussion. Permission to include this build in public Folio images and updates remains unconfirmed. Custom replacement BIOS files credit Gilead Kutnick, © 2013.
- **English words and definitions** come from Kevin Atkinson and the SCOWL contributors, ENABLE and Princeton University’s WordNet 3.0. Folio filters word lists and adapts short definitions. [Complete copyright and license notices](https://github.com/Goku039/FolioDS/blob/b2b11cd5/system/rootfs/usr/share/banana/letter-lab-Copyright.txt).
- **Achievement Hall** credits the [RetroAchievements community](https://retroachievements.org/), individual set developers and badge artists, [rcheevos](https://github.com/RetroAchievements/rcheevos) and misantronic’s [RAOfflineProxy](https://github.com/misantronic/RAOfflineProxy/releases/tag/v3.3.0-alpha1).
- **Cartridge lookups** use [GameTDB](https://www.gametdb.com/) and [LaunchBox Games Database](https://gamesdb.launchbox-app.com/). Source services and individual scan contributors have separate roles. Downloaded game art and badges are outside the installed-file index.
- **Additional game data** credits the [libretro database](https://github.com/libretro/libretro-database) contributors for Nintendo DS cheat data, [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). BananaOS acknowledges PokeDaisy and Lidor Itzhari for Pokémon companion inspiration.
- **Additional components** include Pocket Native by whovian64 and fearkov, PokeDaisy, PPSSPP, OpenAL Soft and libretro projects. Consult their component notices and the [upstream inventory](https://github.com/Goku039/FolioDS/blob/b2b11cd5/THIRD_PARTY.md).

## Translations

The [BananaOS language files](https://github.com/Goku039/FolioDS/tree/b2b11cd5/ui/assets/lang) credit POTTomy for German, Pixelado Dev for Spanish, HANHITSI for Finnish, Olympicus for Italian, marlupatrocinio for Brazilian Portuguese, Vladislav (LVD) and Ruslan (Nestrahoff) for Russian, and Majirefy and Zhimiao for Chinese.

## What the index covers

The [CSV](docs/folio-assets.csv) lists 3,981 paths from the private Alpha 1.5 Test 16a reference image for RG DS Plus. It covers standalone images, audio, typefaces, font atlases, theme definitions, shaders and presets. Repeated files are listed by installed path. It excludes firmware binaries, user files, resources embedded in other files and downloads made after installation. No asset contents or firmware images are provided here.

- **Documented** means we found a specific source, author or notice.
- **Review** means the collection is known and details or terms still need checking.
- **Unresolved** means the creator, provenance or permission remains unclear.

These credits do not grant a license or replace required notices and corresponding source. Nintendo and Nintendo DS are trademarks of Nintendo. Folio DS is an independent project with no affiliation or endorsement.

If you created a listed asset and would like a correction, please include its path, the original source, your preferred credit and the applicable terms in a documentation pull request.
