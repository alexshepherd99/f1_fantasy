# data_capture_v2 — Log

## 2026-11-08 — Effort opened

Alex cancelled `data_capture_v1` and opened this effort from the backlog item
*Get fantasy points and prices from BoxBox F1 Fantasy*, which is now off
`BACKLOG.md`. The reason is the input route. Instead of typing points and
prices in by hand, as v1 chose on 2026-07-30, they come from BoxBox F1
Fantasy's published JSON.

Scope decisions taken:

- **The move to long-format CSV carries over from v1**, so the fetcher writes
  into a store whose changes can be reviewed as a git diff.
- **`f1_fantasy_archive.xlsx` is the golden source for the history it already
  holds.** Alex's historical analysis must not break, so BoxBox only adds new
  races and the migration has to reproduce the workbook exactly.
- **Both Excel workbooks are still removed**, as v1 planned after the
  2026-09-29 security review. Alex confirmed the two:
  `f1_fantasy_archive.xlsx`, and `test_expected_values.xlsx` (the derivation
  test's expected values, which becomes a text fixture first).

Both BoxBox files were downloaded once and compared against the archive with a
throwaway script. What it found is in `requirements.md`, under *What BoxBox
provides*. In short:

- Every 2026 driver result matched the archive, and so did constructors for
  races 1–3. The rest of the constructor results were not compared.
- There is no price for each race, only the current one, which matched the
  archive's latest race. So prices have to be fetched every race weekend, and
  a missed weekend cannot be filled in later.
- Alex doesn't know what BoxBox's `starting_price` is. It does not match the
  archive's race-1 prices, so it is not used.
- BoxBox numbers 2026 races by calendar round, skipping the two that were
  cancelled, where the archive numbers the races that were held. The fetcher
  maps one to the other.

One thing v1 did not account for: reading the CSV means either editing
`import_data/import_history.py`, a core module that needs Alex's agreement, or
adding a new loader beside it. That is listed as an open question.

`plan.md` is deferred until the open questions in `requirements.md` are
answered.

## 2026-11-08 — Loader rewrite, run cadence and failure handling settled

Alex answered four of the open questions:

- **`import_history.py` is rewritten in place.** This is a granted exception
  to the core-module rule, on condition that very careful checks prove the old
  data and behaviour are preserved. `requirements.md` now proposes those
  checks under *Checks on the loader rewrite*: identical loader output for
  every season, identical derivations, an exact re-simulation of
  `backtest_v1`'s P2PM rows plus a 2026 replay, and the integrity checks still
  failing where they fail today. That is the bar set for the `StrategyBase`
  DRS helper. The checks are agreed with Alex before any data or loader code
  changes.
- **The fetcher runs once per race weekend**, a few days after the race,
  writing that race's points and the next race's prices. When BoxBox updates
  after a race is not known, so the fetcher must detect files that have not
  been updated yet rather than write stale numbers.
- **Wrong or late BoxBox data fails loudly**: nothing is written, and the
  exit is non-zero.
- **Re-runs must correct earlier captures**, because a driver can be changed
  unexpectedly, close to a race weekend, after that race has been captured.

Who gets a row in a race is not settled. Alex asked for a historical analysis
of the BoxBox files first, focused on mid-season driver changes. That is now
chunk 5, ahead of the fetcher (chunk 6). BoxBox serves only the current files,
so where older versions come from is a new open question. How to detect
not-yet-updated files is another, and the same analysis should inform it.

Alex also asked whether the workbook could be recovered after deletion. It
can, byte for byte, from any earlier commit. `requirements.md` now says so and
commits to recording the recovery commit in this log at deletion.

The scope wording on the golden source was tightened. BoxBox never changes a
value the workbook holds. The one gap it fills is 2026 race 20's points,
which the workbook holds as zero placeholders. The earlier wording ("only adds
races") would have stopped that.

## 2026-11-08 — Weekly BoxBox copies, and zero points dropped

**Weekly copies.** BoxBox serves only the current files, so the analysis of
mid-season driver changes needs copies saved over time. Alex chose to save
both files every week from now on, into `outputs/boxbox/<YYYY-MM-DD>/`, which
git ignores. The download made when the effort opened is the first copy
(`2026-11-08`). Until the fetcher exists and saves its own copies, they are
saved by hand with the command in `requirements.md`. A web archive might hold
earlier versions, but that has not been checked.

**Zero points.** The workbook's zero points for a race not yet run are a
workaround for a limitation in today's code, not data. Alex is happy for the
CSV to leave them out. The checks on the loader rewrite are unaffected, as
they compare what the loaders return rather than the files. Whether callers
still need the zeros, and so whether the loader has to fill them in, is a new
open question.

## 2026-11-08 — Plan written

`plan.md` has eleven steps and one gate. Steps 1–5 move the archive to CSV and
are planned in detail. Steps 6–11 are the BoxBox analysis and fetcher, only
outlined until the analysis is done. `requirements.md`'s chunk list now points
to the plan, and each open question names the step that settles it.

**Workbook survey.** A read-only scratch script surveyed every sheet of
`f1_fantasy_archive.xlsx` to decide the CSV layout:

- No duplicate assets, no all-empty rows or race columns, and every cell is
  numeric.
- Each season's Points and Price sheets list the same assets and agree on
  which cells are empty when paired by name. But they list the assets **in
  different orders** in every sheet pair except 2026 drivers. Today's loader
  returns rows in the Points sheet's order, because it merges price onto
  points.
- The loaded types differ by asset: constructor points are integers and
  driver points floats, since only driver sheets have gaps. Prices are floats
  throughout.
- 2026 race 20 holds the placeholder zeros: 22 driver rows and 11
  constructor rows.

The plan's proposed layout follows from this. The CSV rows are grouped by
asset in the Points sheets' order, so the new loader can return exactly
today's frames, row order included, rather than "the same after sorting".
Order can reach the LP solver, as the 2026-09-18 hash-order fix showed, so
matching it is cheaper than proving it does not matter. The cost is that a
race's lines are spread through the file rather than in one block, though
they are still the only lines that change.

Other planning choices:

- **No separate step for the ignored `fn`.** `data_capture_v1` put fixing
  `load_archive_data_season`'s unused `fn` first. No test or caller passes it
  except `fast_f1/signal.py`, which passes the default, so it blocks nothing
  today. The rewrite in step 4 fixes it, with a test.
- **The expected-values fixture goes first.** It is the smallest conversion
  and independent of everything else. Only its two `Expected` sheets are read,
  so only those are converted. The `Actual` sheets stay in git history.
- **Conversion waits for a quiet window.** Alex keeps editing the workbook by
  hand after each race until step 5, so steps 3 and 4 are done between two
  race-data updates from a recorded workbook commit, and are redone if it
  moves.
- **The analysis waits for the end of the season.** Copies from Brazil to Abu
  Dhabi give about five. They may contain no driver change, so step 6 also
  checks a web archive for older versions.
- **The first real run is likely 2027 race 1.** Only three races remain
  after Brazil. If so, the first real run is also the fetcher's first new
  season, which Gate 1 notes.

## 2026-11-08 — Correction: why row order matters

The entry above says row order "can reach the LP solver". It cannot. Since the
2026-09-18 hash-order fix, `StrategyBase.get_team_selection_dict` sorts assets
by name before the LP variables are built, so the order of rows in the data
does not reach the solver.

Row order does still matter, in a different place. `races/first_picks.py`
lists starting teams with drivers and constructors in data order, and
`backtest/sample.py` draws its seeded sample by position in that list
(`band.sample(n, random_state=seed)`). Reordered rows would make the same seed
sample different teams, so results would no longer match the stored ones,
and nothing would raise an error.

The layout is unchanged: keeping the Points sheets' order is still what lets
the loader return exactly today's frames. The reason in `plan.md` is
corrected. This was established by reading the code, not by running it.
Alex caught it by asking what the claim meant.

## 2026-11-08 — Step 1: derivation fixture converted to CSV; workbook removed

`tests/test_derivations.py` now reads its expected values from
`data/test_expected_values_2023.csv` and `data/test_expected_values_2024.csv`.
These are the workbook's `2003 Expected` (22 rows × 16 columns) and
`2004 Expected` (24 × 6) sheets, with their column names unchanged, typos
included, so the test's only change is where it reads from.
`data/test_expected_values.xlsx` is removed, and can be recovered at
`2f0cda9`. The two unused `Actual` sheets were not converted and exist only
there.

Red first: with the test pointed at the CSV paths, it failed with
`FileNotFoundError` on the 2023 file and the other three derivation tests
passed. It went green once the files existed.

**Data check.** The converter and the check were separate throwaway scripts.
The check reads the workbook through openpyxl rather than pandas, and reads
each CSV both as text and through `pd.read_csv` as the test does. It found
every cell equal, blanks as blanks, and the `read_csv` frames exactly equal
to the old `read_excel` frames, dtypes included. It was shown able to fail on
two damaged copies, each giving a non-zero exit:

- one ppm value changed in its fifteenth significant digit;
- one blank filled with a number.

pandas' default CSV reader reproduced every float exactly, so the test needs
no special read options.

`README.md` names the new files. Suite: 594 passed. Only the derivation tests
were run before the change, not the full suite.

## 2026-11-08 — Step 2: layout and checks agreed

Alex agreed the CSV layout in `plan.md` and the checks in `requirements.md`
(*Checks on the loader rewrite*) as written. Both now read as agreed rather
than proposed, and the layout is no longer an open question.

Alex wants steps 3–5 done tonight. The workbook is committed and unchanged,
and Brazil's results are not in it yet, so tonight is a valid window for the
conversion, as long as the workbook is not edited until step 5 lands. After
that, Brazil's points and the Las Vegas prices go into the CSV instead.

Hand-entry into the CSV is the cost of that order. A race's lines are spread
through the file, and saving it from a spreadsheet app could reorder rows or
reformat numbers, which is what the layout exists to prevent. Suggested
instead: until the fetcher exists, a session enters each race from the saved
BoxBox copy and Alex reviews the diff. That has not been decided yet.

## 2026-11-08 — Step 3: archive converted to CSV; "before" state captured

`data/f1_fantasy_drivers.csv` (1,840 rows) and `data/f1_fantasy_constructors.csv`
(920 rows) hold the archive in the agreed layout. Nothing reads them yet. They
were converted from the workbook at `7a0856e`, its last commit (2026-11-06,
the CAM-for-HIR switch at Haas before Brazil). The working tree was clean.

The driver file is 316 rows shorter than the loader's 2,156-row grid. Those
are the empty pairs, which are now absent rows. The constructor file matches
the grid, since no constructor misses a race. All 33 of 2026 race 20's
placeholder zeros are empty points. The converter asserted that each was 0
before blanking it.

**Data check.** A separate throwaway check read the workbook through openpyxl
and the CSVs through the `csv` module, so it shared no code with the pandas
converter. For every workbook cell pair it checked:

- that an empty pair has no CSV row;
- that every other pair has exactly one row with equal points and price, each
  in its shortest form;
- that the placeholders are blank;
- that the CSV has no extra or duplicate rows;
- that the row order is season, then asset in Points-sheet order, then race.

No problems. One bug in the check itself was found and fixed first:
openpyxl's read-only mode drops trailing empty cells, so short rows had to be
padded to the header's width. It was then shown able to fail on five damaged
copies of the driver file, each giving a non-zero exit and naming the fault:
one price changed, one row deleted, two rows swapped, one placeholder filled
with 0, and one price written `27.0`.

**"Before" state**, saved to `outputs/data_capture_v2/before/` (not committed),
from a throwaway script that runs the committed code:

- both loaders' output for every season and both asset types;
- `helpers.load_with_derivations` for every season;
- two 2026 replays through `run_single_team.run_for_team` with
  `StrategyMaxP2PM` (not its `__main__`). One is the live configuration from
  race 20, which re-solves nothing. The other is the full season from the
  race-1 line-up, which re-solves races 2–20.

The back-test "before" is the P2PM rows already stored in
`outputs/backtest_v1_results.parquet`. If step 4's re-simulation matches them,
that is equality with the code before the change. Only a mismatch would need a
fresh run on the old code to tell the two apart.

## 2026-11-08 — Step 4: the loader reads the CSVs

`import_data/import_history.py` now reads `data/f1_fantasy_drivers.csv` and
`data/f1_fantasy_constructors.csv`, under the core-module exception Alex
granted for this effort. What changed:

- **New `read_archive_file`** reads one file and rejects it if its columns
  are not exactly the expected ones, if a season/race/asset appears twice, or
  if a row has no price.
- **`load_archive_data_season` rebuilds the old shape.** It builds every
  asset against every race of the season, in file order, with empty points
  and price where there is no row. It fills 0 points for a race not yet run,
  and gives the old types (constructor points as integers).
- **Removed:** the Excel functions, `convert_data_sheet`, `load_archive_sheet`,
  `get_archive_sheet_infos` and `merge_sheet_points_price`, along with
  `DataSheetType` and `ArchiveSheetInfo`.
- **Unchanged:** the three `check_*` integrity functions, `get_id_cols`, and
  both loaders' names and signatures. Two of the check functions differ from
  `HEAD` only in trailing spaces removed from one blank line each. The editing
  tool will not write a whitespace-only line, so that difference stays.

**`fn` now names a directory**, the one holding both CSVs, since one argument
has to locate two files. `fast_f1/signal.py` passes one archive argument for
both asset types, so this keeps its call working unchanged. The module constant
is now `_DIR_ARCHIVE_INPUTS = "data"`, and `signal.py`'s import and default
were renamed to match. `fn` was ignored by the old loader, and is now used,
which the fixture tests rely on.

**Red first.** Ten new tests went into `tests/test_import_history.py`, using
fixture CSVs written to `tmp_path`. Nine failed against the old loader, which
ignored the fixture path and read the real workbook: wrong shapes and values,
and no `ValueError` on malformed files. The tenth, an unknown season raising
`ValueError`, already passed, as the old loader raised on the missing sheet.
It is kept as a guard rather than claimed as new behaviour.

**Tests removed or rewritten.** The four tests of the removed functions were
deleted from `tests/test_import_history.py`, and its `check_*` tests are
untouched. `tests/test_archive_integrity.py` now loads each season through
`load_archive_data_season` before running the same three checks on the real
archive.

**The agreed checks, all run:**

- **Same data.** Both loaders for every season and asset type, and
  `helpers.load_with_derivations` for every season, compared with step 3's
  "before" pickles by `DataFrame.equals` and by an exact `assert_frame_equal`
  that includes the index. All 16 snapshots were equal.
- **Same results, 2026.** Both replays were equal: the live configuration from
  race 20, and the full season from the race-1 line-up, which re-solves races
  2–20.
- **Same results, back-test.** `backtest_v1`'s P2PM sample was re-simulated
  into a scratch store (seed 1, 500 per band, 2023–25). That is 4,500
  simulations, about 30 minutes. Against the stored P2PM rows there were the
  same 4,500 `sim_key`s with none on either side only, and all 40 columns were
  exactly equal by `DataFrame.equals`. Matching keys means the same teams were
  sampled, which is the row-order risk the layout guards against.
- **Each comparison can fail.** The snapshot comparison caught four doctored
  copies: two rows swapped, constructor points made floats, one replay total
  plus 1, and one derived value moved by one float step. The back-test
  comparison caught one `total_points` plus 1.
- **Same failures.** The integrity checks' own tests are unchanged and pass.
  Run through the new loader on a copy of the driver CSV with one row deleted
  (Leclerc, 2024 race 11), `check_merged_integrity_drivers` rejected it. On
  the real file it passed.

The scratch scripts are not kept, and their outputs are in
`outputs/data_capture_v2/` (not committed).

Suite: 600 passed (594, less the 4 removed tests, plus 10 new). The workbook
is still in the tree, unread. Step 5 removes it and updates `README.md` and
`CLAUDE.md`, which still describe it.

## 2026-11-08 — Step 5: workbook removed; docs describe the CSVs

`data/f1_fantasy_archive.xlsx` is removed and can be recovered at `e40dcfb`.
Its last edit was `7a0856e`. Both Excel-authored workbooks the 2026-09-29
security review flagged are now out of the tree. Their old versions stay in
history, as accepted then.

`README.md`'s input-data section and `CLAUDE.md`'s `import_data/` paragraph
and data convention now describe the two CSVs:

- no row when an asset does not take part;
- empty points for a race not yet run;
- the load-bearing row order, and where a new race's or new driver's rows go;
- the shortest number form;
- not saving the files from a spreadsheet application.

That replaces the null/zero rule. The rule on agreeing a check plan before
editing hand-maintained data (a session memory, not a repo file) was updated
to name the CSVs and say how it applies to a text file.

From here, each race goes into the CSVs until the fetcher exists. Brazil's
points and the Las Vegas prices are the first. Whether that is done by hand
or by a session working from the saved BoxBox copy is still Alex's call.

## 2026-11-08 — Fetcher designed now; the analysis moves after it

Alex wants capture automated as soon as possible. He will check the next
couple of captures against the F1 Fantasy app himself, so that check replaces
the analysis of saved copies as the safety net for the first runs. Step 6 now
follows the build and reviews its rules once copies have accumulated. Steps
7–11 and Gate 1 are rewritten in `plan.md`, with the rules in *How a run
works*. Step numbers are unchanged.

Two checks against the 2026-11-08 copy ground those rules:

- **Every constructor result matches.** All 209 matched the archive, which
  completes the comparison started when the effort opened (driver results:
  437 of 437). That is why a disagreement on an earlier race is a warning, not
  a refusal. There are none today, so a refusal would only block on a future
  correction by BoxBox, and the archive stays the record either way.
- **BoxBox's priced drivers are the next race's line-up.** The 22 drivers in
  `season_summary.json`'s prices are exactly the archive's race-20 line-up,
  with the same prices. That includes `CAM`, entered by hand on 2026-11-06 in
  place of `HIR` at Haas. So "one row per priced asset" reproduces what Alex
  entered. Drivers BoxBox lists with results but no price (`TSU`, `HIR_HAAS`)
  are past seat-holders, and get no row in a new race.

The settled answers to the open questions:

- **Re-runs** correct the target race while it has not been held.
- **The identifier maps** are a fixed constructor table plus the driver code
  from BoxBox's key.
- **A value BoxBox has wrong** is fixed by hand in the CSV, with the fetcher
  refusing anything inconsistent.
- **Golden values:** workbook-era values are never rewritten. The fetcher only
  fills empty points, rewrites races it wrote itself, and adds new races.
- **Stale files** are detected by no price having moved since the target
  race, plus `has_actual` for the target race.

`requirements.md`'s open questions are updated to match.

## 2026-11-08 — Step 7: fetch, save and parse

New package `boxbox/`, starting with `boxbox/source.py`:

- **`download_files`** fetches both files with `requests`, using a generic
  user agent and a 30-second timeout. Any failure propagates. The fetch
  function is a parameter, so tests pass a fake rather than patching.
- **`save_copy`** writes them as received into
  `outputs/boxbox/<YYYY-MM-DDTHHMMSSZ>/`. It refuses a folder that already
  exists, so a copy is never overwritten. This differs from the hand-saved
  `<YYYY-MM-DD>` folders, but both sort by time.
- **`parse_files`** turns them into a `BoxBoxData`: season, `generated_at`,
  rounds with `has_actual`, results per round, and current prices. It raises
  `BoxBoxDataError` on anything the later steps would otherwise misread: an
  unreadable file, a missing field, a non-number, a round listed twice,
  rounds out of order, or the two files naming different seasons.

Shared fixtures are in `tests/boxbox_fixtures.py`. They describe a two-team
2026 season with a cancelled round 3, on the day of a capture, plus a
matching archive.

**Red first, then mutation.** The 14 new tests failed against stubs raising
`NotImplementedError`. For new functions that is the only red available, so
each guard was also checked by breaking it in the finished code. Each
mutation failed exactly the test meant to catch it, and the suite went back
to green after restoring from a copy:

- allowing overwrite;
- ignoring a season mismatch;
- ignoring a repeated round;
- skipping the order check;
- accepting strings as numbers (two tests).

The real 2026-11-08 copy parses: 23 rounds, 19 held, 24 drivers with results,
22 priced, and 11 constructors.

## 2026-11-08 — Step 8: BoxBox mapped to the archive

`boxbox/mapping.py` translates BoxBox's terms into the archive's:

- **`TEAM_CODES`**, a fixed table of the 11 constructor slugs, read through
  `constructor_code`. An unknown slug raises, naming the table to extend.
- **`driver_code`**, the three capital letters before any `_` suffix
  (`HIR_HAAS` is `HIR`). Anything else raises.
- **`round_for_race`**: archive race N is the Nth round BoxBox lists.
- **`results_by_driver_code`**: results keyed by driver code. It raises if two
  BoxBox keys share a code, since their results could then be confused.

Red first: 13 tests failed on stubs, and the table test failed on the empty
table. Mutation, each caught by the intended test and restored green:

- an unknown slug passed through;
- a loose driver code (five keys);
- the lower race bound dropped;
- an off-by-one on the round index;
- a duplicate code overwriting instead of raising.

On the real copy, races 3, 4, 19 and 20 map to rounds 3, 6, 21 and 22
(Brazil), every slug in it is in the table, and its 24 driver keys give 24
distinct codes.

## 2026-11-08 — Step 9: deciding the change

**A note on wording.** Alex asked why the docs said "slug". The step 8 entry
uses it to mean BoxBox's own lowercase team names (`red_bull`), which is web
jargon. `plan.md` and `requirements.md` now say "team name". The code keeps
`slug` as a variable name.

`boxbox/change.py`'s `decide_change` implements `plan.md`'s *How a run works*.
It reads the archive as stored (`read_archive_file`) and BoxBox's parsed data,
and returns a `Change`: complete replacement rows for each race it writes,
plus warnings. Otherwise it raises `CaptureRefused`. Rows of an existing
asset keep its place in the season's order, and new assets go after. It
writes no files; that is step 10.

**Red first.** The 14 tests failed against a stub. Writing the code exposed a
hole in the stale-price rule. A newly listed driver counted as a moved price,
so a swap before BoxBox's price update would have written the old prices as
the next race's. A new test for that case failed (it did not refuse), and the
fix compares only assets priced in both races.

**Mutation.** Nine guards were broken in turn, each caught by its intended
tests and restored green:

- the stale check;
- the workbook guard;
- the line-up comparison (three tests);
- the already-has-points check;
- the earlier-round check;
- the end-race check;
- the earlier-race warnings;
- the last-race rule;
- the order of new assets (two tests).

**On the real 2026-11-08 copy**, before Brazil's results, the run refuses to
correct race 20, since it came from the workbook. With that guard off, it
would rewrite race 20 from BoxBox's prices with no warnings. So all 646
earlier 2026 results agree with the archive, and the fetcher's reading of
BoxBox reproduces race 20's line-up.

## 2026-11-08 — Step 10: writing the change

`boxbox/archive_file.py`'s `write_change` places a `Change` in the CSVs:

- It takes out the rows of the races the change covers, and puts each new row
  straight after the same asset's last earlier row in the season. A new asset
  goes after the season's last row.
- Every other line is written back as read, so its bytes do not change.
- Both files go to a scratch folder inside the archive directory first, are
  loaded through `load_archive_data_season`, and pass the three integrity
  checks before `os.replace` puts them in place. On a failure nothing is
  written, and `CaptureRefused` names the check.

The expected constructor count is a parameter that defaults to
`F1_SEASON_CONSTRUCTORS`, so the two-team fixture can be checked. The two
`os.replace` calls are separate, so a failure between them, such as the disk
filling, could leave one file written. Git shows that, and it is not handled
further.

**Red first.** Five tests failed on a stub. The first implementation then
failed four of them for a fixture reason: the integrity check expected 2026's
11 constructors. The integrity test had passed for that same wrong reason, so
its match was tightened to the three-drivers failure it exists for.

**Mutation.** Each of these was caught and restored green:

- new rows always at the season's end (two tests);
- old race rows not removed (all five);
- the integrity check skipped.

A fourth, a new asset at the end of the file rather than of its season,
survived, because every fixture's season was last in the file. A sixth test
with a later season's row after it now catches it.

**On real data.** A scratch copy of the real archive was corrected from the
2026-11-08 copy, with the workbook guard off, rebuilding race 20 from BoxBox.
Both files came out byte-identical to the real ones. The fetcher reproduces
Alex's hand entry exactly: line-up, prices, row positions and number format.

One process slip: a bulk edit of the test file's `write_change` calls was made
with `sed` rather than Edit. It also missed three of them, which were then
made with Edit. The full diff is in this commit.

## 2026-11-08 — Step 11: the CLI, run live; docs

`boxbox/cli.py` (`PYTHONPATH=. venv/bin/python -m boxbox.cli`) runs one
capture:

- It downloads both files and saves a copy, or reads a saved copy with
  `--from-copy`.
- It parses them, decides the change and prints each asset's previous and new
  values, then writes, unless `--dry-run` is given.
- Any refusal, data error or network failure prints the reason, writes
  nothing and exits 1.
- `WORKBOOK_LAST_RACE = {2026: 20}` is the workbook guard.
- The expected constructor counts are a parameter of `main`, which the tests
  set for the two-team fixture. A first draft patched `write_change` instead,
  which the coding standards advise against.

**Red first.** Six tests failed on a stub. **Mutation**, each caught and
restored green:

- a dry run that still writes;
- errors not caught (three tests);
- a copy saved before the download completed (two tests).

**Run live.** A real dry run at 21:21 UTC downloaded both files, saved them to
`outputs/boxbox/2026-11-08T212131Z/`, and refused with exit 1. BoxBox does not
show Brazil (round 22, race 20) held yet, and race 20 came from the workbook,
so it cannot be corrected. That is the right outcome. Its first message
mentioned only the workbook, which would have misled on the expected case, so
it now leads with "BoxBox does not show race 20 held yet … run again once it
does".

**Not yet executed:** a real capture or a real correction against the live
archive. BoxBox has no post-race data to capture until Brazil's results are
in. The write path has been run on fixtures, and on a scratch copy of the real
archive (step 10). Gate 1 is the first real one.

**Docs.**

- `README.md` explains running the fetcher, what it does and when it refuses.
- `CLAUDE.md` gains a `boxbox/` paragraph.
- In `requirements.md`, the hand-saving `curl` command gives way to a dry run,
  which saves the same copy.

## 2026-11-08 — Price report shows old, new and change

At Alex's request, so he can check prices against the app quickly, each price
line now shows the old price, the new price and the change, in aligned columns
under a header. Prices are shown to one decimal place as the app shows them
(`10.0`, not `10`), and the change is signed (`+0.3`, `-0.2`). A driver new
to the line-up shows `new`, and one leaving shows `dropped`.

The new test failed against the old format before the change, and again
against the first version, which printed `10` rather than `10.0`, before the
one-decimal format.

## 2026-11-09 — Gate 1: first real capture (Brazil)

BoxBox had published Brazil's results and the new prices by 07:12 UTC. A dry
run at 11:44 UTC saved its copy to `outputs/boxbox/2026-11-09T114401Z/` and
showed a capture: race 20's points and race 21's prices. There were no
refusals and no warnings, so BoxBox's earlier 2026 points still match the
archive. The write used `--from-copy` on that same copy, so the files match
the preview exactly.

The diff touched only 2026 race 20 and race 21 rows:

- Every line removed was a race-20 row with empty points: 22 drivers and 11
  constructors.
- Every line added is either that same row with its points filled in, or a
  new race-21 row.

The full suite passed on the updated archive (656). Alex checked every point
and price against the F1 Fantasy app, and they all matched, before the CSVs
were committed.

**Still open for Gate 1:** at least one more race.

## 2026-11-12 — BoxBox went back to race 20's prices

Found by `live_picks_v1`'s step-5 run on scratch copies. BoxBox's file generated
2026-11-09 21:01 UTC gives every race-21 price equal to race 20's (VER 28.8, where the
07:12 file captured 29.1). Alex checked the app on 2026-11-12: VER is 29.1, so the
archive is right and BoxBox's file is not. A correct-mode run now would rewrite all
of race 21's prices. Nothing in `data/` changed. The evidence, the questions to
investigate and a proposed fix for review are in `docs/live_picks_v1/log.md`,
*Handover for the next session*. Until they are settled, run `boxbox.cli` only with
`--dry-run`.

## 2026-11-13 — The price fix is made here, not in `live_picks_v1`

Alex found that the capture reads prices from the wrong BoxBox file:
`season_summary.json`. BoxBox's `predictions.json` holds the prices the app shows.

**Decided with Alex:** the fix is made in this effort, starting in a fresh session.
The reasons:

- The fault is in `boxbox/`. `boxbox.cli` run on its own would rewrite the prices
  too.
- Gate 1 is still open, so the next real capture checks the new source.

`live_picks_v1` carries on meanwhile, running `live.cli` with `--skip-collection`.
Its proposed fix A stays there as a backstop: the script asks before writing a
correction that changes prices. Its fix B (refuse a correction that repeats the
race before) is dropped for now. Until this effort's fix is built, run `boxbox.cli`
only with `--dry-run`.

**Deadline:** the capture after Las Vegas. Team lock is 2026-11-21 04:00 UTC, and
BoxBox labels the race round 23.

**What the files showed on 2026-11-13**, read with a web fetch and not saved:

| | `season_summary.json` | `predictions.json` |
| --- | --- | --- |
| `generated_at` (UTC) | 2026-11-09 21:01 | 2026-11-09 07:12 |
| VER / HUL / LEC / PER | 28.8 / 7.8 / 24.7 / 3.0 | 29.1 / 7.2 / 25.0 / 3.6 |
| Red Bull | 33.3 | 33.6 |
| Matches the app | no | yes (VER checked by Alex) |

BoxBox's index page, `https://boxboxf1fantasy.com/data/`, lists 11 files, all
updated 2026-11-09. It says they can be fetched directly and states no limits on
scripted access.

What `predictions.json` looks like:

- It holds the current round's projections. Its top-level `round` is 23 and it has
  its own `generated_at`. Its schema is in `predictions.schema.json`.
- `drivers` is an array keyed by `driver_id`, a code such as `VER`, with
  `current_price` on each driver.
- `constructors` is an array keyed by `constructor_id`, a slug such as `red_bull`,
  with `current_price` on each constructor.
- It has no results or points.
- No field says which race its prices are for. The only race label near them is
  `driver_assets.source.price_status`: `"official_confirmed_6.0M_for_round_22"`.

**To investigate before building:**

1. **Is `predictions.json` newer, or only older?** It was generated at 07:12, the
   same time as the `season_summary.json` file captured correctly at Gate 1. It may
   be right only because BoxBox has not regenerated it since the 21:01 rebuild. The
   copies saved after Las Vegas show whether it stays right.
2. **Prices from one file, points from another.** Points still come from
   `driver_history.json`, so the capture would read two files that BoxBox may
   generate at different times. Decide how the capture checks that they agree.
3. **Which race the prices are for, and how teams are named.** The file does not say
   which race the prices are for. It names constructors by slugs that `TEAM_CODES`
   does not hold.
4. Still open from `live_picks_v1`'s handover: diff the saved 07:12 and 21:01 copies
   to see whether `rounds`/`has_actual` or `driver_history.json` differ too.

## 2026-11-13 — Investigation: prices move to `predictions.json`

Fresh copies were taken at 20:23 UTC into a scratch folder, not saved under
`outputs/`. BoxBox had regenerated nothing since 2026-11-09: `season_summary.json`
was still the 21:01 file and `predictions.json` the 07:12 one. Findings, against the
four questions above:

1. **Still open.** Every driver and constructor price in `predictions.json` equals
   the 07:12 `season_summary.json`'s, which Gate 1 captured into race 21 and Alex
   checked against the app. But `predictions.json` has not been rebuilt since, so
   it is not yet known whether BoxBox's 21:01 fault would reach it. The copies saved
   after Las Vegas will show that.
2. **Points and prices are tied by round.** `predictions.json`'s top-level `round`
   is the race it projects, and its prices are the prices for that race. The
   capture requires it to be the round of the race being priced.
3. **Race and names.** The race is that top-level `round`: 23, Las Vegas, which is
   archive race 21. **Correction to the entry above:** the constructor slugs are the
   ones `TEAM_CODES` holds, and the driver codes are plain codes. The two files list
   the same 22 drivers, each with the same team. Each driver also has a
   `price_provisional` flag, false for all of them today.
4. **Only the prices changed.** Today's `season_summary.json` (the 21:01 file) has
   the same `rounds` and `has_actual` flags as the saved 07:12 copy.
   `driver_history.json` is byte-identical to it. 20 of the 22 driver prices differ.

**Decided with Alex:** the capture reads prices from `predictions.json` and no
longer from `season_summary.json`. Points and the round list stay where they are.
It refuses when `predictions.json`'s `round` is not the round of the race being
priced (T+1 for a capture, T for a correction), or when any price is provisional.
It warns, and still writes, when `season_summary.json`'s prices disagree, which
shows whether BoxBox's 21:01 fault comes back. The download and saved copy gain
`predictions.json` as a third file, so copies saved before this cannot be read
with `--from-copy`. The real check is the capture after Las Vegas, Gate 1's
second race, checked against the app.

## 2026-11-13 — Step 12: prices from `predictions.json`

Built in five commits, each test seen failing first:

1. **Prices read from `predictions.json`.** It is downloaded, saved and read back
   by `--from-copy` as a third file. `season_summary.json`'s prices are still
   parsed, into `summary_*`. The tests now set prices in a `predictions` fixture,
   and `RACE_3_PRICES`, `set_prices` and `swap_driver` moved into
   `tests/boxbox_fixtures.py`. Red first: two URLs fetched, summary prices
   returned, and malformed predictions accepted. Mutation: `--from-copy` reading
   only the old two files turned four CLI tests red.
2. **Refuse prices for another round.** A capture whose prices are still for the
   race just held is `CaptureNotYet`. Any other mismatch, in either mode, is
   refused outright.
3. **The report names `predictions.json`'s `generated_at` and `round`**, beside
   `season_summary.json`'s time.
4. **Refuse provisional prices** as `CaptureNotYet`. An absent flag counts as not
   provisional, as the schema makes it optional. A flag that isn't true or false is
   a `BoxBoxDataError`.
5. **Warn when the summary file's prices disagree**, naming each asset by BoxBox's
   key. This happens only when the run reads prices. The last-race test passed
   before the code existed, so it was proved by mutation: warning on every capture
   turned it red.

The suite went from 802 to 826, all passing.

**Run against BoxBox's live files** (`--dry-run`, copy saved to a scratch
folder): this was a correction of race 21 at round 23's prices, generated
2026-11-09 07:12. Every price equals the archive's (+0.0), so a real run would
leave the files as they are. The warning listed the 29 assets whose
`season_summary.json` price differs. Before this fix the same run would have
rewritten all of race 21's prices.

**Not yet run:** a real capture with points. That is Gate 1's second race, after
Las Vegas. The condition on 2026-11-13 (`--dry-run` only until this fix is built)
is met, so `boxbox.cli` can write again, with the diff reviewed against the app
as before. `live.cli`'s BoxBox step goes through the same `capture`, so it is
fixed too. Its fix A backstop is still `live_picks_v1`'s to decide.

## 2026-11-14 — Scope: starting a new season

Alex took the backlog item *Capture a new season from BoxBox* into this
effort, so that as much as possible is ready for 2027. It cannot be tested for
real until the game publishes 2027's prices after winter testing. So it is
built as done (dev) steps (13–17) with a gate (Gate 2), the pattern Gate 1
already follows. Step 6 was already waiting for the end of 2026. The effort
now stays open until 2027 race 1.

The decisions are in `requirements.md`'s *Scope addition, 2026-11-14*. Alex
chose each one from options:

- Row order: the previous season's, with new assets after (over alphabetical,
  or BoxBox's order).
- Race-1 guard: round, provisional and nothing-held checks, plus the stale-price
  guard (over the checks alone).
- Constructor count: taken from BoxBox, with the `common.py` line printed for
  Alex to add (over adding it by hand first, which leaves the suite red until
  the capture).
- Build before step 6's review (over waiting for it).
- Start automatically, but only for the next season (over a `--new-season`
  flag).
- A finished season exits 0 (over keeping the exit-1 refusal all winter).
- While unattended: commit and push each step. Park a step needing a decision
  and carry on with independent ones (over stopping at the first blocker).

**Two things the backlog entry had wrong.** `cli.WORKBOOK_LAST_RACE` needs no
2027 entry, as a season it lacks has no workbook era (`.get(season, 0)`). And
`TEAM_CODES` needs an entry only for a team new in 2027, which is not known
yet, so it stays a Gate 2 hand edit.

**The loader already copes.** A throwaway check (scratch folder, not kept)
loaded a 2027 archive with only race-1 prices and empty points. It gave
0-point rows and passed all three integrity checks, so no `import_data/` edit
is expected. Step 14 keeps a test of it.

**What BoxBox looks like between seasons is unknown.** The latest copy
(2026-11-14) is still `phase: pre_fp`, round 23. The plan builds against
2026's file structure. Step 6's winter copies and Gate 2 check that against
the real changeover.

## 2026-11-14 — Step 13: a finished season is not a failure

`decide_change` has a fourth outcome, `COMPLETE`. It applies when the
archive's latest race already has points, is BoxBox's last listed round, and
BoxBox shows it held. The change has no rows. Its warnings compare every race
of the season, the last one included, since the last race was never compared
at capture time. Any other "already has points" case is still refused.
`boxbox.cli` prints that the season is complete, writes nothing (dry run or
not) and exits 0. `live.collect.collect_boxbox` returns done with "season N
complete: nothing to capture". `README.md`'s BoxBox paragraph says so.

New fixtures: an archive with race 3 captured at BoxBox's points, and a
summary whose last round is round 4.

- **Seen failing first:** the two change tests (refused "already has points"),
  and the CLI and collect tests (`KeyError: 3` in `describe`, which had no
  rows to report).
- **Proved by mutation:** the test that a last race not held on BoxBox is still
  refused passed before the change, as it guards the branch left alone.
  Dropping the `has_actual` condition turned it red. Shifting the warning
  boundary from `target + 1` to `target` turned the last-race warning test
  red. Each was restored from a copy, with the suite green in between.

The suite went from 903 to 908, all passing.

## 2026-11-14 — Step 14: seasons in the archive match `common.py`

Tests only, so `import_data/` and `common.py` are unchanged.

- **`tests/test_archive_integrity.py`** has `unlisted_seasons`: the seasons in
  either archive CSV that `F1_SEASON_CONSTRUCTORS` lacks. One test asserts
  there are none in `data/`, and its message says what to add. Another
  shows that the helper finds a 2027 added to a fixture archive.
- **`tests/test_import_history.py`** shows that a season holding only race-1
  prices loads with 0 points and passes all three integrity checks. That is
  how a new season stands after a start.

Each passes on today's code, so each was proved by mutation, restored from a
copy with the suite green in between:

- `unlisted_seasons` returning an empty set: the fixture test went red
  (`assert set() == {2027}`). A first attempt, `set() or {...}`, left it green
  because it still evaluated the real set. It was redone as a plain
  `return set()`.
- `2026` removed from `common.F1_SEASON_CONSTRUCTORS`: the `data/` test went
  red.
- The loader's 0-points fill for a race not yet run removed: the race-1 test
  went red (`IntCastingNaNError`).

The suite went from 908 to 911, all passing.

## 2026-11-14 — Step 15: deciding a start

`decide_change` hands a season that neither archive file holds to `_start`. A
season in only one file is refused. `_start` refuses (`CaptureRefused`
unless marked):

1. A season that is not the archive's latest plus one.
2. Any round already held: race 1's prices are gone, so enter it by hand.
3. Prices for a round other than BoxBox's first listed (`CaptureNotYet`).
4. Provisional prices (`CaptureNotYet`, through the existing `_current_prices`).
5. Every carried-over asset at its final previous-season price (`CaptureNotYet`).
   "Final" means its price in the previous season's last race. "Carried over"
   means the same seat (`DRIVER@CONSTRUCTOR`) or constructor code.

Otherwise it returns `START` with race 1's rows, no points. The order is the
previous season's file order by seat, with new seats and teams after in
BoxBox's order (`_in_season_order` now takes the key). Its warnings are the
existing `season_summary.json` price check, and `new_season_constructors`
is the number of constructors priced. `driver_history.json` is not read.

New fixture: BoxBox's 2027 files before round 1. The line-up is listed in a
different order, LAW is in HAD's Red Bull seat, and Cadillac is new with BOT
and PER. The results file is empty. `test_refuses_a_season_not_in_the_archive`
(2027) became `test_refuses_a_season_that_is_not_the_next_one` (2022 and 2028).

- **Seen failing first:** nine tests, each on the old refusal "starting a new
  season is not built yet" (or its message not matching). The `START`
  constant and the `new_season_constructors` field went in before the tests
  ran, so the failures were about behaviour, not imports.
- **Proved by mutation:** the test that a re-run before race 1 is held is an
  ordinary correction passed before the change, as it guards the existing
  path. Defaulting the workbook guard to race 1 turned it red. Nine mutations,
  one per rule, each turned exactly its test red: guard off, `all` to `any`,
  final price from race 1, no ordering, any later season accepted, no
  held-round check, no first-round check, the workbook default above, and no
  only-one-file check. Each was restored from a copy, and the suite was green
  at the end.
- **Changed while building:** the final price first came from sorting every
  row by race. The file order already guarantees that, so no test could tell
  the two apart. It was replaced by the previous season's last race, which
  the "final price from race 1" mutation covers.

**Interim state:** until step 16, a run that decides a start still refuses at
the write, as `common.py` has no 2027 count (`KeyError`, reported as failing
the integrity checks). Nothing is written by mistake in between.

The suite went from 911 to 920, all passing.

## 2026-11-14 — Step 16: writing and reporting a start

- **`write_change`** integrity-checks a start against its
  `new_season_constructors`, not `common.py`. No placement change was needed:
  with no earlier row of the season, `_place_rows` already appends each new
  row after the file's last, in the order given.
- **`describe`** reports a start as "Race 1 prices, against season 2026's final
  prices (race 3), for 3 constructors", using the existing old/new/change
  columns. A seat or team new to the season shows "new", and one that has gone
  shows "dropped".
- **`capture`** prints "Add 2027: 3 to common.F1_SEASON_CONSTRUCTORS in the
  same commit, then run the test suite" after writing. A dry run does not
  print it. The text comes from `boxbox.cli.common_line`, which
  `live.collect.collect_boxbox` also uses for its done detail: "start season
  2027 race 1: add 2027: 3 to common.F1_SEASON_CONSTRUCTORS".

- **Seen failing first:** the writer test (`KeyError: 2027`, reported as failing
  the integrity checks), both CLI tests (exit 1, and report lines missing),
  and the collect test (refused, not done).
- **Proved by mutation:** the test that a start whose count doesn't match its
  teams is refused passed before the change, because the `KeyError` also
  refused it. Hard-coding the count to 3 turned it red. Dropping the
  `common.py` line and comparing against race 1 instead of the last race each
  turned their test red. Each was restored from a copy, with the tests green
  after.

The writer tests were appended with a shell heredoc rather than the Edit
tool, against Alex's standing rule. The content is as reviewed in the commit.
Every later change used Edit.

The suite went from 920 to 925, all passing.

## 2026-11-14 — Step 17: rehearsal and docs

**Rehearsal.** A throwaway script in the session scratchpad (not kept) built
2027 pre-season copies from the real saved copy `2026-11-14T202221Z`. Each
one had season 2027, no round held, round 1's prices at +0.5 on every asset,
and HAD and LAW swapped between Red Bull and Racing Bulls. `driver_history.json`
was empty, and `season_summary.json` carried the same prices. Six variants
each changed one thing. `boxbox.cli --from-copy` ran against a scratch copy
of the archive, never `data/`:

| Variant | Result |
| --- | --- |
| prices left at 2026's | exit 1: every carried-over asset still at its final 2026 price |
| round 1 held | exit 1: enter race 1 by hand |
| prices for round 2 | exit 1: prices not out yet |
| VER provisional | exit 1: run again once confirmed |
| `racing_bulls` renamed | exit 1: unknown constructor, add to `TEAM_CODES` |
| season 2028 | exit 1: not the next season after 2026 |

The scratch archive was byte-identical to `data/` after all six. The main
copy then ran as a dry run (no change) and for real:

- Both files kept every original byte as a prefix and gained 22 driver and 11
  constructor lines, all 2027 race 1 with empty points.
- 2027 loaded and passed the integrity checks with 11 constructors. 2023–26
  loaded exactly as from `data/` (`DataFrame.equals`), and
  `unlisted_seasons` reported only 2027.
- The CLI printed "Add 2027: 11 to common.F1_SEASON_CONSTRUCTORS".
- Seat order followed 2026's file. `LAW@RED` kept the position of its three
  2026 races, before `CAM@HAA`, and `HAD@VRB` came last as the only new seat.
  The report showed `LAW@RED` as "new", because it compares against race 21,
  where LAW drove for Racing Bulls. That is accurate for "against the final
  prices", and it is listed here so it is not a surprise at Gate 2.
- The report showed `HAD@RED` and `LAW@VRB` as dropped, and every carried-over
  asset at +0.5.

**Found: a re-run before the `common.py` line was added refused with
`...fails its integrity checks...: 2027`.** That is right to refuse, as the
correction has no count to check against, but the message did not say what
to do. `write_change` now refuses up front with "Season 2027 is not in
common.F1_SEASON_CONSTRUCTORS ... add the line its start printed". This was
seen failing first (the old message), and it is checked before the files are
read. With 2027 passed in the constructor counts, as after the line is added,
a re-run on the scratch archive corrected race 1 at unchanged prices (exit 0),
and both files stayed byte-identical.

**Docs.** `README.md`, `CLAUDE.md` and this plan's *How a run works* now
describe the complete and start modes in place of "not handled yet".

The suite went from 925 to 926.

**Not executed:** anything against BoxBox's real 2027 files, which do not exist
yet, and a start through `live.cli`, which needs Alex's terminal. Both are
for Gate 2. Step 6's winter review comes first.

## 2026-11-22 — Gate 1 passed: the capture after Las Vegas

Alex ran `live.cli` after Las Vegas. Its BoxBox step captured race 21's points
and race 22's prices, the first real capture with prices from
`predictions.json`. Alex checked every written point and price against the F1
Fantasy app before committing (`3db3e41`). That copy is saved under
`outputs/boxbox/`, stamped 2026-11-22 18:47 UTC.

Checks on the committed archive against the commit before, all passed:

- **Only race 21 and 22 lines changed.** In both files, every other line is
  unchanged and in the same order. Race 21's 22 driver and 11 constructor rows
  went from empty points to filled, with their prices unchanged. Each new race-22
  row follows that asset's race-21 row.
- **The prices are for the right race.** BoxBox rebuilt `predictions.json` at
  18:19 UTC for round 24, which is archive race 22, with no provisional price.
  Every race-22 price written equals it.
- **The 2026-11-09 fault did not come back.** `season_summary.json`, rebuilt at
  the same time, agrees with `predictions.json` on all 33 prices, so the
  disagreement warning would not have fired.
- The suite passed on the committed data (927).

Steps 11 and 12 are now verified. Gate 2 and step 6's winter review remain.

## 2026-12-11 — The season's end, run for real

**The last race's capture.** Alex ran `live.cli` after Abu Dhabi, 2026 race 23,
the season's last race. Its BoxBox step filled race 23's points for all 22
drivers and 11 constructors and wrote no race 24, as BoxBox lists no round after
it. Alex committed the result as `fa92788`. That copy is saved under
`outputs/boxbox/`, stamped 2026-12-11 18:01 UTC. It was the first real run of a
capture with no next race to price. No race-23 row is left without points.

**The complete season (step 13).** Alex reports that this path has already run
for real. A dry run (`boxbox.cli --dry-run`) at 18:09 UTC the same day showed it
again. It reported "Season 2026, race 23: complete", wrote nothing and exited 0.
BoxBox's data was generated 2026-12-07 and its prices are for round 25, so it
still serves 2026. Step 13 is verified.

The saved copies now run to the end of the season, so step 6's review can start
once the winter copies are in. Gate 2 remains.
