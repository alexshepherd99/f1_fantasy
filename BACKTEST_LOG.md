# Back-test log

Key findings from strategy back-tests, newest at the bottom. Each entry is a
summary only. The full detail is in the effort's own docs, which each entry
links to.

Unless an entry says otherwise, a strategy is compared with **Max P2PM**, the
strategy picking the live team. The comparison uses the `backtest` module: the
same seeded sample of 1,500 starting teams per season, 500 from each value band,
simulated under both strategies and compared team by team. A strategy **beats
the baseline** only if its mean points difference, pooled over all three bands,
is positive in every season tested.

## Summary

| Strategy | Effort | Tested | Seasons | Mean delta vs P2PM (points/season) | Beats P2PM? | Outcome |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Zero-stop (`StrategyZeroStop`) | [backtest_v1](docs/backtest_v1/) | 2026-09-18 | 2023, 2024, 2025 | −1,358, −1,019, −1,763 | No, 0 of 3 seasons | Control, loses as expected |
| Max budget (`StrategyMaxBudget`) | [backtest_v1](docs/backtest_v1/) | 2026-09-18 | 2023, 2024, 2025 | −1,302, −979, −1,748 | No, 0 of 3 seasons | Control, loses as expected |
| Max points (`StrategyMaxPoints`) | [max_points_v1](docs/max_points_v1/) | 2026-09-20 | 2023, 2024, 2025 | −14.5, −156.2, −4.4 | No, 0 of 3 seasons | Hypothesis refuted |
| P2PM without race-4 reset (`StrategyMaxP2PMNoReset`) | [max_points_v1](docs/max_points_v1/) | 2026-09-29 | 2023, 2024, 2025 | +1.8, −32.3, −168.0 | No, 1 of 3 seasons | Keep the race-4 chip |
| FastF1 signal (`FastF1_RuleRise2p5`) | [fastf1_v2](docs/fastf1_v2/) | 2026-11-08 | 2025, 2026 to race 18 | +35.9, +338.0 | Yes, 2 of 2 seasons | Beats P2PM; 2026 is the fair read |
| Odds and FP3 race-1 pick (`StrategyOddsFP3`) | [odds_fp3_v1](docs/odds_fp3_v1/) | 2026-11-24 | 2026, 15 normal weekends | Not compared: a single-race test against its own 50/50 mix | Not tested | 50/50 clearly beats price and random picks; level with betting odds and the other mixes |
| FastF1 signal, 2026 to the season's end (`FastF1_RuleRise2p5`) | [fastf1_v2](docs/fastf1_v2/) | 2026-12-11 | 2026, all 23 races | +381.8 | Yes, 1 of 1 season | Lead held and grew: +43.7 over races 19–23 |
| Odds and FP3 race-1 pick, season-end rerun (`StrategyOddsFP3`) | [odds_fp3_v1](docs/odds_fp3_v1/) | 2026-12-11 | 2026, 17 normal weekends | Not compared: a single-race test against its own 50/50 mix | Not tested | Same answer: 50/50 stays; the gaps to the other mixes and betting odds narrowed |

## Zero-stop and Max budget controls — `backtest_v1` (2026-09-18)

**Question.** These are the two simple control strategies. Zero-stop keeps the
starting team all season and only changes a driver when forced to. Max budget
just spends as much of the budget as it can. Neither was expected to win.
They were run to check the new `backtest` module against a result already
known from the full back-test in January, which showed both well behind P2PM.

**Result: both lose heavily in every season.** For scale, P2PM's pooled mean
was 5,505, 4,547 and 4,948 points in 2023, 2024 and 2025.

| Strategy | Season | Mean delta | Mean delta % | Teams beating P2PM |
| :--- | :--- | :--- | :--- | :--- |
| Zero-stop | 2023 | −1,358 | −24.8% | 0.8% |
| Zero-stop | 2024 | −1,019 | −22.4% | 1.7% |
| Zero-stop | 2025 | −1,763 | −35.7% | 0% |
| Max budget | 2023 | −1,302 | −23.7% | 0% |
| Max budget | 2024 | −979 | −21.5% | 0.3% |
| Max budget | 2025 | −1,748 | −35.3% | 0% |

**Key findings.**

- **P2PM's objective is worth about a quarter to a third of a season's
  points.** Both controls trail P2PM by 21% to 36%, and almost never beat it on
  any single starting team. Max budget re-solves every race just as P2PM does,
  yet loses by about as much as Zero-stop. So the gain comes from *what* P2PM
  optimises, not simply from making transfers.
- **For Zero-stop, a cheaper starting team does worse.** It is stuck with its
  starting team, so the cheapest band, (90, 95], loses most in every season.
  In 2023 the loss goes from −1,547 there to −1,184 in (99.5, 100]. Max budget
  shows no such pattern, since it can trade up.
- **The sample is representative.** In the top band, the sampled means matched
  the full January population within sampling error for eight of nine
  strategy-seasons. The ninth was Max budget 2024, about 2.3 standard errors
  out. That is the luck of the draw, not the engine, and it doesn't change the
  conclusion.
- **Results are now reproducible.** Cross-checking against January exposed a
  randomness in `linear/`. Asset order depended on Python's per-process hash
  seed, which could change a control's season total by up to 50 points between
  runs. This was fixed at source in `534d1a9`, and all 215 mismatches with
  January were confirmed to come from it. P2PM matched January exactly
  throughout.

**Full detail:** [`docs/backtest_v1/log.md`](docs/backtest_v1/log.md),
*Verification 4* and the entries around it. The numbers above come from
`outputs/backtest_v1_summary.csv`.

## Max points — `max_points_v1` (2026-09-20)

**Question.** Max P2PM scores each asset by points² ÷ price. Does dividing by
price penalise expensive assets twice, when the budget cap already limits them?
If so, maximising the rolling three-race points total directly should do
better.

**Set-up.** `StrategyMaxPoints` differs from Max P2PM in its objective alone. It
copies P2PM's race-4 unlimited-moves chip and its DRS nomination rule, so
neither of those is part of the comparison. The strategy has no concentration
constraint and no tuning coefficients.

**Result: it loses in all three seasons.**

| Season | Mean delta | Std err | Median delta | Teams beating P2PM |
| :--- | :--- | :--- | :--- | :--- |
| 2023 | −14.5 | 1.4 | −18 | 41% |
| 2024 | −156.2 | 3.9 | −213 | 18% |
| 2025 | −4.4 | 5.2 | +39 | 58% |

**Key findings.**

- **The divisor is not a mistake.** The hypothesis was falsified. 2025's −4.4 is
  within noise, and 2023's is real but small, at about −0.26% of season points.
- **Pure points is higher-variance, not simply worse.** In 2025 it beats P2PM on
  58% of starting teams and still loses on the mean, because its worst teams
  lose by up to 713 points. The price divisor appears to buy downside
  protection.
- **Concentration risk is not the cause.** The proposal predicted a pure-points
  objective would stack a constructor with both its drivers and get burned.
  Measured over every race, it doesn't. In 2024, its worst season, it stacks in
  0.7% of team-races against P2PM's 6.5%. More concentrated teams did slightly
  *better*, not worse.
- **2024 is unexplained.** The loss builds steadily from race 5 onwards rather
  than coming from a few bad weekends. An untested hypothesis is that 2024's
  drivers scored so little that rolling points barely told them apart, while
  dividing by price still did. [Refuted 2026-09-29: across the whole field,
  2024's drivers scored their usual share, and rolling points ranked them better
  than in any other season. The loss comes from about eight races where the two
  strategies traded differently, mostly Red Bull held instead of Ferrari or
  McLaren and the Mercedes drivers missed mid-season. It is within the noise of
  what is effectively one path, so 2024 needs no special explanation.]
- **The standard errors above overstate precision** (added 2026-09-29). They
  treat the 1,500 starting teams as independent, but after race 4 each strategy
  holds only a few distinct line-ups a race. This is reasoned from the race-4
  finding below, not measured. [Confirmed 2026-09-29, and not caused by the
  chip: see *P2PM without the race-4 reset* below.]
- **The starting team stops mattering by race 4.** Under both strategies, the
  race-4 unlimited-moves chip rebuilds nearly all 1,500 starting teams into the
  same line-up: 1 distinct team in 2023, 6 in 2024 and 10 in 2025. So a
  sampled back-test gets far less independent information after race 4 than
  its sample size suggests. This applies to every back-test, not just this one.
  [Corrected 2026-09-29: the chip only finishes the collapse. Ordinary moves in
  races 2 and 3 already bring 1,500 teams down to a few hundred, and without the
  chip they mostly converge again within a few races. See *P2PM without the
  race-4 reset* below.]
- **DRS nomination is a bigger lever than the objective.** A perfect-hindsight
  DRS pick would have added 98 to 226 points a season over the current rule.
  The objective change was worth −4 to −156 by comparison. Modelling DRS inside
  the LP with the same inputs would pick the same driver, so any gain has to
  come from a better nomination signal. This is reasoned from the LP's
  structure and has not been run.

**A trap to avoid.** A first run was confounded, because `StrategyMaxPoints` had
no DRS nomination while P2PM did. It showed an apparent 2023 win that
disappeared once the DRS rule was matched. Its results were purged. Only
`outputs/max_points_v1_results.parquet` and `max_points_v1_drs_summary.csv` are
valid.

**Full detail:** [`docs/max_points_v1/log.md`](docs/max_points_v1/log.md),
starting with its plain-language recap under *Next session — start here*.
Requirements, plan and design rationale are in the same folder.

## P2PM without the race-4 reset — `max_points_v1` (2026-09-29)

**Question.** Max P2PM plays the unlimited-moves chip at race 4 and can rebuild
the whole team. Is that worth doing? And is the chip why starting teams end up
identical, which limits how much a back-test can tell us?

**Set-up.** `StrategyMaxP2PMNoReset` is Max P2PM with race 4 treated as an
ordinary race: two moves, or three with a carried-over free transfer. Nothing
else differs. This compares the chip at race 4 against never playing it. It
does not test playing it at a different race, since chips are not modelled.

**Result: the chip is worth keeping.**

| Season | Mean delta | Median delta | p10 delta | Teams beating P2PM |
| :--- | :--- | :--- | :--- | :--- |
| 2023 | +1.8 | 0 | 0 | 10.7% |
| 2024 | −32.3 | 0 | −158 | 10.7% |
| 2025 | −168.0 | −33 | −583 | 11.1% |

**Key findings.**

- **Rebuilding at race 4 gets to the strong team sooner.** Without it, teams
  reach roughly the same line-up two moves at a time and lose points meanwhile.
  In 2025 that costs 11 to 16 points a race from race 4 to 8, and three-quarters
  of the season's loss is in by race 11. 2023 is a wash: from race 6 both score
  the same.
- **The chip is not what makes starting teams identical.** By race 3, before
  any chip, ordinary moves have already brought 1,500 starting teams down to
  268–432 distinct line-ups, as every team chases the same top-rated assets.
  Without the chip, race 4 has 17, 111 and 109 line-ups where P2PM has 1, 7 and
  10. But by mid-season they converge again to within one or two of P2PM's
  count.
- **So the standard-error caveat above holds for every strategy tested here.**
  A back-test of 1,500 starting teams rests on a handful of independent paths
  per season, whatever the chip does. Read these standard errors as describing
  those paths, not how the strategies would compare in general.
- **The season deltas are not significance tests.** 2024's −32 is best read as
  "probably small and negative". 2025's −168 builds up over six races, so it is
  not one bad weekend.

**Full detail:** [`docs/max_points_v1/log.md`](docs/max_points_v1/log.md),
*P2PM without the race-4 reset*. The numbers come from
`outputs/max_points_v1_no_reset_summary.csv` and
`outputs/max_points_v1_no_reset_lineups.csv`.

## FastF1 signal — `fastf1_v2` (2026-11-08)

**Question.** Can a strategy built on forward-looking data beat P2PM? The
signal combines each driver's recent points, their constructor's recent points
and, on a normal weekend, their rank in final practice (FP3). It is scored on a
championship points scale, with a constructor as the sum of its two drivers.
From 2025 the strategy also rewards assets whose price is expected to rise,
using the game's price rules. It does not play the race-4 chip, which P2PM
does.

**Set-up.** `FastF1_RuleRise2p5` is `StrategyFastF1` with a price-rise reward
of 2.5, now the class `StrategyFastF1RuleRise` in `linear/strategy_fastf1.py`. Its settings were tuned on 2023–25, and the reward on 2025 alone, the
only finished season under the game's current price rules. So 2026 is the only
fair test. The verdict ran on 2025 and 2026 through race 18, the last race with
a signal, as the reward is off before 2025.

**Result: it beats P2PM in both seasons, by much more in 2026.**

| Season | Mean delta | Mean delta % | Median delta | p10 delta | Teams beating P2PM |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2025 | +35.9 | +0.8% | +99 | −420 | 73% |
| 2026, to race 18 | +338.0 | +9.2% | +336.5 | +156 | 98% |

**Key findings.**

- **2026's lead is real but rests heavily on one race.** Race 13 gives 205 of
  the 338 points: every FastF1 team made Antonelli its DRS driver, and he
  scored 93. Without that race the lead is 133, and FastF1 is ahead in 12 of
  the other 17 races.
- **2025's lead is thin.** The reward was tuned on it, it rests on three races,
  and the worst tenth of teams finish 420 behind.
- **In 2023–24 the strategy is the base,** as the reward is off. A tuning run
  put it 483 and 190 ahead of P2PM there, on 300 teams a season, not the 1,500
  of the verdict.
- **It wins without the race-4 chip.** The chip is worth 168 and 131 points to
  P2PM in 2025 and 2026. Given to FastF1, it helped in two seasons and cost
  points in two, so it is not kept.
- **The first design lost.** Scoring by finishing place trailed P2PM by 315 to
  385 points a team in 2023–25. Scoring the signal's value, so that a driver
  well clear of the field stays clear, is what turned it round.
- **Sixteen variants of the redesign were tried** to choose one setting, all
  on 2023–25. 2026 saw only the final strategy and the chip.

The live team stays on P2PM for the rest of 2026. 2027 is the next fair test.

**Full detail:** [`docs/fastf1_v2/log.md`](docs/fastf1_v2/log.md),
*Step 18: findings*, which links to each step. The numbers come from
`outputs/fastf1_v2_summary_2025.csv` and `outputs/fastf1_v2_summary_2026.csv`.

## FastF1 signal, 2026 to the season's end — `fastf1_v2` (2026-12-11)

**Question.** Does the lead over P2PM that `FastF1_RuleRise2p5` built through 2026 race
18 hold to the end of the season?

**Set-up.** As the entry above, on the same 1,500 teams (seed 1, 500 a band), now run to
race 23. The setting is unchanged: `fastf1_retune_v1` found the tuning values still hold,
and this rerun was to keep reward 2.5 whatever it found. Races 1–18 replay exactly as
before, so only races 19–23 are new evidence.

**Result: the lead held and grew.**

| | Mean delta | Mean delta % | Median delta | p10 delta | Teams beating P2PM |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026, to race 18 | +338.0 | +9.2% | +336.5 | +156 | 98% |
| 2026, all 23 races | +381.8 | +7.8% | +364.0 | +148 | 97% |
| Races 19–23 alone | +43.7 | | +35.5 | −69 | 65% |

**In one line:** over the whole of 2026 the strategy beat P2PM by 382 points a team, and
the five races nobody had seen added 44 to the lead.

**Key findings.**

- **The new races agree with the old,** but they are only five races, and race 13 still
  gives 205 of the season's lead. 2026 is one season. 2027 is the next fair test.
- **Every band is alike,** at 380 to 383 points ahead.
- **P2PM's race-4 chip was worth 163 points a team** over the season. Without it, P2PM
  trails FastF1 by 544.

**Full detail:** [`docs/fastf1_v2/log.md`](docs/fastf1_v2/log.md), *After the effort:
2026 rerun to the season's end*. The numbers come from
`outputs/fastf1_v2_rerun_summary_2026.csv`.

## Odds and FP3 race-1 pick — `odds_fp3_v1` (2026-11-24)

**Not a season-long comparison with P2PM.** This is a single-race, from-scratch test,
run with `backtest/race_one.py` rather than the `backtest` sample of starting teams.

**Question.** Can betting odds and FP3 alone pick a good opening team, with no race
history? And should the default even split between them move? `StrategyOddsFP3` values
each driver at `w × OddsRank + (1 − w) × FP3 rank`, and each constructor at the sum of
its drivers' values, with DRS chosen inside the LP.

**Set-up.** Each of 2026's 15 normal weekends with odds and FP3 was treated as a race
1. A team was picked from scratch under a cap of 100m scaled by the grid's price
against race 1, and scored on that race's points. Five mixes (`w` = 0, 0.25, 0.5, 0.75,
1) and three controls were each compared with 50/50, race by race. The bar was fixed
before any results: another mix replaces 50/50 only if the 95% bootstrap interval on
its mean per-race gain is wholly above zero.

**Result: no mix clears the bar, so 50/50 stays.**

| Against 50/50 | Mean gain (points/race) | 95% interval |
| :--- | ---: | :--- |
| FP3 alone | +10.7 | −15.7 to +38.7 |
| Odds 0.25 | −7.8 | −24.1 to +9.1 |
| Odds 0.75 | −6.1 | −14.9 to +2.7 |
| Odds alone | −8.1 | −22.8 to +5.5 |
| Betting odds (`StrategyBettingOdds`) | −13.8 | −39.1 to +13.6 |
| Max budget | −75.5 | −110.9 to −38.7 |
| Random teams (mean of 1,000) | −87.2 | −117.0 to −57.1 |

**In one line:** 50/50 is clearly better than picking on price or at random. Against
the betting-odds strategy and the other mixes, 15 races can't separate them.

**Key findings.**

- **The signal clearly beats picking on price or at random,** by 75 and 87 points a
  race, with both intervals wholly below zero.
- **The mixes cannot be told apart on 15 races.** FP3 alone's lead over 50/50 is almost
  all one race: 144 of its 161 points come from race 13.
- **It is level with the betting-odds strategy** Alex played at 2026 race 1: no
  measurable difference.
- **The intervals are about ±25 points a race wide,** so a smaller real difference
  would not show. The result is "not beaten", not "best".

A rerun once 2026 ends, on up to 17 races, is a check on this result. Using the
strategy live at 2027 race 1 is a separate backlog item.

**Full detail:** [`docs/odds_fp3_v1/log.md`](docs/odds_fp3_v1/log.md), *Step 6*. The
numbers come from `outputs/odds_fp3_v1_races.csv` and
`outputs/odds_fp3_v1_comparison.csv`.

## Odds and FP3 race-1 pick, season-end rerun — `odds_fp3_v1` (2026-12-11)

**Not a season-long comparison with P2PM.** It is the same single-race test as the
entry above, rerun once 2026 had ended, as a check on it.

**Set-up.** As above, on 17 normal weekends, adding races 22 and 23. The 15 earlier
races scored exactly as before.

**Result: the same answer. No mix clears the bar, so 50/50 stays.**

| Against 50/50 | Mean gain, 15 races | Mean gain, 17 races | 95% interval, 17 races |
| :--- | ---: | ---: | :--- |
| FP3 alone | +10.7 | +7.8 | −18.4 to +34.7 |
| Odds 0.25 | −7.8 | −8.6 | −25.9 to +9.3 |
| Odds 0.75 | −6.1 | −6.8 | −16.4 to +2.6 |
| Odds alone | −8.1 | −2.8 | −17.8 to +12.1 |
| Betting odds (`StrategyBettingOdds`) | −13.8 | −4.7 | −31.1 to +22.8 |
| Max budget | −75.5 | −70.2 | −103.1 to −37.2 |
| Random teams (mean of 1,000) | −87.2 | −84.4 | −111.6 to −56.9 |

**In one line:** the check agrees with the first run. 50/50 still clearly beats picking
on price or at random, and still cannot be separated from the other mixes or the
betting-odds strategy.

**Key findings.**

- **Both new races went against 50/50,** which scored 169 and 163, against 214 and 245
  for the betting-odds strategy. Every gap to 50/50 narrowed, except that the 0.25 and
  0.75 mixes fell slightly further behind. None of the gaps is measurable.

**Full detail:** [`docs/odds_fp3_v1/log.md`](docs/odds_fp3_v1/log.md), *Step 7*. The
numbers come from `outputs/odds_fp3_v1_races_season_end.csv` and
`outputs/odds_fp3_v1_comparison_season_end.csv`.
