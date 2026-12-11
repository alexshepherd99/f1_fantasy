# fastf1_retune_v1 — Requirements

**Status**: agreed 2026-12-11, from Alex's answers in conversation.
Plan in `plan.md`; execution log in `log.md`.

Re-take the four measures `StrategyFastF1`'s tuning values were set from, with 2026
included, and say whether the values and the chosen setting still hold.

## Sources consolidated

- The `BACKLOG.md` item *Re-assess `StrategyFastF1`'s tuning values when 2026 finishes*,
  raised by Alex 2026-11-07. This effort replaces it.
- `docs/fastf1_v2/log.md`, *Step 15.1*: the measures, their 2023–25 figures and how
  the values followed from them.
- User decisions, 2026-12-11, taken in conversation. They are recorded under the
  requirements they settle.

## Background

`fastf1_v2` step 15.1 set three values for each lever from measures on 2023–25 only:
negative penalty 6.5, 13 and 26; budget reward 0.1, 0.25 and 0.5; price-rise reward 5,
10 and 20. Step 16 tuned on them and kept no lever. The price-rise reward was later
rebuilt from the game's rules and set at 2.5 by step 23, not from these measures. So the
setting in use, `StrategyFastF1RuleRise`, has the price-rise reward at 2.5 and nothing
else.

## R1 — The four measures

As step 15.1 defined them, on every asset-race from race 2 of each season that has a
signal value, a price and points:

1. **Fantasy points per value unit**: the slope of points on value, fitted by least
   squares with an intercept, drivers and constructors together.
2. **What a negative costs, in value units**: for each asset-race below zero points, how
   far it falls below the line, averaged and divided by the line's slope. **The line is
   the one fitted on 2023–25,** for every season's figure. Reproducing step 15.1 showed
   this is what it did (`log.md`, *Reproducing step 15.1*).
3. **Value per 1m of price**: the median across races of each race's slope of value on
   price.
4. **Races left after a race**: the season's last race minus the race, as a mean and a
   median over asset-races.

## R2 — Reproduce first

The 2023–25 figures must reproduce step 15.1's: 2,008 asset-races, 299 negatives, and
1.73, 13.4, 0.93 and 10.7 / 11 pooled, with its per-season figures. A difference is
reported and explained before any 2026 figure is read for a decision.

## R3 — The bar, agreed with Alex 2026-12-11 before any measure was run

A measure has **moved** if 2026's own figure is more than 25% from the 2023–25 pooled
figure. In 2023–25 no season was more than 13% from the pooled figure.

- If no measure moves, the values and the setting hold, and that is recorded.
- If one moves, a new set of values is proposed in `log.md` for Alex to decide on.
  Nothing is rerun automatically.

## R4 — 2026 stays a clean test

Any new values apply from 2027. The `BACKLOG.md` item *Rerun `fastf1_v2`'s 2026
back-test when the season finishes* keeps today's setting, reward 2.5, whatever this
effort finds, so 2026 stays a season the setting was not chosen on. Decided by Alex
2026-12-11. [Run the same day on reward 2.5, and the item closed: see
`docs/fastf1_v2/log.md`, *After the effort: 2026 rerun to the season's end*.]

## R5 — A kept, tested module

The measures go in a module with tests that 2027's season end can rerun. Step 15.1's
script was thrown away. Decided by Alex 2026-12-11. It refuses a season that is not
complete, since the archive prices a race before it is run.

## R6 — Constraints

- `races/`, `linear/`, `import_data/` and `scripts/` are not edited, and nor is
  `fast_f1/signal.py`.
- No new dependencies.

## Out of scope

Decided by Alex 2026-12-11. These were fitted on 2023–25 only and changing them changes
the strategy's behaviour, so they go to `BACKLOG.md` as one candidate item:

- the negative-chance tables (`TABLE_SEASONS`);
- the points-from-value line (`POINTS_FROM_VALUE`, fitted on 2023–24);
- 2026's price-rule floor and cap (`PRICE_RULES`).
