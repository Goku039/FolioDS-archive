# Folio DS Alpha 1.2.1 for the RG DS Plus

Private hardware test • 0.9.0-folio.4 • BananaOS 0.8.1 base

**Keep a working BananaOS installation until you can verify your game on the handheld.** A spare TF1 is the safest way to do this. Leave the games card out during flashing and first boot. The first flash erases all of TF1, including saves. Firmware rollback cannot recreate an erased BananaOS installation.

## Preview first

Download the preview HTML and open it in Edge, Chrome or Firefox. It runs offline. Choose **Save Manager**, then **Orchard**. Use the arrow keys and Enter or tap the bottom screen. Press M for the pause menu. **Browse all menus** opens each settings section. Use sample text in the keyboard. Reload to reset.

The preview combines firmware captures with simulated controls and example data. Save operations, networking, accounts, game options and updates are demonstrations. The preview does not connect to the handheld or run games.

## Changes in 1.2.1

Folio Blue uses the same grid, square panels, focus corners and larger controls across settings, Wi-Fi, recovery and game options. SuperDrastic’s Folio overlay now uses the DS font and hardware icons. Its built-in DraStic settings and the other emulators keep their own interfaces. Emulator defaults and shader behavior are unchanged.

## Pick one installation method

- **BananaOS or Folio Test 1** — use the compressed image. Start with the backup steps below.
- **Folio Alpha 1, 1.1 or 1.2** — back up first. Transfer the signed update as described below. There is no need to flash TF1 again.
- **Other handheld** — stop. These files are for the RG DS Plus.

## Back up before touching the cards

1. Save in the game, exit via the Anbernic menu and shut down completely. Make a note of the emulator, 3D settings and shader. Label both cards.
2. Copy the entire BANANA data partition on TF1 to the PC. Include `drastic/backup`, `saves/nds`, `drastic/savestates`, `states/nds` and `banana`. Check TF2 separately for saves beside the games. Keep another copy of irreplaceable files.
3. To reuse TF1, make a full raw card image including the hidden partitions. On Windows, use [Win32 Disk Imager](https://sourceforge.net/projects/win32diskimager/) with TF1 as the device. Select a new .img name on the PC. Leave the allocated-partitions-only option off. Choose **Read**. Verify the whole image against the card using **Verify Only**. Stop on a mismatch, an unreadable card, or if you cannot verify it. Keep the image on the PC.
4. Open the included Alpha 1.2.1 Backup Check HTML in Edge or Chrome. Check the backup layout, compare each important original save to its PC copy and check the Folio .img.gz checksum. A valid file size or matching hash cannot tell you whether the game saved your latest progress. The image layout check is additional to full verification.

## Flashing a fresh TF1

1. Use [Raspberry Pi Imager](https://www.raspberrypi.com/software/) and **Use custom**. Select `FolioDS-Alpha1.2.1-RG-DS-Plus.img.gz` directly. Check the card capacity and drive carefully. Skip OS customization. Write and let verification finish. Decline all Windows prompts to format partitions. Eject.
2. Put only TF1 in the handheld. Connect the charger, power on and let setup finish uninterrupted. The first boot creates the BANANA data partition. Check **Settings → System → About** for 0.9.0-folio.4. Keep Quick Resume and Home server sync off for now.
3. Check both screens, button input, touch, audio, brightness and Wi-Fi. Change a preference, shut down through the menu and confirm the setting survives. Try five cold starts. If recovery appears unexpectedly, stop and check the card.
4. With power off, copy a single trusted game to `roms/nds/Folio-Test.nds` on TF1. Use a unique name with no matching personal save. Safely eject. Test the game before adding TF2.

## Updating an existing Folio Alpha

1. Back up both cards and shut down before removing TF2. Keep TF2 out until the new system has booted. Older firmware can mount it writable. Leave at least 1 GB free on TF1.
2. Transfer `banana-rgds-plus-0.9.0-folio.4.update.tar` intact to `banana/updates/` on TF1 using a reader or File sharing on a trusted Wi-Fi network. Turn sharing off afterwards. The filename is intentional. No public release was posted.
3. Connect power with at least 40% charge. Keep the lid open. Go to **Settings → System → Updates → Update → Packages on TF1**. Refresh the list, choose the package and confirm installation. Leave the charger connected and restart when prompted.
4. Confirm the version and let the launcher settle. The trial checks storage and five consecutive observations of the same running menu process. If the guard runs but the trial cannot establish a normal session, it can switch back. A boot failure before the guard starts can require a PC restore. A fresh image has no previous system in slot B.

## Save Manager

Press Start, then **System → Save Manager**. Choose the game by filename. Use L and R for five rows at a time. Choose Back up, Restore, Verify or More. Read the selected operation on the top screen. Use A to select. Press A a second time when asked or B to cancel. Avoid simultaneous PC, SSH or file sharing edits. A server sync in progress can make Save Manager temporarily unavailable.

- **Verify** examines the current DS file structure and compares both formats if present. It cannot verify the story progress. DSV and SAV files can differ normally until the next launch reconciles them.
- **Back up** preserves the current structurally valid copies under `banana/folio-protected/` on TF1. Identical content uses the same file. Protected copies persist until manually removed. They use space on the same card. Keep an external backup too.
- **More → Keep SuperDrastic for both** or **Keep BananaDS for both** chooses the authoritative in-game progress when the two have conflicting changes. Pause if unsure. A conflict with no reliable shared record blocks normal launch. Both current originals are protected before replacement.
- **Restore** checks the selected backup hash and structure before use. Automatic copies in `banana/folio-backups/` rotate to five distinct recent versions per format per game. Higher sequence numbers are newer. A protected copy shows a short identifier. Verify the choice before confirming.
- Replacing progress writes both formats and clears both automatic resume states. Use the game's Continue function. Loading an older manual state can undo a restore. If a restore is interrupted, reopen Save Manager and restore a trusted copy again. Do not remove the pending marker by hand.
- **More → Set aside Quick Resume states** moves the game's automatic states to `banana/folio-resume/` when present. The eight manual slots stay in place.
- **More → Export** copies the selected current save to `banana/folio-exports/<checksum>/` on TF1. Transfer the file to a PC for independent storage.

A failed post-game backup can trigger a menu warning. Stop playing and check the live files and `banana/logs/folio.log`. Keep at least 128 MiB free for launching games. A sudden power cut can prevent the latest save or snapshot from reaching disk.

## Two-card use

**TF2 defaults to read-only.** Verify **System → TF2 writes** shows protected now and at next boot. Use A twice to toggle future boots, then restart. The choice persists. Keep writes off for the original game library. Downloads, moves, artwork edits beside ROMs and other changes to TF2 may fail while protected. Read-only mounting does not prevent physical card failure.

Power down before inserting or removing a card. Use a games-only FAT32 or exFAT TF2 with `roms/nds/`. Avoid a second bootable system card and duplicate game basenames. Games on TF2 use saves on TF1. An existing .dsv beside a game may be imported when neither TF1 save exists.

## Handheld tests before migrating progress

1. Play the disposable game in SuperDrastic for 15 minutes. Verify normal speed, sound and the logo button. Save in game, exit normally, relaunch and check again after a cold start.
2. Try empty state slots 1 and 8, loading each and testing Undo. Test five lid cycles with power-off after sleep set to Never. Check sound, buttons, touch and both panels on wake. Try a longer sleep on battery, then a separate one on the charger.
3. Create a protected backup, change the disposable progress, exit and restore. Check both the in-game result and the PC export. Test Quick Resume separately.
4. After the tests pass, remove the temporary test game, shut down and add the games card. Import just one trusted copy of your real in-game save with the exact original ROM basename. SuperDrastic uses `drastic/backup/<game>.dsv`. BananaDS uses `saves/nds/<game>.sav`. Avoid copying old resume states or the previous operating system's settings. Check trainer, time and location before saving.

## Recovery

Open **Settings → System → Recovery**. To request safe mode from power-on, hold **Start + Select** through early boot. Release when Recovery appears. The physical combination needs testing. If necessary, create an empty `folio-recovery.txt` on the root of the small **BANANA-BOOT** partition with a PC. Remove it after shutting down to leave safe mode. A manually requested recovery session leaves an update trial pending. Keep the device connected to power during a repair.

Check storage, set aside a broken resume, restore the Folio theme, reset settings, switch to a working previous firmware after an update, export basic diagnostics, restart or shut down. Parental controls still apply. If TF1 cannot mount, the menu may use temporary storage and changes may disappear. Shut down and preserve the card before attempting filesystem repair. If Linux cannot start, use your PC backup.

For a full return to BananaOS, first copy any new progress to the PC. Power off and disconnect TF2. Use Win32 Disk Imager **Write** with your verified original full image and the correct TF1. Verify it and eject before returning both cards. The restore returns to the progress captured in that backup.

## What was tested

The ARM64 virtual machine booted this build twice, completed first-time setup, retained setup state and shut down via the menu. The tests used the supplied kernel directly. The signed update passed checks against temporary slots and a local HTTPS server. Tests also covered corrupt saves, interrupted restores, low disk space, TF2 protections, lid polling and state handling. The SuperDrastic library loaded in an emulated ARM process with SDL. These checks do not establish gameplay speed, real lid behavior, battery use or Wi-Fi reliability. The physical bootloader and this build on an RG DS Plus remain untested.

## SHA-256

```text
be73d9ae18b2d51a7dc748b994d7777868f43bf112b246a6640e48150238a5fd  FolioDS-Alpha1.2.1-RG-DS-Plus.img.gz
ff16e59fc5b2a69ddc76f8e5dcdcd61cba1451a36acbfaeb46ae837d7d7a439b  banana-rgds-plus-0.9.0-folio.4.update.tar
```
