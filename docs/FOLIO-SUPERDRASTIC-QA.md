# Folio DS Alpha 1.5 Test 3 · SuperDrastic investigation

**Historical report.** [Test 4](FOLIO-VM.md) now runs Orchard with SuperDrastic on a dual-output virtual GPU. The physical handheld still needs testing.

**Use a spare TF1 and the supplied Orchard homebrew for the first handheld test. Keep the original TF1 and TF2 offline.** This investigation establishes a shared virtual display failure. It cannot certify the physical RG DS Plus.

## Comparison

The stock image identified itself as BananaLinux 0.8.1-rc-582-repack-2c04ba1c-rgds-plus. The other image was Folio DS Alpha 1.5 Test 2. Both ran the same kernel, DraStic executable, runner script and Orchard ROM. Each image used its own SuperDrastic library and run-nds launcher. Test 2 has additional save, menu, companion and lid handling. The upstream main branch inspected at 644f9793 and Folio both pin [SuperDrastic 38ddea84](https://github.com/Bananalinux/SuperDrastic/tree/38ddea84c8326b3ef298afa0307957fb971e5e39). The stock binary comparison used the local RG DS Plus image, separately from that upstream source comparison.

The controlled trials used the packaged ARM64 kernel in QEMU virt, four emulated Cortex-A55 cores, 1 GiB memory, two 1024 × 768 virtio scanouts and identical Orchard content. The diagnostic shell mounted each card's own exFAT data partition through a disposable snapshot and invoked the system game launcher with the game card mounted read-only. It omitted the normal menu and hardware services to isolate the runner. The full menu boot is a separate test.

| Trial | Stock BananaLinux | Folio Test 2 |
| --- | --- | --- |
| Original virtual GPU configuration | Initial display mode rejected. Plain DraStic fallback exited 132. | Same failure and exit 132 on repeat. An earlier fallback attempt stalled until the test timeout. |
| Virtual GPU with EDID off, plain fallback disabled | Reported ready, rejected a frame and exited 139. | Same behavior. |
| Desktop adapter with ARM64 user-mode emulation | Orchard started and advanced beyond 65 frames. | Orchard ran through eight state slots and three simulated lid recoveries. |

The decisive log sequence was a failed modeset with “Numerical result out of range”, then “running DraStic without SuperDrastic”, followed by exit 132 (SIGILL). The graphics driver and CRTC errors in the original report came from this unwrapped path. The two systems also failed with exit 139 (SIGSEGV) on an alternate virtual display configuration. A successful initial modeset alone does not establish that the device can present a scaled DS frame.

These results show the failure can occur without any Folio changes. They do not identify the precise CPU instruction that faulted or rule out separate device bugs. Both images rely on a hardware display path that this VM does not reproduce.

## What Test 3 changes

- On the tested dual virtio-pci virtual display setup without two DSI panels, the launcher explains the incompatibility before starting the emulator. Full-system QEMU remains useful for testing the menu. The PC game tester provides a separate gameplay path.
- If the SuperDrastic library is missing, or the runner cannot start SuperDrastic, Folio returns a launch error. On failure after handover, the runner restores the display and clocks. It no longer silently launches plain DraStic. This also applies on the handheld. Consult banana/logs/superdrastic/run.log if the launcher reports a failure.
- A refresh-rate sample with a zero clock or timing divisor uses the existing 60 Hz fallback. Valid panel timings retain their measured rate.
- The DraStic executable, patched SuperDrastic library, kernel and UI executable match Test 2. The build still defaults to SuperDrastic. Per-game emulator and shader choices are unchanged.

## Verification and limits

The Test 3 flash download booted from a new virtual TF1, completed offline setup and found Orchard on TF2. Selecting Play produced the virtual GPU warning and returned to the library with zero plays. The system then shut down normally. The whole TF2 card retained its original SHA-256 digest. The alternate virtual GPU test also stopped with launcher status 74. The full-system VM still cannot render gameplay.

The private image builder verified the compressed image against the expected raw bytes and compared 1,921 staged files. The packaged ARM64 verifier accepted the signed update. A local update fixture exercised installation to the inactive slot, timeout rollback and boot confirmation. The offline browser checker accepted this download and rejected a wrong checksum.

The desktop test used temporary files and a software display and input adapter. It exercised the ARM64 game runtime with the packaged library, bypassing hardware display setup. It saved and loaded each of the eight slots, rejected a damaged state copy, simulated three missed lid-open events and checked that frames continued. This test says nothing about 60 FPS, real sleep current, physical GPU scaling or a commercial game's progress.

For source validation, apply the package patches to the pinned SuperDrastic checkout and run the following from the Folio repository. The test uses a dummy process, simulated sysfs paths and a temporary shared library. It checks launch counts, error status, clock restoration, missing libraries, startup failure, a successful launch and propagation of a later runtime error.

```sh
python3 tools/folio/test-drastic-display.py "$SUPERDRASTIC/runner/superdrastic-run" system/rootfs/usr/libexec/banana/run-drastic
```

For a device check, boot with the original cards removed. Start Orchard and verify both panels, controls and audio. Use the Anbernic button to test saving, loading and switching slots, then check repeated lid close and wake. Stop on a hang or display error and retain the launch logs. Keep personal saves out of testing until device checks pass.
