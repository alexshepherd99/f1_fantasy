import pytest

import backtest.cli as cli
from backtest.cli import COMPLETED_SEASONS, STRATEGIES, main, parse_arguments
from backtest.sample import DEFAULT_BAND_EDGES
from linear.strategy_budget import StrategyMaxBudget
from linear.strategy_fastf1 import StrategyFastF1, StrategyFastF1RuleRise
from linear.strategy_max_points import StrategyMaxPoints
from linear.strategy_odds import StrategyBettingOdds
from linear.strategy_p2pm import StrategyMaxP2PM
from linear.strategy_p2pm_no_reset import StrategyMaxP2PMNoReset
from linear.strategy_zero_stop import StrategyZeroStop


def test_defaults():
    args = parse_arguments(["--strategies", "StrategyZeroStop"])

    assert args.seasons == [2023, 2024, 2025, 2026]
    assert args.sample_size == 500
    assert args.seed == 1
    assert args.bands == list(DEFAULT_BAND_EDGES)
    assert args.output == "outputs/backtest_v1_results.parquet"
    assert args.summary == "outputs/backtest_v1_summary.csv"


def test_completed_seasons_leave_out_the_season_in_progress():
    assert COMPLETED_SEASONS == [2023, 2024, 2025, 2026]


def test_registry_holds_the_existing_strategies_by_name():
    assert {name: s for name, s in STRATEGIES.items() if name not in _FASTF1_SETTINGS} == {
        "StrategyMaxP2PM": StrategyMaxP2PM,
        "StrategyZeroStop": StrategyZeroStop,
        "StrategyMaxBudget": StrategyMaxBudget,
        "StrategyMaxPoints": StrategyMaxPoints,
        "StrategyMaxP2PMNoReset": StrategyMaxP2PMNoReset,
        "StrategyBettingOdds": StrategyBettingOdds,
    }


# fastf1_v2's tuning variants, each one change from the base, with values from step 15.1:
# (DRS coefficient, negative penalty, budget reward, price-rise reward)
_FASTF1_SETTINGS = {
    "StrategyFastF1": (1.0, 0.0, 0.0, 0.0),
    "FastF1_Drs0": (0.0, 0.0, 0.0, 0.0),
    "FastF1_Neg6p5": (1.0, 6.5, 0.0, 0.0),
    "FastF1_Neg13": (1.0, 13.0, 0.0, 0.0),
    "FastF1_Neg26": (1.0, 26.0, 0.0, 0.0),
    "FastF1_Bud01": (1.0, 0.0, 0.1, 0.0),
    "FastF1_Bud025": (1.0, 0.0, 0.25, 0.0),
    "FastF1_Bud05": (1.0, 0.0, 0.5, 0.0),
    # Renamed in step 21 for the rules-based rise, so step 16's rows cannot be reused
    "FastF1_RuleRise5": (1.0, 0.0, 0.0, 5.0),
    "FastF1_RuleRise10": (1.0, 0.0, 0.0, 10.0),
    "FastF1_RuleRise20": (1.0, 0.0, 0.0, 20.0),
    # Lower rewards, added in step 23
    "FastF1_RuleRise2p5": (1.0, 0.0, 0.0, 2.5),
    "FastF1_RuleRise1p25": (1.0, 0.0, 0.0, 1.25),
    # The chosen setting with the race-4 chip, added in step 25
    "FastF1_RuleRise2p5_Chip": (1.0, 0.0, 0.0, 2.5),
    # The chosen setting as a class in linear/, added in step 27
    "StrategyFastF1RuleRise": (1.0, 0.0, 0.0, 2.5),
}


@pytest.mark.parametrize("label", ["FastF1_RuleRise2p5", "FastF1_RuleRise2p5_Chip"])
def test_fastf1_chosen_labels_are_built_on_the_linear_class(label):
    """The back-test's chosen setting and its chip variant come from the class live scripts use,
    so there is one definition of the setting."""
    assert issubclass(STRATEGIES[label], StrategyFastF1RuleRise)


def test_fastf1_registry_holds_exactly_the_tuning_labels():
    """Step 7's labels give way to step 15's, so no other FastF1 label is nameable."""
    assert {name for name, s in STRATEGIES.items() if issubclass(s, StrategyFastF1)} == set(_FASTF1_SETTINGS)


class _EmptyTables:
    """Stands in for ``SignalTables`` for a race with no assets."""

    def values(self, season: int, race: int) -> dict[str, float]:
        return {}

    def negative_chance(self, season: int, race: int) -> dict[str, float]:
        return {}

    def price_rise(self, season: int, race: int) -> dict[str, float]:
        return {}


@pytest.mark.parametrize("label, settings", _FASTF1_SETTINGS.items())
def test_fastf1_variants_are_registered_with_their_settings(monkeypatch, label, settings):
    """Each fastf1_v2 variant is nameable, is a StrategyFastF1, and is built with its settings."""
    monkeypatch.setattr("linear.strategy_fastf1.load_signal_tables", lambda fn_metrics: _EmptyTables())

    args = parse_arguments(["--strategies", label])
    strategy = STRATEGIES[args.strategies[0]]
    strat = strategy(
        team_drivers=[],
        team_constructors=[],
        all_available_drivers=[],
        all_available_constructors=[],
        all_available_driver_pairs={},
        prev_available_driver_pairs={},
        max_cost=0.0,
        max_moves=0,
        prices_assets={},
        derivs_assets={},
        race_num=5,
        season_year=2025,
    )

    assert strategy.__name__ == label
    assert isinstance(strat, StrategyFastF1)
    assert (
        strat._drs_coefficient, strat._negative_penalty, strat._budget_reward, strat._price_rise_reward
    ) == settings


@pytest.mark.parametrize("race_num, moves", [(3, 0), (4, 2), (5, 0)])
def test_fastf1_chip_label_moves_the_whole_team_at_race_four_only(monkeypatch, race_num, moves):
    """FastF1_RuleRise2p5_Chip is FastF1_RuleRise2p5 plus the race-4 chip, of a two-asset team here."""
    monkeypatch.setattr("linear.strategy_fastf1.load_signal_tables", lambda fn_metrics: _EmptyTables())

    strategy = STRATEGIES[parse_arguments(["--strategies", "FastF1_RuleRise2p5_Chip"]).strategies[0]]
    strat = strategy(
        team_drivers=["VER@RED"],
        team_constructors=["RED"],
        all_available_drivers=["VER@RED"],
        all_available_constructors=["RED"],
        all_available_driver_pairs={"VER@RED": "RED"},
        prev_available_driver_pairs={"VER@RED": "RED"},
        max_cost=100.0,
        max_moves=0,
        prices_assets={"VER@RED": 30.0, "RED": 20.0},
        derivs_assets={},
        race_num=race_num,
        season_year=2025,
    )

    assert issubclass(strategy, STRATEGIES["FastF1_RuleRise2p5"])
    assert strat._max_moves == moves


def test_max_points_is_selectable_as_a_challenger():
    """StrategyMaxPoints has to be nameable on the command line to be back-tested."""
    args = parse_arguments(["--strategies", "StrategyMaxPoints"])

    assert args.strategies == ["StrategyMaxPoints"]
    assert STRATEGIES[args.strategies[0]] is StrategyMaxPoints


def test_p2pm_no_reset_is_selectable_as_a_challenger():
    """StrategyMaxP2PMNoReset has to be nameable on the command line to be back-tested."""
    args = parse_arguments(["--strategies", "StrategyMaxP2PMNoReset"])

    assert args.strategies == ["StrategyMaxP2PMNoReset"]
    assert STRATEGIES[args.strategies[0]] is StrategyMaxP2PMNoReset


def test_betting_odds_is_selectable_as_a_challenger():
    """StrategyBettingOdds has to be nameable on the command line to be back-tested."""
    args = parse_arguments(["--strategies", "StrategyBettingOdds"])

    assert args.strategies == ["StrategyBettingOdds"]
    assert STRATEGIES[args.strategies[0]] is StrategyBettingOdds


def test_every_option_parses():
    args = parse_arguments([
        "--seasons", "2024", "2026",
        "--sample-size", "20",
        "--seed", "7",
        "--strategies", "StrategyMaxBudget", "StrategyZeroStop",
        "--bands", "95", "100",
        "--output", "out.parquet",
        "--summary", "out.csv",
    ])

    assert args.seasons == [2024, 2026]
    assert args.sample_size == 20
    assert args.seed == 7
    assert args.strategies == ["StrategyMaxBudget", "StrategyZeroStop"]
    assert args.bands == [95.0, 100.0]
    assert (args.output, args.summary) == ("out.parquet", "out.csv")


def test_sample_size_help_says_per_band(capsys):
    with pytest.raises(SystemExit):
        parse_arguments(["--help"])
    assert "per band" in " ".join(capsys.readouterr().out.split())


@pytest.mark.parametrize("argv", [
    [],
    ["--strategies"],
    ["--strategies", "StrategyNotReal"],
    ["--strategies", "StrategyZeroStop", "--seasons", "2019"],
    ["--strategies", "StrategyZeroStop", "--bands", "100", "95"],
    ["--strategies", "StrategyZeroStop", "--bands", "90", "95", "95", "100"],
    ["--strategies", "StrategyZeroStop", "--bands", "100"],
])
def test_invalid_arguments_are_rejected(argv):
    with pytest.raises(SystemExit) as exc:
        parse_arguments(argv)
    assert exc.value.code == 2


def test_main_calls_run_backtest_with_the_parsed_values(monkeypatch):
    calls = []
    monkeypatch.setattr(cli, "run_backtest", lambda *args, **kwargs: calls.append((args, kwargs)))

    main([
        "--seasons", "2024",
        "--sample-size", "20",
        "--seed", "7",
        "--strategies", "StrategyZeroStop", "StrategyMaxBudget",
        "--bands", "95", "99.5", "100",
        "--output", "out.parquet",
        "--summary", "out.csv",
        "--last-race", "18",
    ])

    assert calls == [(
        ([2024], 20, 7, [StrategyZeroStop, StrategyMaxBudget], [95.0, 99.5, 100.0], "out.parquet", "out.csv"),
        {"last_race": 18},
    )]


def test_last_race_defaults_to_every_priced_race():
    assert parse_arguments(["--strategies", "StrategyZeroStop"]).last_race is None
