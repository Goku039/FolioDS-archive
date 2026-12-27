# Folio DS Alpha 1.5 Test 4 • Virtual hardware report

**SuperDrastic ran Orchard through two full Folio sessions. Physical RG DS Plus verification is pending.** The test used the packaged Test 4 kernel and root filesystem, two virtual SD cards and QEMU 10.0.13. The OS boots directly into Linux on QEMU's ARM virt board. It skips the Rockchip boot ROM, U-Boot and the handheld device tree.

## What we tested

| Area | Result | Still needs a handheld |
| --- | --- | --- |
| CPU and boot | Four Cortex-A55 virtual cores, 1 GiB guest memory. First setup completed. The next boot opened Home with the profile intact. | Boot from a real SD card, memory initialization, clock rates and boot time |
| Storage | A 2 GiB virtual TF1 expanded its data partition. Both GPT checksums, both partition tables and the exFAT signature passed after reboot. A 128 MiB FAT32 TF2 held Orchard. Its SHA-256 stayed identical after each session. | Real card compatibility, slow writes, removal and power interruption |
| Screens and controls | Both 1024 × 768 virtual outputs rendered. Direction keys moved the basket. The emulated menu button opened SuperDrastic. | Panel timing and orientation, shaders, stylus accuracy, physical buttons and latency |
| Gameplay | Opened the eight-slot picker, saved slot 1, loaded it, quit to Folio and powered down. Rebooted the same virtual cards, loaded slot 1 again and returned to Folio. | Other seven slots, extended play, other titles including Pokémon Black, real frame pacing and saves |
| Sound and power | A silent SDL device provides an audio clock. The OS completed software shutdown twice. | Audible sound, microphone, lid suspend and wake, battery, charging and heat |
| Updates | Separate local fixtures exercised signed update selection, validation, inactive-slot writes, rejection and rollback. The game VM ran offline. | Wireless scanning, real downloads, bootloader slot handoff and rollback |

The packaged DTB identifies an Anbernic RG DS Plus with Rockchip RK3568, Mali Bifrost, Rockchip VOP, dual MIPI DSI, Goodix GT911 and RK817. The installed QEMU machine and device lists have no matching complete board. The virtual keyboard, tablet, SD controllers and GPU substitute generic devices. The Cortex-A55 model executes ARM software without reproducing the handheld's timing. Low VM FPS does not predict performance on the console.

## Why the game starts now

Stock BananaLinux and Folio Test 2 both failed to present frames on the virtual GPU. See the [earlier comparison](FOLIO-SUPERDRASTIC-QA.md). Disabling EDID alone allowed initialization but left rejected frames and a crash. With silent SDL audio the emulator survived the same diagnostic window, while the display still rejected frames. That experiment isolates an audio dependency without identifying the exact failing instruction.

Test 4 selects a separate library for two virtio-pci virtual outputs. Two physical DSI panels take precedence. The VM selects matching modes, expands each DS frame to the full output size on the CPU, disables GPU shaders and uses silent audio. The normal handheld library, runner, DraStic executable, launcher UI and kernel matched Test 3 byte for byte. The launch script now chooses the library. The original plain DraStic fallback stays disabled.

The game log records exit 137 following the confirmed Quit command with automatic resume saving off. SuperDrastic's src/resume.c deliberately calls quit_kill() in this path. The screenshots, first-frame log and return to Folio establish the sequence. An unexpected 137 during play would still warrant investigation.

## Repeat on a Linux PC

Use a verified private Test 4 image and the kit's Orchard.nds. Install Python 3.9+, QEMU system ARM with a Cortex-A55 model, the GTK display module, mtools and lz4. On Ubuntu the packages are python3, qemu-system-arm, qemu-system-gui, mtools and lz4. Allow 3 GiB free temporary space. The launcher creates two temporary files, copies the game and starts with networking off. It discards the virtual cards and saves on exit. No physical card or administrator privileges are needed to run it.

From the extracted test kit with the image in the same folder, run

    python3 rgds-vm.py FolioDS-Alpha1.5-Test4-RG-DS-Plus.img.gz roms/nds/Orchard.nds

The repository copy is tools/folio/rgds-vm.py. The default uses QEMU GTK. Use --headless for the QEMU text monitor. The cloud tests used headless mode. The GTK window and Windows/WSL display integration remain unverified. For persistence testing the lab retained the same temporary card pair across two QEMU processes. The convenience launcher intentionally starts fresh on every invocation.

Use S for Start, arrows for the D-pad, Enter for A, Backspace for B, Space for Select, and X, Y, L and R for their namesakes. During a game use Escape or H for the Anbernic button. Try moving, saving in an empty slot, moving again, loading and quitting. Check the displayed score and basket position. In headless mode the monitor accepts commands such as "sendkey ret", "screendump /tmp/top.png -f png gpu 1" and "screendump /tmp/bottom.png -f png gpu 0".

## Before using personal saves

Leave both original cards out. Flash only a spare TF1, complete setup, shut down and copy the supplied Orchard files to the spare card's roms/nds folder. Verify cold boot, controls, sound, repeated lid cycles and save/load after restart. Keep real saves offline until the handheld checks pass. Preserve the logs from banana/logs/superdrastic if a test fails.
