<p align="center">
  <a href="https://goku039.github.io/FolioDS/"><img src="docs/folio/folio.svg" width="360" alt="Folio DS"></a>
</p>
<p align="center">
  <strong>Custom Linux firmware for the Anbernic RG DS Plus</strong><br>
  <a href="https://goku039.github.io/FolioDS/">Visit the website</a> &nbsp; · &nbsp;
  <a href="docs/folio/README.md">Screenshots</a> &nbsp; · &nbsp;
  <a href="https://github.com/Goku039/FolioDS/tree/folio/ds-first-run">Source code</a> &nbsp; · &nbsp;
  <a href="CREDITS.md">Credits</a>
</p>

Remember the clock, the calendar and PictoChat? We missed that little menu. So we built **Folio DS** to bring that feeling back to the **Anbernic RG DS Plus**. Choose your favourite colour, tap a game with the stylus and pick up where you left off.

**Can I download it?** We’re still testing it on the RG DS Plus, so there’s no public download just yet. In the meantime, [take a look at both screens](https://goku039.github.io/FolioDS/#screens).

<p align="center">
  <img src="docs/folio/home.png" width="32%" alt="Home with the clock, calendar and Continue tile">
  <img src="docs/folio/cart.gif" width="32%" alt="Scrolling to Coral Coast, lifting the cartridge shell and selecting the chips inside">
  <img src="docs/folio/review.png" width="32%" alt="Year in Review with play time for the five most played games">
</p>

## Wait, you can open the cartridge?

Yep. Press **X** in Game Library. See those two little chips? One’s **SuperDrastic** and the other’s **BananaDS**. Pick whichever works best for that game. The big chip opens the game’s settings on the bottom screen. Just looking? Press **B** to put the lid back on.

Thanks to the [SLOT CFW team](https://github.com/slot-cfw/slot) for inspiring the cartridge opening and chip animations, and for the [insert and eject sounds](CREDITS.md).

Press **Y** to star a favourite, or make a collection for that series you keep coming back to. You can scan for cartridge artwork over Wi-Fi once and take it with you offline.

## Halfway through two games?

The **Anbernic** button is the one with the logo below the analog stick, just left of Back. Hold it for half a second and let go to open Game Switcher.

| While you’re playing | What happens |
| --- | --- |
| Tap **Anbernic** | Open the emulator menu |
| Hold **Anbernic** for half a second, then release | Save your spot and open Game Switcher |
| Double-tap **Anbernic** | Go back to the previous game. Only got one? You’ll see Game Switcher |
| **Anbernic + Start** | Save your spot and quit with Quick Resume |

Changing emulators for the same game? **Save inside the game first.** The two emulators share in-game saves, but each keeps its own save states.

## “Just five more minutes.”

<p align="center">
  <img src="docs/folio/log.gif" width="32%" alt="Opening Play Time and sorting the library by time, play count and recent activity">
  <img src="docs/folio/cleared.png" width="32%" alt="Game Tracker showing a blue Cleared stamp">
  <img src="docs/folio/stats.gif" width="32%" alt="Opening Year in Review and moving from the top five to highlights">
</p>

**Play Time** will tell you how long those five minutes really lasted. **Play Calendar** remembers what you played on Saturday. And when you finally beat that game you started six months ago, **Game Tracker** lets you stamp it **Cleared**.

Flip over to page three for **Year in Review**. See your top five, your busiest day and the game that took over your summer. It all works offline.

## Got a few MP3s lying around?

<p align="center">
  <img src="docs/folio/music.png" width="32%" alt="Music with previous, play and next controls on the lower screen">
  <img src="docs/folio/studio.png" width="32%" alt="Sound Studio showing the default startup sound and local files">
  <img src="docs/folio/wayfinder.png" width="32%" alt="Achievement Hall showing example earned, pending and locked awards">
</p>

Drop them into `TF2/Folio/Sound Studio/` and open **Music**. You can play, pause and skip tracks right from the touch screen.

**Don’t like the startup and shutdown sounds?** No worries, you can change them! Open **Sound Studio**, preview a few tracks and pick one for each. You can even add music to the menu. Miss the originals? Pick **Default**.

Still chasing that last achievement? **Achievement Hall** shows what you’ve earned and what’s left. Offline syncing is experimental. **Pending** means the server hasn’t confirmed the award yet.

## How’s testing going?

Test 17 passed [all 28 automated checks](https://github.com/Goku039/FolioDS/actions/runs/53011917296), including a virtual boot. We’re still checking sound, battery readings, lid sleep and achievement syncing on the handheld.

Helping us test? [Here’s how to save a report or log your battery readings](https://github.com/Goku039/FolioDS/blob/c3b17d19c2d4712dacecbf12bac4fcc7420eab62/docs/FOLIO-DIAGNOSTICS.md). If you’re here for the code, [the Folio branch is over here](https://github.com/Goku039/FolioDS/tree/folio/ds-first-run).

Wondering where to get Coral Coast? We made it up for the [screenshots](docs/folio/README.md)! The other games, track names and play times are examples too.

## A big thank you

Folio DS started as a fork of [BananaOS](https://github.com/Bananalinux/BananaLinux). Thanks to everyone who built it, made the artwork, translated the menus and put their handhelds through yet another test build.

[Meet the people behind it](CREDITS.md) · [Browse the asset list](docs/folio-assets.csv)
