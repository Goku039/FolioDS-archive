# Use recorded inputs for Companion research

Host tools only. The handheld stays offline. A replay can drive a compatible emulator without anyone repeating the run. The input file does not provide story labels or the handheld's memory. A published record, an author's verification and a match in this index are separate from a successful local replay.

## Find candidates

From the repository root, use a private working directory and the same DS DAT and English queue as [the batch runner](FOLIO-ENGLISH-BATCHES.md).

    python3 tools/folio/replay-sources.py /private/tas-meta /private/nds.dat \
        /private/queue/english.csv /private/candidates.csv --fetch

Only `--fetch` contacts [TASVideos](https://tasvideos.org/Api/). It requests paginated DS games, publications and submissions into a new directory. Omit the switch to reuse local metadata. The tool matches an unambiguous game-file SHA-1 against the exact edition name and cartridge code in the queue, and checks MD5 when supplied. Local game files, memory and saves stay private. The output retains rejected, cancelled and superseded runs as research leads. Check the linked submission for category, game mode, emulator and required initial conditions. A blank warning column cannot rule out skipped content.

Use the published input recording with a matching local game you own. For a compressed or unpacked BK2, repeat the command without `--fetch` with a fresh CSV filename and append `--inspect 9763 /private/input.zip` for the [Spring Breeze example](https://tasvideos.org/9763S). This checks the header and frame count, not playback. That recording was submitted for BizHawk 2.10 and covers one Kirby mode. DSM files need a compatible DeSmuME setup and a different capture adapter.

## Pair frames with snapshots

Experimental BizHawk adapter targeting the 2.10 Lua interfaces. Use disposable emulator storage and a new private directory per run. Keep replay files, screenshots, saves and RAM outside the source tree and firmware. Do not run third-party scripts or load unknown saved states. Start from power-on with matching core settings. Watch for desyncs and compare visible landmarks to the run notes.

1. Copy `tools/folio/replay-capture.lua` to private storage. Set `out` to a fresh, existing session directory ending in a slash. Adjust the starting frame, stride and sample limit for the segment. The default uses up to 128 MiB of RAM dumps plus screenshots. The DS core must expose 4 MiB of Main RAM.
2. Load the unpacked BK2 in read-only playback. Run the script before its starting frame. It writes an adjacent screenshot on either side of each RAM observation. Repeat with an independent movie for validation. Keep the same display layout and avoid overlays.
3. Review visible landmarks such as a level title or chapter badge. Create a recipe containing the exact `game_hash` returned by the emulator, `code`, header `revision`, `size` in screenshot pixels, `mode` and `states`. Each state has a `label` and a list of `pixels` as zero-based x, y and six-digit RGB. Use at least three distinct anchors and a known menu or loading screen labelled null as a negative control. Add enough anchors to distinguish lookalike rooms. The optional per-channel tolerance is 0 to 16. State labels are short strings, counter labels are integers. Never derive a label from the field being tested.
4. Use Pillow on the host and import the runs with paths to their original unpacked BK2 files. Use separate named subdirectories under the same release folder.

    python3 tools/folio/import-replay.py /private/sessions/ABCE-0 /private/labels.json \
        --train first /private/first.bk2 --check second /private/second.bk2

A minimal example of the recipe shape with fictional RGB anchors follows. It is not a game profile.

```json
{"code":"ABCE","revision":0,"mode":"state","size":[256,384],
 "game_hash":"00000000000000000000000000000000",
 "states":[
   {"label":"intro","pixels":[[1,2,"aad424"],[27,9,"022024"],[41,21,"734211"]]},
   {"label":"tower","pixels":[[1,2,"bb0011"],[27,9,"303053"],[41,21,"cf3112"]]},
   {"label":null,"pixels":[[1,2,"444444"],[27,9,"f0aacc"],[41,21,"4faabe"]]}
 ]}
```

The importer rejects a reused input stream, mismatched game or revision, missing check controls and incomplete state coverage. Only unique, stable matches on both screenshots count. Duplicate dumps, ambiguity and unknown images are skipped. Each training state needs at least two observations and an independent check. Distinct input logs can still share a route or diverge on screen. Review the observations before trusting them.

Run `python3 tools/folio/progress-lab.py /private/sessions/ABCE-0/samples.json` to check discovery. The importer does not invent guide pages or approve a reader. For the next step provide independent expected headings and directions as described in [the progress lab](FOLIO-PROGRESS-LAB.md), then exercise the native reader. Confirm again in both target emulators, including menus and restored saves. A disposable SuperDrastic driver can also use `visual_labels.sample` with a coherent four-byte RGB plus padding screen callback and an existing `progress_session.capture` session.
