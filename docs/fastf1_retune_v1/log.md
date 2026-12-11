# fastf1_retune_v1 — Log

Execution log for the fastf1_retune_v1 effort. Newest entries at the bottom.
Requirements and plan live alongside in `requirements.md` and `plan.md`.

## Status summary

- Effort started 2026-12-11, with requirements and plan agreed. Step 1 (docs) is complete.
- Step 2 done 2026-12-11: `fast_f1/tuning_measures.py`, with 15 tests.
- Step 3 done 2026-12-11: **no measure moved, so the values and the setting hold.** See
  *Step 3*.
- Step 4, the close-out, done 2026-12-11. **The effort is done.**

## 2026-12-11 — Scoping

Alex agreed in conversation: a new effort rather than reopening `fastf1_v2`; the four
measures only; new values from 2027 only, so the 2026 back-test rerun keeps reward 2.5;
the 25% bar; and a kept, tested module.

**2026's metrics are complete.** Every 2026 race, 1 to 23, has 22 rows in
`data/fastf1_practice_rolling_metrics.csv`, with results in every row. So none was left
as built before its race had results, and none needs rebuilding. This is the check the
2026 back-test rerun also asks for.

## 2026-12-11 — Reproducing step 15.1

A throwaway prototype in the scratchpad, before any module, pinned the definitions by
reproducing step 15.1's figures from `load_signal_tables().values` and the archive.

- **Pooled 2023–25 matches exactly:** 2,008 asset-races, 299 negatives, slope 1.73,
  negative cost 13.4, value per 1m 0.93 and races left 10.7 mean, 11 median. The
  per-season slopes (1.74 / 1.71 / 1.75) and values per 1m (1.01 / 0.98 / 0.81) match.
- **The per-season negative costs match only against the pooled line.** Measured against
  each season's own line, 2024 and 2025 gave 13.9 and 13.5, against step 15.1's 14.1 and
  13.3. Against the one 2023–25 line, they give 12.7, 14.1 and 13.3, and 12.9 for drivers
  and 14.8 for constructors, all as step 15.1 reported. So step 15.1 measured every
  negative against the pooled line, and R1 says so.
- **The prototype also printed 2026's figures,** before R1 pinned the line. 2026's
  negative cost against its own line was among them. The bar itself was agreed before
  anything ran, and the line was chosen to match step 15.1, not on 2026's result. Both
  versions of 2026's cost are reported at step 3.

## 2026-12-11 — Step 2: the module

`fast_f1/tuning_measures.py`, run as `PYTHONPATH=. venv/bin/python -m fast_f1.tuning_measures`,
with 15 tests in `tests/test_fast_f1_tuning_measures.py`. By default it measures 2023–26
against the reference `TABLE_SEASONS`, 2023–25, and logs the table of figures and, for
2026, which measures moved.

- **Red first.** All 15 tests failed against a stub that returned nothing or zeros, on
  their assertions, not on an import.
- **Then checked by mutation,** each restored from a copy with a green run between. Every
  break below failed at least one test:
  - each season's negatives measured against its own line;
  - race 1 included;
  - assets with no value kept;
  - a season with a priced, unscored race accepted;
  - races grouped by number alone, across seasons;
  - "moved" checked in one direction only;
  - the negative cost left in points rather than value units;
  - races left set to zero.
- **`main` has no unit test.** It only loads the real files and logs the results, which
  the tests cover through the functions it calls. Its real run is step 3.

## 2026-12-11 — Step 3: the run and findings

### In plain language

**Nothing moved, so the tuning values and the chosen setting both hold.** None of the
four measures in 2026 was more than 25% from 2023–25 (R3). The setting stays
`StrategyFastF1RuleRise`, with the price-rise reward at 2.5 and no other lever, into
2027.

- **2026's fantasy points were more spread out per unit of signal value:** 1.97 points
  against 1.73, up 14%. This is the largest change, and it is still within the bar.
- **Negatives were more common in 2026 but cost the same.** 19% of 2026's asset-races
  went negative, against 15% in 2023–25. A negative cost 13.4 value units in both. The
  rate feeds the negative-chance tables, which are a separate backlog item. This effort
  is about the cost, and the cost has not moved.
- **1m of price bought a little less value,** 0.85 against 0.94, down 10%. 2025 was lower
  still, at 0.81.
- **Races left after a race barely changed:** 10.5 against 10.7, as 2026 had 23 races.

The penalty's values were the ones the backlog item expected to move, as 2026 had more
negatives. They did not, because what sets the penalty is what a negative costs, not
how often one happens.

### Detail

Run at commit `60e385f` plus the step 2 module, in 9 seconds. Negatives are measured
against the 2023–25 line, as R1 says.

| Measure | 2023–25 | 2023 | 2024 | 2025 | 2026 | 2026 against 2023–25 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| Asset-races | 2,008 | 630 | 689 | 689 | 726 | |
| Negatives | 299 | 88 | 103 | 108 | 136 | |
| Points per value unit | 1.73 | 1.74 | 1.71 | 1.75 | 1.97 | +13.5% |
| Negative cost, value units | 13.4 | 12.7 | 14.1 | 13.3 | 13.4 | +0.1% |
| Value per 1m | 0.94 | 1.01 | 0.98 | 0.81 | 0.85 | −9.6% |
| Races left, mean | 10.7 | 10.0 | 11.0 | 11.0 | 10.5 | −1.7% |
| Races left, median | 11 | 10 | 11 | 11 | 10.5 | |

Pooled over 2023–26: 2,734 asset-races, 1.80, 13.4, 0.88 and 10.6.

- **R2 holds:** every 2023–25 figure matches step 15.1. The pooled value per 1m is 0.935,
  which step 15.1 gave as 0.93.
- **The line choice does not change the answer.** Against 2026's own line, 2026's
  negative cost is 10.8, 19% below 2023–25. That is also inside the bar.
- **What the values would be if re-derived** the way step 15.1 derived them, with 2026
  pooled in:
  - penalty centre 13.4 (unchanged), so 6.5, 13 and 26 stand;
  - price-rise centre 0.88 × 10.6 = 9.4, against about 10, so 5, 10 and 20 stand;
  - the budget reward's values were set well below value per 1m (0.88 now, 0.93 then), and
    0.1, 0.25 and 0.5 still are.

  The chosen reward of 2.5 was set by step 23 on the rules-based rise, not from these
  measures, so they neither support it nor count against it.
- **R4:** the 2026 back-test rerun (`BACKLOG.md`) keeps reward 2.5 as planned. This
  result leaves it nothing to change.
