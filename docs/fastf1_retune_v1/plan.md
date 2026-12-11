# fastf1_retune_v1 — Plan

**Status**: agreed 2026-12-11. Requirements: `requirements.md`.

One commit per step. Each behavioural change is seen failing before it passes, and the
full suite is green at the end of every step.

## Step 1 — Effort docs

`docs/fastf1_retune_v1/{requirements,plan,log}.md`. In `BACKLOG.md`: a row in the efforts
table, the re-assessment item removed, and one new item for the three out-of-scope fits
(requirements, *Out of scope*).

## Step 2 — The module (R1, R5)

`fast_f1/tuning_measures.py`, with tests in `tests/test_fast_f1_tuning_measures.py`, each
seen failing first. Tests on small hand-built data cover:

- which asset-races are taken: race 2 onwards, with a value, a price and points;
- refusing a season with a priced race that has no points;
- each of the four measures, including the negative cost against a given line;
- the moved check at 25%, with a case either side.

It is run as `PYTHONPATH=. venv/bin/python -m fast_f1.tuning_measures`, printing the
table of figures and which measures moved.

[Done 2026-12-11. See `log.md`, *Step 2*.]

## Step 3 — Run and report (R2–R4)

Run it, check 2023–25 against step 15.1 (R2), then write the findings to `log.md` in
plain language, with what they mean for the values and the setting.

[Done 2026-12-11: no measure moved, so the values and the setting hold. See `log.md`,
*Step 3*.]

## Step 4 — Close-out

`CHANGELOG.md` line, `BACKLOG.md` state set to done, `CLAUDE.md` and `README.md` where
the module needs mentioning.

[Done 2026-12-11: one sentence in `CLAUDE.md`'s `fast_f1/` paragraph, and one short
paragraph in `README.md`'s *FastF1 signal*.]
