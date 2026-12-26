# Folio DS walkthrough

Open the standalone Alpha 1.2.1 preview HTML in a browser. Its theme font, sprites, sounds, sample frames and settings table are embedded. No game files are needed. Select **Enlarge both screens** on a small display.

To iterate on the browser UI, use the DS Original preview as a source for the embedded fixtures. From this directory run the following commands with Python 3, Playwright and Chromium installed.

```sh
python3 pack.py FolioDS-Alpha1.2.1-Preview.html revised.html
python3 test.py revised.html
```

For fresh captures, the four-argument packer accepts the Folio Blue theme folder, a PNG capture directory, a tab-separated settings export and the output HTML path. The table columns are icon, section, key, label, kind, selected index, help text, subsection, summary key and option labels with a final tab. Capture names are listed in pack.py. Capture h0 through h3 with the generated DS Original hardware theme. The live upper screen also uses the theme’s top-base, status, clock, and calendar sprites. The older simplified preview lacks those assets.

The preview mixes native launcher and pause-menu captures with canvas controls and an in-memory model. The demo has no filesystem or network access. It cannot test hardware, real saves, gameplay, actual firmware installs or the complete native DraStic menu.
