# Folio DS visual and control audit

The reference is the original DS portion of the supplied recordings. Times are approximate. The hardware video shows the older build. It cannot confirm changes on this branch.

| Video and time | Comparison | What remains |
| --- | --- | --- |
| Initial Boot 00:06, 01:00 | Logo layers, safety text, prompt, shutdown fade. The source tests compare the settled boot and shutdown mark and final black frame. | Check the packaged logo, timing, sound and screen handoff on the Plus. The shutdown is an original design. |
| Initial Boot 00:11–00:16 | Six-cell language chooser and welcome prompt. Fit whole sentences in the orange dialog. | The installed translation set differs. L/R exposes additional languages. |
| Initial Boot 00:21–00:51 | Numbered progress strip, keyboard, color, date, time, birthday and completion. Test all 16 swatches and checkpoint reload. | Side-by-side timing and real clock writes. |
| Menus & Interfaces 00:06 | Inactive DS card until a game is played. Favorite color on Home and cursor. | Check the real clock face and status graphics. The lower slot intentionally opens the DS library. |
| Menus & Interfaces 00:11–00:46 | Four vertically stacked rooms, selection and drawing. | Local sketch only. Wireless chat, full PictoChat tools, keyboard and animations remain different. |
| System Settings 00:43–00:58 | Color tiles, child positions, language, navigation and return focus. | Startup and Screens retain Folio functions. No GBA boot mode. |
| System Settings 01:03–01:38 | Date and time wheels, alarm toggle on the top bar of the lower screen. | The DS alarm confirmation sequence and wake behavior differ. |
| Initial Boot 01:25–01:55, System Settings 01:48–02:08 | Name and Message share the compact keyboard. Message has two rows of 13 and supports Cancel. | Validate glyphs on the packaged font. Keyboard layouts and accent pages differ. |
| Initial Boot 02:10, System Settings 02:18 | Touch targets, cancel and retry. | The seven-point check does not recalibrate the digitizer. |
| Plus recording 00:00–00:36 | Settings, Options, Home and Library. Test directional focus and A/B, L/R and touch routes. | Verify real button mapping, lid events, clock tick and audio on a new build. |

## First run and sound checks

- Initial Boot at 00:11–00:51 shows the language grid, confirmation, welcome, name, color, date, time and birthday. The six visible language cells use the installed translation set. L/R pages through the remaining choices. The labels can differ from the recording.
- Folio adds Wi-Fi, time zone, RetroAchievements and box art after Birthday. Start advances offline. B returns one page, including from the final prompt. A accepts the shutdown prompt only on actual first boot. Running setup again from Settings returns to the menu.
- At 00:57–01:00 the startup warning stays stationary while the prompt fades. Compare the initial boot with the returning boot at 2,850, 3,350 and 4,050 ms. Compare both panels at the start of shutdown to the menu immediately before it. At 820 ms the top mark must match startup.
- The host audio test reads PCM through an ALSA test device. It exercises the mute switch, clock, pen, startup, shutdown and theme overrides. Default power cues are original effects. Compare speaker timing and levels on the handheld with the intended theme.

## Reading the evidence

Open the **Folio DS source checks** run for the exact commit and download **folio-native-audit**. Look through the numbered sheets, then inspect the full-resolution top and bottom PNGs in `frames/`. Replay inputs using `routes.txt` and the setup commands in `test-first-run.py`. These are native Linux host renders with exported panels, a stand-in clock and font, synthetic titles, mock scan results and sample saves. Repeated frames include checks for blocked inputs, cancel and restoration. A count of frames is not a count of distinct menus. Sampling a transition checks its intermediate geometry, not frame pacing on hardware.

The extra Folio tab, library, game options, Wi-Fi, file manager, recovery, save manager and update pages have no original-DS equivalent. Evaluate their consistency and controls separately. DS Download Play opens the updater.

## Before a flash

1. Resolve any failing broad CI checks. Keep board, repository, signature and rollback checks intact.
2. Run `bash tools/folio/check-source.sh /path/to/staged-root /path/to/folio-blue.json` with the actual packaged assets and compare both panels again. Confirm the exact release image contains the reviewed changes.
3. Verify the Plus image and boot separately. Test the physical controls, clock tick, speakers, touch, suspend, emulator launch, eight save slots and recovery with disposable data. A successful host run does not establish hardware readiness.
