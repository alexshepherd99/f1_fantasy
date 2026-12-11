# fastf1_retune_v1 — Log

Execution log for the fastf1_retune_v1 effort. Newest entries at the bottom.
Requirements and plan live alongside in `requirements.md` and `plan.md`.

## Status summary

- Effort started 2026-12-11, with requirements and plan agreed. Step 1 (docs) is complete.
- **Next:** step 2, the module.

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
