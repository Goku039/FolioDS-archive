# English DS Companion batches

Generate a local work list from a ClrMamePro Nintendo DS DAT. Use a fresh output directory.

    python3 tools/folio/english-batches.py /private/nds.dat /private/queue

The tool needs metadata only. It never fetches games, opens saves or contacts a service. English includes multilingual releases that offer English. The two sources of eligibility are an explicit English language tag in the DAT and an exact code and release name in `tools/folio/english-editions.txt` for known English editions with missing language metadata. Keep additions to the latter list specific to the edition. A sales region alone goes to review.

- `english.csv` groups up to 25 title families per batch. Matching titles and three-character prefixes suggest candidates for sharing a walkthrough. Check the story, version differences and objectives before adding each full code. A family can span multiple revisions and a game may have several titles.
- `review.csv` holds ambiguous names and possible English releases with insufficient language information. Obvious demo, video and non-English releases, missing identifiers and shared placeholder identifiers are excluded. The count is a working inventory, subject to catalogue gaps.
- Coverage describes the current source tree. Starter guides are short. An experimental reader may detect a location, boss or mission on particular revisions. A reader does not establish walkthrough completeness. Keep the input DAT, edition list and batch size fixed when comparing runs.

## Replay a batch

Use private, independently labelled gameplay captures with separate training and validation sessions. Each directory under `sessions` is named for a full code and decimal revision, for example `ACVE-0`. It contains the progress lab's `samples.json`, referenced snapshots and `samples.steps.json` with the expected next steps. Supply a working directory of reviewed or candidate .walk files with exact code and live revision declarations. Only add a live declaration to the shipped files after reviewing its evidence. Recompile the replay executable after changing any native reader.

    c++ -std=c++17 -Iui/src tools/folio/test-route-reader.cpp -o /tmp/folio-route-reader
    python3 tools/folio/english-batches.py /private/nds.dat /private/results \
        --batch 1 --sessions /private/sessions --profiles /private/candidates \
        --reader /tmp/folio-route-reader

The runner invokes `progress-lab.py` for each captured revision. It probes the native reader for supported puzzle indices, checks existing tracks or tries to discover a new field and replay a draft through the native reader. A missing capture for a code, invalid manifest, absent walkthrough, ambiguous discovery or failed replay fails the batch. Inspect `evidence.csv`. A passing replay covers only the supplied samples and revisions. Neither a draft nor a passing result is automatically installed. Keep raw gameplay data out of git.

## Boss objectives

The three Castlevania guides cite the US memory maps and strategy references in the .walk headers. Revision 0 in normal story mode uses the earliest unfinished tracked boss in the suggested route. Individual flags can be set out of order. Untracked detours and the ending require manual reading. In Portrait of Ruin, [The Creature shares a flag with a regular enemy](https://github.com/LagoLunatic/DSVEdit/blob/d252b04237a1d40c1168f2d487685b6ea08fd73f/asm/por_fix_the_creature_boss_death_flag.asm), so its page stays manual. European editions and other revisions use manual pages. Explorers of Time and Darkness share the main route from Sky, with manual browsing only.

Run `python3 tools/folio/walks.py --write` to regenerate ordered boss profiles and the catalogue. Run `python3 tools/folio/walks.py` to check for drift. The catalogue test exercises every tracked boss combination and the Companion test exercises simulated memory transitions. Confirm on actual gameplay before describing any new layout as verified.

## Check the full catalogue

Replace `--batch 1` with `--all-batches` to run every batch in one invocation. The runner continues past a missing capture or failed replay, writes the results and returns a nonzero exit status if any evidence is missing or invalid. Keep synthetic and gameplay sessions in separate directories and use separate outputs for them.

- `batches.csv` lists the source coverage and replay counts by batch. A code with a failed revision and a missing revision appears in both exception counts.
- `evidence.csv` records the revision, sample count, held-out samples and negative controls. A blank revision on a missing row means that neither a specific revision nor a capture was available. An existing numeric reader declaration requires a capture for each listed revision. A successful replay only covers the supplied evidence.
- The replay command exercises the generic .track reader. The Pokémon, Kirby, Spirit Tracks and other custom readers still have their own tests. A missing generic replay says nothing about their existing hardware support.

## Phantom Hourglass

AZEE and AZEP revision 0 use different addresses for the saved inventory in ARM9 overlay 0. The guide cites the region-specific symbol files, the inventory layout and the save routine. Fifteen saved item flags select the first outstanding objective on a recommended route. A missing initial sword flag leaves the reader unmatched. The Story tab explains that the inventory can lag until an in-game save. The final page selection points to the last descent and makes no claim that Bellum was defeated. Browse the other pages by hand for detours or a different dungeon order.

The tests cover every combination of the fifteen flags for both editions, a missing sword, the wrong revision, restoration of earlier flags and a stale value at the other region's address. Retail gameplay checks remain necessary for save timing, switching slots and menu transitions.

## Professor Layton

The eight English guides include a short story route and an entry for each numbered puzzle in the four DS adventures. Entries include hints, first moves and some solutions. They do not give every move of every sliding puzzle or cover every side activity. Each file cites the corresponding walkthrough index. Keep US and UK variants separate. BLFE and BLFP are additional curated editions, which can change the batch boundaries.

For revision 0 of YLTE, C3JE, C3JP, BLFE and BLFP the Companion can suggest the lowest numbered puzzle found but still open. This may be an older optional puzzle. Separate story pages stay manual. A5FE, A5FP, YLTP and other revisions use manual browsing. No network or save access is required.

- The table and guard addresses in `ui/src/nds/puzzle_index.h` are experimental. They come from the [DS database](https://github.com/libretro/libretro-database/tree/12c21cf79f1e/cht/Nintendo%20-%20Nintendo%20DS) entries for the puzzle index, solved counts and hint coins. The reader only requests RAM samples.
- For the second game, see [PuzzleData in madhatter](https://github.com/bullbin/madhatter/blob/main/hat_io/asset_sav.py) and [widebrim's puzzle handler](https://github.com/bullbin/widebrim/blob/main/widebrim/gamemodes/puzzle.py). The proposed low two bits distinguish unseen, found and solved. For the third and fourth games the stride is two bytes. The ordering and interpretation of these fields still need independent gameplay confirmation on every edition.
- Blank, conflicting or unrecognised observations leave the guide browsable. The third game must agree with both counters. Hint coin bounds elsewhere are only a plausibility check. Never infer chapter completion from puzzle count.
- The catalogue test exercises all 829 regional puzzle positions. The Companion test uses synthetic memory replies for touch, following an open puzzle, manual browsing, rewinding and revision changes. For these five revisions the batch runner replays the native puzzle reader directly, rejects competing tracks and checks the suggested heading and first visible line. Before treating detection as verified, replay real samples including nonconsecutive discoveries, failed attempts, hint use, a solve, reload and a different file. Check the displayed puzzle number and solved markers against the in-game index.
