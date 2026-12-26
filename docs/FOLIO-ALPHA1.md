# Folio DS Alpha 1 for the Anbernic RG DS Plus

Private hardware test • 0.9.0-folio.1 • Based on BananaOS 0.8.1

**Keep a working BananaOS card and a separate copy of your data until you have tested on the handheld.** The complete image is for the Plus model. Flashing erases the selected card. First boot, actual sleep, battery life, charging, and game performance still need a physical console.

## First installation

1. In BananaOS, save normally inside each game, exit to the menu and shut down completely. Photograph or record your per-game emulator, threaded 3D, scale and shader choices. Label TF1 and TF2. Back up both cards on your PC and verify the copies. Include the entire BANANA partition, especially `drastic/backup`, `drastic/savestates`, `saves/nds`, `states/nds` and `banana`. Back up any saves beside the games on TF2 too. If reusing TF1, first make and verify a complete disk image including its hidden partitions. A folder copy alone cannot restore a bootable card.
2. Keep both original cards disconnected if possible. Use one spare microSD for the first test. In Windows PowerShell, from the download folder, run `Get-FileHash .\FolioDS-Alpha1-RG-DS-Plus.img.gz -Algorithm SHA256` and compare with the supplied checksum. Stop if different.
3. In [Raspberry Pi Imager](https://www.raspberrypi.com/software/) choose **Use custom**, select `FolioDS-Alpha1-RG-DS-Plus.img.gz` directly and double-check the spare card. Skip customization. Write and verify. Decline Windows prompts to format any partitions. Keep TF2 empty.
4. Boot with the flashed card in TF1 and enough charge. Let first boot prepare the data partition. Check the blue menu, both displays, buttons and touchscreen. Check **Settings → System → About** for version **0.9.0-folio.1**. Keep Home server sync and Quick Resume off for this first test. Shut down through the menu before removing any card.
5. On the new TF1's **BANANA** partition copy one trusted .nds game to `roms/nds/`. Use a copy without any accompanying save. Never put the .img.gz or the update TAR into the ROM folder. Safely eject and boot again.

## First session

- Use SuperDrastic. Play for 15 minutes, including walking, a battle and area transitions. For Pokémon Black, compare the same area with your BananaOS baseline using the same settings. Check audio, responses and the frame counter.
- Make a disposable in-game save. Exit normally, relaunch and verify. Shut down and verify it again after a cold start. On the PC, check the new card for a backup in `banana/folio-backups/`.
- Open the emulator menu with the Anbernic logo button. Save to empty slots 1 and 8 in different places. Load each and test Undo. Repeat five times. Use the menu for these tests. Direct hotkeys can bypass the new state checks.
- With power-off after sleep set to Never, close the lid for ten seconds, reopen, and check buttons, touch, audio and both screens. Repeat five times, then load a state. Try 45 minutes on battery, then a separate test while charging. Test Quick Resume separately after the basic tests pass.
- Test Wi-Fi. With the console shut down, add a backed-up games-only TF2 once the single-card tests pass. TF2 mounts **read/write**. Avoid two games with the same base filename across the cards, since DS saves are keyed by name. Another bootable BananaOS card can block an update.
- For real progress, start with one copy of your latest in-game save. Keep the same ROM basename. Put a SuperDrastic .dsv in `drastic/backup/` or a BananaDS .sav in `saves/nds/`. Import only one authoritative copy. Do not bring over old resume states, emulator configuration, or an entire settings folder. Confirm the trainer, play time and location before saving. Avoid progressing the original and test copies independently.

## Save protection and recovery

Folio snapshots changed DS in-game saves before reconciliation and when the launcher reports the session ended. A hard power cut can prevent the latest snapshot. This does not intercept every in-game save or back up manual states. The ordinary BananaOS save vault remains separate. Both emulators share in-game progress and can update each other's files.

Up to five recent snapshots per game and format live on TF1 in `banana/folio-backups/<game>.dsv/` and `banana/folio-backups/<game>.sav/`. Each file has a sequence number followed by the SHA-256 of its contents and the extension. Higher numbers are newer. The hash detects damaged copies. It cannot tell if the game saved the right progress. Keep external backups. A card failure can take every local snapshot with it.

If a launch is blocked, check that TF1 is writable, leave at least 128 MiB free, and inspect `banana/logs/folio.log`. Leave at least 1 GB free during updates. A failure during a post-game backup can appear only in the log. Back up the current files before attempting recovery.

1. Disable sync and Quick Resume, shut down, and copy the affected game's files and backup folders to the PC. Preserve the current files even if damaged.
2. Choose the last known good snapshot. Run `Get-FileHash -Algorithm SHA256 -LiteralPath '.\snapshot-file'` in PowerShell using its actual path. Compare the result with the 64 characters in its filename.
3. With the console off, move **both** current game saves and that game's automatic .resume.dss and .resume.mst files off TF1 to a separate PC recovery folder. Check for a .dsv beside the ROM as well. Leave other games alone. Keep manual states separate from recovery.
4. Copy one verified snapshot to its normal save directory, renaming it exactly to the ROM basename plus .dsv or .sav. Start the matching emulator and use the game's Continue option. Check progress before saving. Loading an old state can undo a restored save.

## Future updates over Wi-Fi

Open **Settings → System → Updates → Update** with Wi-Fi connected. Leave **Test versions** included for alpha builds. The check reads public releases at **Goku039/FolioDS**. No firmware has been published as part of this build. An empty list is expected until a newer signed release exists. Daily checking is off by default.

For private updates, copy a **newer signed Folio DS .update.tar** over the existing File sharing feature on a trusted network into `banana/updates/` on TF1. Leave the archive intact. Disable sharing once the transfer finishes. Choose **Packages on TF1 → Refresh** on the update page and select the package. Only use the .img.gz for a first installation. Alpha 1 refuses a same-version reinstall through Updates.

Connect a charger, have at least 40% charge, keep the lid open and leave power connected. Confirm installation and restart when prompted. The update replaces the inactive system slot, checks the result and marks a trial boot. The first installation has no previous system in slot B. After a successful update, **Settings → System → Updates → Previous version** switches back. Switching a system slot does not restore saves. The boot guard can roll back a trial that reaches the guard but fails to show the menu. A failure before Linux starts can still require the spare card or PC image.

## If something goes wrong

Stop testing on that save. Note game, emulator, action, sleep duration, charging status and whether the logo button still works. Preserve `banana/logs/`, especially folio.log, boot-progress.txt, sleep.log, updates.log and superdrastic/. Review logs for identifiers before sharing. Keep passwords, ROMs and saves private. To return to BananaOS, power down completely and reinstall your original cards in their original slots. If you reused TF1, restore its verified full-card image first.
