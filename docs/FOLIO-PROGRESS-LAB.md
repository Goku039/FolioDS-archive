# Offline progress lab

Run these host tools on disposable, authorized DS emulator sessions. Nothing runs on a player's handheld. Keep all guest memory and game files outside the repository in a private temporary directory. Only the synthetic tests belong in CI.

## Capture from a replay

Build the sole Companion consumer and the existing native guide test from the repository root.

```sh
umask 077
work=$(mktemp -d)
cc -O2 -Iui/src tools/folio/progress-capture.c ui/src/bcomp.c ui/src/bovl.c -o "$work/capture"
c++ -std=c++17 -Iui/src tools/folio/test-guide-catalog.cpp -o "$work/catalog"
profiles=system/rootfs/usr/share/banana/companions/nds
```

Use `tools/folio/progress_session.py` in the host replay driver. Start one capture context per fresh boot, then launch the test emulator with the two paths in `rec.env`. Only use a disposable emulator session without a competing Companion consumer. The game-specific driver supplies the input sequence and independent screen reader. For a visible counter, read the digits or count illuminated indicators. For a chapter, recognize a known map, objective or menu. Never label from the candidate memory itself.

```python
# Integration pattern inside a local test driver
from progress_session import capture
with capture(work / "capture", work / "run1") as rec:
    with start_test_emulator(extra_env=rec.env) as game:
        for checkpoint in route:
            game.play_until_stable(checkpoint)
            rec.sample(game.read_screen_label)
    training = rec.rows
```

The helper requests just the 4 MiB DS main RAM and checks the mirrored header across five frame replies. This is a multi-frame sample. Hold the scene steady. The helper rejects changed endpoint labels, partial reads, producer changes and slow captures. A screen reader must raise on uncertainty. Reserve Python `None` for a deliberately observed negative control. For other emulators, a raw 4 MiB DS main RAM export also works. Container save states have a different layout.

## Run many experiments together

Save each JSON manifest in its experiment's private directory. Use a different code and revision experiment for each release. Each session maps to a time-ordered array of independent label and relative snapshot path pairs. Here is a small example for the homebrew test cartridge.

```json
{
  "code": "FORC", "revision": 1, "mode": "counter", "width": 4,
  "train": {"run1": [[0,"run1/000000.ram"], [0,"run1/000001.ram"],
                     [6,"run1/000002.ram"], [6,"run1/000003.ram"]]},
  "check": {"run2": [[6,"run2/000000.ram"], [0,"run2/000001.ram"]]},
  "pages": {"0":"First six stars", "6":"Faster stars"}
}
```

Use at least two different training observations per state and revisit every state in independent holdout sessions. Rewind, restart, vary inventory, linger, change language, visit other menus and repeat across both emulators where possible. Use `null` for check scenes that must match none of the learned values. Use more sessions if a static screen would be repeated byte for byte. An identical snapshot, wrong revision, short read or reused session name invalidates the experiment. The caller must ensure that the named sessions really are independent. Limit each manifest to 128 captures.

```sh
python3 tools/folio/progress-lab.py --profiles "$profiles" "$work"/*/samples.json
python3 tools/folio/progress-lab.py --verify-pages "$work/catalog" --profiles "$profiles" "$work"/*/samples.json
```

* **counter** requires the exact unsigned visible number. Set width to 1, 2 or 4 bytes if known. Otherwise it tests the smallest width fitting the observed range.
* **state** learns distinct values for named states and discards redundant padded fields. A fixed width is optional. The smallest discriminator may be only part of a larger field.
* **flag** finds a single bit distinguishing two named states, including a bit surrounded by unrelated changes. A binary bit cannot distinguish a third invalid state. Use a separate guard before shipping.
* Add `"pointer_window": 64` to also search the first 64 bytes of structures reached by one aligned guest pointer that moved during training. Window sizes range from 4 to 256 bytes. A relocated structure needs a dedicated runtime reader which revalidates its pointer. Deeper chains, packed multi-bit fields with noisy neighbors and encoded state may require custom analysis.

Each line of output corresponds to one manifest in argument order. The lab reports `review` only for a single surviving hypothesis. Its masked predicates use field index zero as an example. `ambiguous` means multiple matches remain, `no_match` means none survived and `invalid` indicates an unusable experiment. The batch continues and exits nonzero for any unresolved input. The optional profile directory independently checks documented counters, without breaking ties. A match cannot establish meaning, storage width, reliable slot selection or support for other versions. Check independent documentation or source and collect fresh evidence after changing a hypothesis.

## Verify actual Guide results

For existing TSV profiles with steps, use the second command above. Supply a `pages` map from every observed label to an independently expected exact heading, or `-` for no live page. Negative controls always expect no page. This command skips discovery, reads all profile fields from the captures and replays the values through the native C++ matcher alongside the repository's regression cases. It fails on a missing or out-of-range field, a wrong heading or a failed catalog test. It does not exercise the renderer, custom C++ readers or the full handheld.

Review the mappings and write the steps independently before packaging. No command installs a candidate, edits a save, publishes a capture or downloads gameplay data. Dispose of the private session directory after review.

## Turn observations into native Guide drafts

A firmware route links a reviewed memory field to a page in a local walkthrough. The same C++ reader runs in the replay test and the launcher. The example below assumes the experiment above and a private directory named by `$prose` containing the proposed FORC.walk. Its metadata must name FORC under `# codes` and FORC-1 under `# live`. A single book may list several releases. Give each tracked heading a unique single-token key. Use a dash for pages meant only for browsing.

Place `samples.steps.json` beside `samples.json`. Label the expected first visible instruction and completion mark independently of discovery. For example, if the two chapters start with these lines, use

```json
{
  "0": {"next":"Move the basket with Left and Right."},
  "6": {"next":"Stars now fall faster."}
}
```

Each label can also declare an array of decimal event numbers under `events`. A book with `# progress start|0|1|2` retires its first direction on event 0, its first two on event 1 and shows completion on event 2. Set `done` to true when the selected chapter should be checked. Completion alone does not choose a new chapter. Negative controls always require no live match. A single-bit observation alone cannot rule out menus.

```sh
c++ -std=c++17 -O2 -Iui/src tools/folio/test-route-reader.cpp -o "$work/replay"
python3 tools/folio/progress-lab.py --profiles "$prose" --replay-route "$work/replay" \
    --draft "$work/review" "$work"/*/samples.json
```

Each manifest needs a unique surviving field. A mismatch, unresolved tie or existing output blocks that draft. The batch keeps checking other games and reports a failing exit code for any unresolved input. For a separately documented counter, `--known-field 'Stars caught'` explicitly tests a named field in the existing release TSV. This path reports its source as an existing counter. It cannot establish a unique discovery. Omit `--draft` to test an existing multi-field route against captures. Independent labels, clean holdouts and review of the proposed walkthrough are still required. Use only a trusted local test executable.

### Route files

* The first line of CODE-REV.track is `game CODE REV`. Firmware files have a 64 KiB limit. Do not ship a competing TSV or custom reader for the same release.
* Each `field HEX_ADDRESS OFFSET WIDTH MASK` reads a little-endian value. With offset -1 the address is direct. An offset from 0 to 255 uses a single aligned guest pointer. The reader checks its target again each poll. Width is 1, 2 or 4 bytes. Masks and expected values are decimal.
* Each `page KEY VALUE ...` has a value or a wildcard `*` for every field. Require at least one test. Cover every tracked key. Conflicting matches clear the active page. Independent `event BIT FIELD_INDEX VALUE` rows use zero-based field indices. A match sets that bit in the current sample only.
* A discovery draft handles one field. Combine reviewed scene guards and additional fields in the private review copy when necessary. See AMCE-0.track and AMCP-0.track. Replay the combined file with menu, transition, rewind and restart observations. Tests compare the selected heading, first remaining direction and current completion mark. Check other marks, scrolling and graphics separately.

After review, include only the walkthrough and per-release rules in the firmware source. Run `python3 tools/folio/walks.py --write` and the source tests. The handheld uses read-only local data. It needs neither a connection nor gameplay downloads. A rendered fixture proves UI behavior only.
