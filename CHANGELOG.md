# Changelog

What changed, newest first, one line each. The effort's docs carry the detail.

- **2026-12-11** — Back-tests run 2023–26 by default, now that 2026 has finished
- **2026-12-11** — `fast_f1.tuning_measures` re-takes the FastF1 strategy's tuning measures each season end; with 2026 in, none moved, so its values and setting stand ([fastf1_retune_v1](docs/fastf1_retune_v1/))
- **2026-12-11** — `StrategyOddsFP3` picks a race-1 team from odds and FP3 at an even mix, which a season-end rerun on 17 races confirmed ([odds_fp3_v1](docs/odds_fp3_v1/))
- **2026-12-04** — Odds capture matches a saved page to the race starting within two days of the page's start, as Oddschecker gave Abu Dhabi 2026's race a day early
- **2026-11-22** — FastF1's cache defaults to `~/.cache/fastf1` rather than one machine's SD card, and a chosen cache folder is saved only once it has been created
- **2026-11-22** — PuLP pinned below 4, which drops the `PULP_CBC_CMD` solver the strategies use, so a fresh install works again
- **2026-11-21** — FastF1's cache is set up through `Cache.configure`, replacing the deprecated `enable_cache` and its `FutureWarning`
- **2026-11-14** — Odds capture refuses an unmatched driver name that isn't plainly a name, and BoxBox capture refuses NaN and infinite numbers
- **2026-11-14** — `get_race_results` no longer downloads practice sessions when there is no local cache to keep them in
- **2026-11-09** — README and CLAUDE.md tidied; changelog added; 2026 team log moved to [TEAM_2026.md](TEAM_2026.md) ([readme_tidy_v1](docs/readme_tidy_v1/))
- **2026-11-09** — Old batch back-test scripts removed; `backtest` is the only multi-team back-test ([remove_batch_script_v1](docs/remove_batch_script_v1/))
- **2026-11-08** — FastF1 strategy with a price-rise reward beats Max P2PM in back-test; the live 2026 team stays on Max P2PM ([fastf1_v2](docs/fastf1_v2/))
- **2026-10-31** — `fast_f1` signs in to an F1 account, which the timing service now requires
- **2026-10-31** — Indicator analysis: which FastF1 inputs predict fantasy points ([indicator_analysis_v1](docs/indicator_analysis_v1/))
- **2026-10-05** — Betting odds strategy picks its DRS driver inside the LP; back-tested on 2026, it loses to Max P2PM ([odds_drs_v1](docs/odds_drs_v1/))
- **2026-09-29** — Max points, and Max P2PM without the race-4 reset, back-tested; both lose to Max P2PM ([max_points_v1](docs/max_points_v1/))
- **2026-09-19** — Sampled, paired back-test against Max P2PM ([backtest_v1](docs/backtest_v1/))
- **2026-07-27** — FastF1 practice, points and odds indicators ([fastf1_v1](docs/fastf1_v1/))
- **2026-07-26** — Betting odds converted to their true implied probability; odds-based picks logged before this date can't be reproduced
- **2026-07-24** — Repo onboarded to `agentic`; development from here is agent-led
- **2025-10-29** — Project started: hand-written LP strategies and a full back-test over 2023–2025
