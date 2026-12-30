# English DS Companion batches

These are archived host tools. Current Folio DS images ship only the [optional Pokémon companion](FOLIO-COMPANION.md).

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

## Room, event and collection guides

These are bundled read-only guides. A live declaration enables an experimental suggestion for the exact edition. Other revisions can use the manual pages. No gameplay download is needed. The sources in the guide headers document the route or the proposed field layout. A database label is a research lead. It cannot verify the normal behaviour of a running game.

| Cartridge | Automatic guidance | Manual coverage |
| --- | --- | --- |
| AMHP revision 1 | Single-player rooms 27–92. No inference of first visit or boss completion. | AMHE and AMHP share a route through the eight Octoliths and final battles. |
| TADE and TADP revision 0 | First stage with missing medals. A tick requires every low medal bit in that stage. | All 43 stages, rainbow medal locations, four island bosses and Necrodeus. |
| ANWP revision 0 | First unchecked event across 15 groups of 3, 6 or 4 events. Ignore unused slots. | Chapter checklist and rival order. A rival win is a separate result. |
| ASNP revision 0 | First incomplete board in the open set. Reject impossible set sizes and flags outside it. | Board paths for 1–32 and 51–60. All other boards get a solving method. |
| CS3E and CS3P | Manual | Grand Prix order for all six cups. No mission detection. |
| YMYE and YMYP | Manual | Main four Ages and the Atrus ending. No Rime or alternate ending guide. |

The Metroid reader follows [MphRead](https://github.com/NoneGiven/MphRead/tree/26cd8a6fe93dc5e525d1a1bb304fe96001111e55/src/MphRead). See Memory.cs for amhp1, MemoryClasses.cs for GameMode and RoomId, Formats/Formats.cs for SinglePlayer and Metadata/Rooms.cs for the room index. This mapping uses only AMHP revision 1. The US release remains manual.

The other proposed layouts use [DS database metadata](https://github.com/libretro/libretro-database/tree/12c21cf79f1e/cht/Nintendo%20-%20Nintendo%20DS) for individual wins, puzzle availability and medal sets. The Kirby capacity pattern matches both regional tables against 43 stage descriptions. That correspondence does not establish which individual bit is the rainbow medal. An empty event or medal array has no reliable loaded-game marker, so it leaves the player on manual pages. Polarium directions count the grey border and were checked by simulating each stroke on a published grid. The comparison does not verify the retail edition's board layout.

For retail validation capture a new file, partial play, an out-of-order win, a reload of an older file and a title/menu scene for each supported version. For Metroid also test multiplayer and repeat visits. For Kirby check changes after leaving a stage. For Polarium cross a ten-board boundary. In Most Wanted check an event and its rival separately. Keep the independent labels and samples private.

## Compile a batch from structured sources

The following command regenerates all reviewed routes, the read-only layout table, the
native catalogue and the offline coverage checker. Run from the repository root.
The optional database argument names a local copy of the [DS metadata
directory](https://github.com/libretro/libretro-database/tree/12c21cf79f1e/cht/Nintendo%20-%20Nintendo%20DS).
Use the pinned version to check all field locations and labelled endpoints.

    python3 tools/folio/walks.py --write --database "/local/Nintendo - Nintendo DS" \
        --batches /private/nds.dat /private/new-inventory

Without arguments, walks.py checks generated output against the committed route
facts and layout list offline. No database, game or network connection is needed
on the handheld. Local source checks exercise the compiler, native reader and
synthetic replay fixtures. Keep those separate from labelled gameplay evidence.

The audit checks every database file for supported structures and reports every
inventory code. Punctuation and language differences are ignored during name
search. The label count is a triage aid. Some labels refer to player levels,
scores or inventory. A title match cannot activate a reader. A zero count says
nothing about data outside the patterns searched. Only approved code and
revision bindings in tools/folio/routes/readers.txt can turn on tracking.
Those lines contain reader kind, code-revision, table base in hexadecimal and
exact database filename without the extension. No database instructions are run.

Use a .route file per shared set of facts. Start with a # codes line followed by
one or more # source links. Each page has a heading and three steps. Use page for
manual pages, stage for an ordered level, zone for two acts and a boss, missions
for six athlete objectives, and circuit for an event sequence. Use phase and end
for separately evidenced milestones. See the three committed examples for field
order. The compiler validates counts and emits page keys and completion markers.
New data layouts need a reviewed reader, negative tests and independent evidence
before they can be considered verified. Keep prose original and cite the sources.

| English editions | Offline route | Experimental suggestion |
| --- | --- | --- |
| AYWE, AYWP rev 0 and 1 | 40 normal levels and 10 optional levels, including final castle routes | First unmarked main level, then Secret, then Extra with the requisite world score. Scores 1 to 101 are interpreted as 0 to 100 points. |
| AY9E, AY9P rev 0 | 96 mission objectives, 16 circuits and their event order | File 1 only. The two star patterns overlap for 16 bytes. Count star bits and suggest base missions or a rival. Never infer which character, active file or circuit was selected. |
| ASCE, ASCP, ASCJ rev 0 | Sonic's seven zones and bosses, with manual Blaze, emerald and endgame tips | First missing Sonic score, plus separate totals for both characters. A score does not establish story completion. The Japanese release explicitly lists English in the inventory. |

For Yoshi compare zero-point clears, partial scores, perfect scores and locked
optional stages against the map. For Mario & Sonic compare files separately,
especially out-of-order missions and final stars. For Sonic Rush compare the two
stories and repeated acts. Check menus, cold starts, idle sessions and reloads in
both emulators. Blank or rejected samples leave the route available for browsing.

## Generate selection readers and Guide books

The batch audit also emits `candidates.jsonl`. This indexes potential selectors,
mirrored selectors and regular arrays in a local Libretro DS database. It only
parses metadata. It never executes codes or modifies game memory. A label can
describe a test menu, a score, an unlock or even a background. A name match
cannot tell us which.

- Inspect each candidate's meaning, cartridge and revision. Reject ambiguous
  or conflicting values. Keep arrays in the audit until their semantics are known.
- For a reviewed selector, pin the source record and complete table in
  `tools/folio/routes/tables.json`. Map labels to page keys in a single walk.
  Use an empty string for ignored values including zero. Add `# selection` and
  the exact `# live` release. Run the existing batch command with `--write`.
  It rechecks the DAT, rediscovers the pinned fields, and generates read-only
  tracks. Multiple values may lead to one page. Mirrors must agree on all bytes.
- ANOP rev 0 suggests only chapter three, the epilogue and the ending. AP2P
  rev 0 suggests six pinball tables. Impact Crater has value zero and stays
  manual. AL8E and AL8P rev 0 have distinct widths, addresses and level maps.
  All four are experimental. A selection never marks a chapter complete.
  Check menus, retries, loading, chapter changes and revisits on both emulators.

The following command regenerates five review copies from 47 pinned revisions.
Run on the development machine with new output and a writable cache. Omit
`--fetch` for a fully local rebuild from cached MediaWiki JSON.

    python3 tools/folio/wiki_routes.py tools/folio/routes/chapters.json /tmp/folio-wiki-cache /tmp/folio-books --fetch

Chapter order and edition applicability come from the reviewed manifest. The
importer strips images, tables and templates, reflows text and refuses unresolved
markup or oversized books. Compare the drafts with the sources before packaging.
Some source sections are incomplete. ANOP includes quizzes, AKDP includes story
and X missions, ACHP runs from Hometown Prairie to the final battle, AFFP
covers the DS story route with some version comparisons and ASEP covers early
areas and quests only. Do not treat these as exhaustively checked solutions.

The adapted guide texts in ANOP, AKDP, ACHP, AFFP, ASEP, YQUJ and YVIE are by StrategyWiki
contributors, abridged and reformatted for Folio. They are distributed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Individual
revision links are in each book and source IDs are in the manifest. Keep these
credits with the texts. No wiki images, raw cache or network client is needed
on the handheld.

YQUJ, YQUE and YQUP follow the main plot through the direct route to Lavos. YVIE and
YVIP share a remake guide through the epilogue. These guides omit optional
activities. The shorter GameFAQs-based books focus on missions or objectives.
For example, AY7E covers single duels. The Nintendogs editions share care
and contest instructions. All of these use manual page navigation.

## Video references for review

Run this on a workstation with the coverage CSV from faq_catalog.py, the
matched TAS submission CSV and the directory of TASVideos API pages.

    python3 tools/folio/video_references.py coverage.csv matched.csv metadata archive.json videos.csv --fetch --samples previews

Omit `--fetch` to reuse the Archive search and omit `--samples` for fully
offline matching. Sampling uses Pillow and a new private directory. The tool
checks three available thumbnails per longplay when possible, using the
Archive digests. It lists YouTube URLs from published DS recordings with
matching submission IDs and frame counts. Check the actual edition and
scene before using any lead. Edited videos and speedruns can skip objectives.
A video cannot establish a RAM location. Use independently labelled,
revision-matched local captures for reader verification.

To cross-reference every batch with StrategyWiki and the public LiveSplit
catalogue, run this on a workstation after the batch audit.

    python3 tools/folio/source_leads.py /private/results /tmp/folio-leads /tmp/leads.csv --fetch

Use a new directory for a refresh or omit `--fetch` to reuse a cache. This only
queries public metadata. Local inventory and title matching stay on the machine.
The report links to possible sources. It does not download or execute scripts,
change firmware, infer DS compatibility, or treat a wiki stage as proof of a
complete walkthrough. Distinct games can have the same name across platforms.

## Reference search and replay audit

Run the entire audit on a development machine. Use the previous English CSV
as the baseline for the reference report. Output and fetched metadata need
new directories. Omit `--fetch` to reuse the cache with no network access.

    bash tools/folio/audit-companion.sh /private/nds.dat /private/metadata /private/previous/english.csv /private/sessions /private/index /private/output --fetch

The public inputs are the DS category pages at GameFAQs, SuperCheats' guides
index and IGN game identifiers from Wikidata. Title matching is local. A
GameFAQs FAQ may cover only one mechanic. A SuperCheats match can be for
another platform. An IGN game ID does not establish that a guide exists.
Review title, platform, edition and language before authoring original text
from facts. Keep downloaded HTML, captures, games and user files out of git.

- `references.csv` covers codes missing at baseline. It records the current
  guide status and source leads. The handheld has no dependency on the sites.
- `test-source-matrix.py` exercises the compiled reader using pinned addresses
  and synthetic replies. It tests all binary unlock patterns, broken mirrors,
  unmapped byte values, higher bits, bad revisions, truncated replies and
  recovery. This can identify a compiler or reader error even without a game.
  It cannot prove that the source labels describe normal gameplay.
- `replays.csv` uses separate `BananaDS/CODE-REV` and `SuperDrastic/CODE-REV`
  directories below the session root. Each contains `samples.json` and
  `samples.steps.json` as above. Large datasets may use one level of named
  subdirectories. Each set needs repeated training labels, held-out labels
  and a negative example such as an unrelated menu. Supply the first step
  as displayed, including the joined paragraph for prose pages. Collect
  independent sessions with reloads, backtracking and alternate saves.
  Each emulator must cover every keyed heading. Duplicate observations are
  rejected across datasets. Directory names alone cannot authenticate capture
  origin. A replay pass only describes these examples and does not test hardware.
- Missing readers, partial evidence and readers needing their own native
  tests cause a nonzero audit result. Nothing is promoted or installed.

AS2X rev 0 uses a contiguous prefix of 13 chapter unlock bytes. An empty,
nonbinary or discontinuous pattern has no suggestion. The last unlocked
chapter can differ from the one being played. YAAE rev 0 suggests only
28 documented fifth rounds. The metadata is a starting-stage selector,
not evidence of a completed quest. W', X' and Y' have no corresponding quests
in the reviewed sources. YAAP remains manual. The stage facts in
`routes/YAAE.quests` give the round, target, quantity or rescue, limit and
unit. The per-game guide files cite the references used. AYAP and AL2E/AL2P
have manual routes. Test slots and carried map items are ambiguous signals.

### Check guide listings and replay inputs in bulk

On a development host use the reference CSV from audit-companion.sh and
the inventory CSV from replay-sources.py. Both commands below work from
previously downloaded metadata or recordings when --fetch is omitted.

```sh
python3 tools/folio/capture_batch.py references.csv inputs.csv movies capture.csv --fetch
python3 tools/folio/faq_catalog.py references.csv listings.jsonl coverage.csv --fetch --recordings capture.csv
```

A full listing is a candidate in the DS section of the same game page.
Check its actual scope, edition, language and ending. Some indexes include
console versions or collectible lists. To compile many reviewed manual
routes at once, add `--compile reviews.json new-directory` to faq_catalog.py.
Supply a JSON array. Each record has a codes array, source URL from the
candidate column, review set to "original DS main route", and pages (arrays
of heading and three original instructions, each up to 80 ASCII characters).
Review is an author's attestation. The compiler checks structure, rejects
duplicate codes and produces drafts outside the OS. Review against game
facts before packaging. YLKE and YLKP have an 18-page manual main route,
with no live stage claim.

For optional playback add `--play local.json --out new-private-dir` to
capture_batch.py. Use an isolated disposable host with Pillow, a display
and dedicated BizHawk installs. Only use trusted local executable paths.
The config has two objects, games mapping codes to paths of your local
.nds files and players mapping exact emulator strings from the report
to executable paths. Only matching cold-start input movies are eligible.
The runner copies the game to scratch and requests 32 evenly spaced RAM
samples with a screenshot on each side. A failed run may leave a partial
directory. Use a fresh output directory for a retry. Keep all data private.

Playback integration needs validation on each real player version. Inspect
the screens for desync and label independently before import-replay.py.
A speedrun may skip required sections. Even complete BizHawk runs cannot
replace separate BananaDS and SuperDrastic replays for verify_releases.py.

## Local reference books

Use only text you are authorised to store and reflow on your own device.
Keep private books outside the repository and all shared images. Local
books use the Guide tab only when there is no matched route, starter,
live guide or adjacent note. The reader never interprets a book as code or
as evidence of player progress. It checks the cartridge code and page
count. It accepts up to 32,768 pages and 8 MiB per book. Input is UTF-8 text.
The compiler normalises typography and whitespace for the DS font. Diagrams
and tables that depend on spacing need separate review.

    python3 tools/folio/personal_books.py manifest.json new-private-library

The manifest is a JSON list. Each entry has a file path in `file`, its
SHA-256 in `sha256` and an array of independently matched cartridge IDs in
`codes`. Use a fresh output path. The compiler checks that the normalised
text on the pages reconstructs the entire normalised source. That test
cannot determine whether the author finished the route.

The old private book importer is available in the
[archive](https://github.com/Goku039/FolioDS/tree/archive/generic-companion).
Current private image builds use `--private` after the four normal arguments.
Use fresh output and payload directories. This mode skips update packaging
and does not import books.

## Capture exact replay frames

    python3 tools/folio/capture_batch.py references.csv inputs.csv movies new-report.csv --library local-games --play local.json --out new-session

The local library option scans .nds files without following directory links.
The code and full SHA-1 must agree with an eligible recording. No filenames
are sent. Paths in the optional games map still work. The players map must
point to trusted installations of the exact replay versions. The optional
frames map uses submission IDs as strings. For example,
`"frames": {"123": [600, 624, 8500]}` schedules three RAM captures paired
with screenshots at the frame before and after each. Use 1 to 64 ordered
integer frame numbers at least three apart, starting at frame three or later.
Without specific frames, sampling is evenly spaced. These numbers refer to
the input recording. Align any public video independently before selecting
frames. Reject edits, desyncs and unsupported releases. Keep all capture
files private and verify the visual labels with another independent run.

## Community recordings and paired screens

Run the developer tool outside the handheld. Use a private directory for
the cache and each new report. Python 3 and Pillow are required for states.
The English CSV and No-Intro DAT are the same inputs as replay-sources.py.

```sh
umask 077
python3 tools/folio/community_evidence.py nds.dat english.csv cache review-01 \
  --state 'ARYP=Rayman DS' --state 'ABUP=Jungle Climber' \
  --game 4344 --per-title 6 --fetch
```

Repeat --game for TASVideos UserFiles game numbers. The tool reads the listed
DS input files on each game page. Repeat --state with the expected cartridge
code and a literal filename fragment. The tool samples evenly across matching
single-state members of the [DeSmuME collection](https://archive.org/details/desmume-save-states)
for 0.9.6 through 0.9.9. Omit --fetch to use only local cache entries.
Source websites can change layout. A missing match does not establish that
a recording is unavailable.

The tool parses bounded data records without executing saves. In evidence.csv
a paired screen row records a code and revision from the RAM header, a build,
a RAM digest and the digest of the RGB pixels. Review the 256 by 384 PNG next
to the 4 MiB RAM file with the same stem. Both come from one state. A mirrored
header alone cannot establish the exact ROM or prove the screen is current.
Menus, transitions, cheats, stale displays and repeated runs require review.
Never commit, ship or load public snapshots into the user's game.

For exploratory byte counters, label visible readings by RAM digest in a
private JSON object. Inside tools/folio, call `community_evidence.survey`
with the report Path and the decoded object. It checks the paired files
and returns matching offsets relative to DS main RAM. Check at least three
different readings. This is a shortlist only. Require separate runs,
negative controls, repeated observations per label, and validation with
progress-lab.py before considering runtime changes.

Input rows use the movie header and English edition catalogue. The SHA1 in
a match description is the catalogue target. Older BK2 headers can carry MD5
and DSM serial plus CRC32 is weaker still. A matching label does not establish
synchronization. Do not feed community uploads into the trusted playback
queue. Obtain independent edition and synchronization evidence first.

### Survey the complete DeSmuME archive

Run `python3 tools/folio/state_archive.py archives english.csv new-output --fetch --screens`
with Python 3.11+, Linux libarchive.so.13 and Pillow. Supply the English catalogue
with a Code column. Allow about 3.1 GB for the five pinned archives plus room
for previews. Omit --fetch for local archives or --screens for hashes only.
Keep the output private. Each run needs a fresh output directory.

The survey verifies published archive checksums and state counts, includes
multi-digit slots and checks embedded cartridge identifiers, RAM and display
data. Only a complete run produces states.csv. A review row is a candidate
observation. Independent gameplay labels and revision-specific replay tests
are still required before enabling automatic tracking.
