<p align="center">
  <a href="https://goku039.github.io/FolioDS/"><img src="docs/folio/folio.png" width="100%" alt="Folio DS — Open the dual-screen firmware tour for the Anbernic RG DS Plus"></a>
</p>

<p align="center">
  <strong>Private alpha</strong> &nbsp; · &nbsp; RG DS Plus only &nbsp; · &nbsp;
  <a href="https://goku039.github.io/FolioDS/"><strong>Interactive tour</strong></a> &nbsp; · &nbsp;
  <a href="docs/folio/README.md">Screenshots</a> &nbsp; · &nbsp;
  <a href="https://github.com/Goku039/FolioDS/tree/folio/ds-first-run">Source</a> &nbsp; · &nbsp;
  <a href="CREDITS.md">Credits</a>
</p>

**Folio DS** is a DS-focused Linux firmware for the **Anbernic RG DS Plus**, built on [BananaOS](https://github.com/Bananalinux/BananaLinux). Browse cartridges on the top screen, choose a game with the stylus and pick up where you left off.

<p align="center">
  <img src="docs/folio/home.png" width="32%" alt="Home with the clock, calendar and Continue tile">
  <img src="docs/folio/cart.gif" width="32%" alt="Scrolling to Coral Coast, lifting the cartridge shell and selecting the chips inside">
  <img src="docs/folio/review.png" width="32%" alt="Year in Review with play time for the five most played games">
</p>

## Open a cartridge

Press **X** in Game Library. The lid lifts off the cartridge and the two small chips let you choose **SuperDrastic** or **BananaDS** for that game. Select the large chip to change game settings on the touch screen. Press **B** to leave without confirming a change.

Save a favourite with **Y**, group games into collections or scan for cartridge fronts over Wi-Fi. Once a front is saved, it stays available offline.

## Pick up where you left off

Game Switcher saves a resume point when you leave a game. Pick another recent session to load it. Each emulator keeps its own states, so use an in-game save when changing emulators.

| While playing | What happens |
| --- | --- |
| Tap **F** | Open the emulator menu |
| Hold **F** for half a second, then release | Save a resume point and open Game Switcher |
| Double-tap **F** | Return to the previous eligible session, or open the switcher if there’s only one |
| **F + Start** | Exit with Quick Resume |

## A little history of your games

<p align="center">
  <img src="docs/folio/log.gif" width="32%" alt="Opening Play Time and sorting the library by time, play count and recent activity">
  <img src="docs/folio/cleared.png" width="32%" alt="Game Tracker showing a blue Cleared stamp">
  <img src="docs/folio/stats.gif" width="32%" alt="Opening Year in Review and moving from the top five to highlights">
</p>

The second Home page keeps your **Play Time**, **Game Tracker** and **Play Calendar** together. Mark a game Next Up, Playing or Cleared. Pick a day on the calendar to revisit its cartridges. At the end of the month or year, open **Year in Review** on page three to see your top five, busiest day and how your play time changed. All of this works offline.

## On the third Home page

<p align="center">
  <img src="docs/folio/music.png" width="32%" alt="Music with previous, play and next controls on the lower screen">
  <img src="docs/folio/studio.png" width="32%" alt="Sound Studio showing the default startup sound and local files">
  <img src="docs/folio/wayfinder.png" width="32%" alt="Achievement Hall showing example earned, pending and locked awards">
</p>

- **Music** plays your MP3s from `TF2/Folio/Sound Studio/`. Use the touch screen to skip tracks or change playback order.
- **Sound Studio** lets you preview and choose startup, shutdown and background sounds. Select Default to restore the original setting.
- **Achievement Hall** shows earned, pending and locked achievements for supported games. Offline sync is experimental. A pending award still needs server confirmation.

## Test 17 · Private alpha

**There’s no public firmware download yet.** [Explore the screens](https://goku039.github.io/FolioDS/#screens) or [browse the development branch](https://github.com/Goku039/FolioDS/tree/folio/ds-first-run).

All [28 automated checks](https://github.com/Goku039/FolioDS/actions/runs/53011917296) passed on [c3b17d19](https://github.com/Goku039/FolioDS/commit/c3b17d19c2d4712dacecbf12bac4fcc7420eab62), including the RG DS Plus image, virtual boot, controls and endurance tests. Hardware testing continues on battery readings, audio, lid sleep and real-world achievement syncing.

Test 17 adds two optional tools on the second page of **Settings → Folio → Device → Recovery**. Run diagnostics saves a local report. Battery log records readings once a minute while awake and switches off at restart. [Read the diagnostics guide](https://github.com/Goku039/FolioDS/blob/c3b17d19c2d4712dacecbf12bac4fcc7420eab62/docs/FOLIO-DIAGNOSTICS.md).

The [gallery](docs/folio/README.md) uses the native launcher with a sample library and fictional play records. The games and track names are examples.

Thanks to the [BananaOS team](https://github.com/Bananalinux/BananaLinux) and the developers, artists and testers behind Folio. See the [credits and licenses](CREDITS.md) and [asset index](docs/folio-assets.csv).
