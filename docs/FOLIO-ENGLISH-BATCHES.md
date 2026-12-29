# English DS Companion batches

Generate a local work list from a ClrMamePro Nintendo DS DAT. Use a fresh output directory.

    python3 tools/folio/english-batches.py /private/nds.dat /private/queue

The tool needs metadata only. It never fetches games, opens saves or contacts a service. English includes multilingual releases that offer English. The two sources of eligibility are an explicit English language tag in the DAT and an exact code and release name in `tools/folio/english-editions.txt` for known English editions with missing language metadata. Keep additions to the latter list specific to the edition. A sales region alone goes to review.

- `english.csv` groups up to 25 title families per batch. Matching titles and three-character prefixes suggest candidates for sharing a walkthrough. Check the story, version differences and objectives before adding each full code. A family can span multiple revisions and a game may have several titles.
- `review.csv` holds ambiguous names and possible English releases with insufficient language information. Obvious demo, video and non-English releases, missing identifiers and shared placeholder identifiers are excluded. The count is a working inventory, subject to catalogue gaps.
- Coverage describes the current source tree. Starter guides are short. An experimental reader may detect a location, boss or mission on particular revisions. A reader does not establish walkthrough completeness. Keep the input DAT, edition list and batch size fixed when comparing runs.

## Replay a batch

Use private, independently labelled gameplay captures with separate training and validation sessions. Each directory under `sessions` is named for a full code and decimal revision, for example `ACVE-0`. It contains the progress lab's `samples.json`, referenced snapshots and `samples.steps.json` with the expected next steps. Supply a working directory of reviewed or candidate .walk files with exact code and live revision declarations. Only add a live declaration to the shipped files after reviewing its evidence.

    c++ -std=c++17 -Iui/src tools/folio/test-route-reader.cpp -o /tmp/folio-route-reader
    python3 tools/folio/english-batches.py /private/nds.dat /private/results \
        --batch 1 --sessions /private/sessions --profiles /private/candidates \
        --reader /tmp/folio-route-reader

The runner invokes `progress-lab.py` for each captured revision. It checks existing tracks or tries to discover a new field and replay a draft through the native reader. A missing capture for a code, invalid manifest, absent walkthrough, ambiguous discovery or failed replay fails the batch. Inspect `evidence.csv`. A passing replay covers only the supplied samples and revisions. Neither a draft nor a passing result is automatically installed. Keep raw gameplay data out of git.

## Boss objectives

The three Castlevania guides cite the US memory maps and strategy references in the .walk headers. Revision 0 in normal story mode uses the earliest unfinished tracked boss in the suggested route. Individual flags can be set out of order. Untracked detours and the ending require manual reading. In Portrait of Ruin, [The Creature shares a flag with a regular enemy](https://github.com/LagoLunatic/DSVEdit/blob/d252b04237a1d40c1168f2d487685b6ea08fd73f/asm/por_fix_the_creature_boss_death_flag.asm), so its page stays manual. European editions and other revisions use manual pages. Explorers of Time and Darkness share the main route from Sky, with manual browsing only.

Run `python3 tools/folio/walks.py --write` to regenerate ordered boss profiles and the catalogue. Run `python3 tools/folio/walks.py` to check for drift. The catalogue test exercises every tracked boss combination and the Companion test exercises simulated memory transitions. Confirm on actual gameplay before describing any new layout as verified.
