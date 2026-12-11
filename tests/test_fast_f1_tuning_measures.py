import math

import pandas as pd
import pytest

from fast_f1.tuning_measures import (
    Measures,
    asset_races,
    fit_line,
    measure,
    measure_seasons,
    moved,
    negative_cost,
    value_per_million,
)


class FakeTables:
    """Stands in for ``SignalTables``: each race's values, keyed by (season, race)."""

    def __init__(self, values: dict[tuple[int, int], dict[str, float]]):
        self._values = values

    def values(self, season: int, race: int) -> dict[str, float]:
        return dict(self._values.get((season, race), {}))


def _archive(column: str, rows: list[tuple]) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=["Season", "Race", column, "Price", "Points"])


def _frame(rows: list[tuple]) -> pd.DataFrame:
    """Asset-races as (season, race, value, price, points), races left 0."""
    return pd.DataFrame([
        {"Season": s, "Race": r, "AssetType": "Driver", "Asset": f"A{i}@T", "Value": v,
         "Price": p, "Points": pts, "RacesLeft": 0}
        for i, (s, r, v, p, pts) in enumerate(rows)
    ])


def test_asset_races_take_race_two_onwards_with_a_value_a_price_and_points():
    drivers = _archive("Driver", [
        (2025, 1, "AAA@T", 10.0, 5.0),   # race 1: no history, left out
        (2025, 2, "AAA@T", 10.0, 7.0),
        (2025, 2, "BBB@T", 8.0, 3.0),    # no value: left out
        (2025, 2, "CCC@T", None, None),  # not priced: left out
        (2025, 3, "AAA@T", 10.5, -4.0),
    ])
    constructors = _archive("Constructor", [(2025, 2, "TEA", 20.0, 30.0), (2025, 3, "TEA", 20.0, 12.0)])
    tables = FakeTables({
        (2025, 1): {"AAA@T": 1.0},
        (2025, 2): {"AAA@T": 2.0, "TEA": 4.0, "CCC@T": 1.0},
        (2025, 3): {"AAA@T": 3.0, "TEA": 5.0},
    })

    frame = asset_races(tables, drivers, constructors, [2025])

    got = set(zip(frame["Race"], frame["AssetType"], frame["Asset"], frame["Value"],
                  frame["Price"], frame["Points"], frame["RacesLeft"]))
    assert got == {
        (2, "Driver", "AAA@T", 2.0, 10.0, 7.0, 1),
        (3, "Driver", "AAA@T", 3.0, 10.5, -4.0, 0),
        (2, "Constructor", "TEA", 4.0, 20.0, 30.0, 1),
        (3, "Constructor", "TEA", 5.0, 20.0, 12.0, 0),
    }
    assert set(frame["Season"]) == {2025}


def test_races_left_counts_to_each_seasons_own_last_race():
    drivers = _archive("Driver", [(2024, 2, "AAA@T", 10.0, 1.0), (2024, 5, "AAA@T", 10.0, 1.0),
                                  (2025, 2, "AAA@T", 10.0, 1.0), (2025, 3, "AAA@T", 10.0, 1.0)])
    constructors = _archive("Constructor", [])
    tables = FakeTables({(s, r): {"AAA@T": 1.0} for s in (2024, 2025) for r in (2, 3, 5)})

    frame = asset_races(tables, drivers, constructors, [2024, 2025])

    assert dict(zip(zip(frame["Season"], frame["Race"]), frame["RacesLeft"])) == {
        (2024, 2): 3, (2024, 5): 0, (2025, 2): 1, (2025, 3): 0,
    }


def test_a_season_with_a_priced_race_not_yet_scored_is_refused():
    drivers = _archive("Driver", [(2026, 2, "AAA@T", 10.0, 4.0), (2026, 3, "AAA@T", 10.0, None)])
    tables = FakeTables({(2026, 2): {"AAA@T": 1.0}, (2026, 3): {"AAA@T": 1.0}})

    with pytest.raises(ValueError, match="2026"):
        asset_races(tables, drivers, _archive("Constructor", []), [2026])


def test_a_season_with_no_priced_race_is_refused():
    drivers = _archive("Driver", [(2025, 2, "AAA@T", 10.0, 4.0)])

    with pytest.raises(ValueError, match="2027"):
        asset_races(FakeTables({}), drivers, _archive("Constructor", []), [2027])


def test_fit_line_gives_intercept_and_slope_of_points_on_value():
    frame = _frame([(2025, 2, 0.0, 10.0, 1.0), (2025, 2, 1.0, 10.0, 3.0), (2025, 2, 2.0, 10.0, 5.0)])

    intercept, slope = fit_line(frame)

    assert intercept == pytest.approx(1.0)
    assert slope == pytest.approx(2.0)


def test_negative_cost_is_the_mean_gap_below_the_given_line_in_value_units():
    # Line: points = 1 + 2 x value. Gaps below it: 1 + 2 - (-5) = 8, and 1 + 0 - (-1) = 2.
    frame = _frame([(2025, 2, 1.0, 10.0, -5.0), (2025, 2, 0.0, 10.0, -1.0), (2025, 2, 3.0, 10.0, 0.0)])

    assert negative_cost(frame, (1.0, 2.0)) == pytest.approx((8 + 2) / 2 / 2)


def test_negative_cost_with_no_negatives_is_refused():
    frame = _frame([(2025, 2, 1.0, 10.0, 0.0)])

    with pytest.raises(ValueError, match="negative"):
        negative_cost(frame, (0.0, 1.0))


def test_value_per_million_is_the_median_of_each_races_slope_of_value_on_price():
    frame = _frame([
        (2025, 2, 1.0, 10.0, 0.0), (2025, 2, 2.0, 11.0, 0.0),   # slope 1
        (2025, 3, 1.0, 10.0, 0.0), (2025, 3, 4.0, 11.0, 0.0),   # slope 3
        (2024, 3, 1.0, 10.0, 0.0), (2024, 3, 11.0, 12.0, 0.0),  # slope 5, same race number
    ])

    assert value_per_million(frame) == pytest.approx(3.0)


def test_measure_gathers_the_four_measures():
    frame = _frame([(2025, 2, 0.0, 10.0, 1.0), (2025, 2, 1.0, 11.0, -1.0), (2025, 2, 2.0, 12.0, 5.0)])
    frame["RacesLeft"] = [4, 2, 1]

    got = measure(frame, (0.0, 1.0))

    assert got == Measures(
        asset_races=3, negatives=1, points_per_value=pytest.approx(2.0),
        negative_cost=pytest.approx(2.0), value_per_million=pytest.approx(1.0),
        races_left_mean=pytest.approx(7 / 3), races_left_median=2.0,
    )


def test_measure_seasons_measures_every_negative_against_the_reference_line():
    # Reference 2024: points = 3 x value - 1 exactly. 2025 has its own, steeper line.
    frame = _frame([
        (2024, 2, 0.0, 10.0, -1.0), (2024, 2, 1.0, 11.0, 2.0), (2024, 2, 2.0, 12.0, 5.0),
        (2025, 2, 0.0, 10.0, -3.0), (2025, 2, 1.0, 11.0, 4.0), (2025, 2, 2.0, 12.0, 9.0),
    ])

    table = measure_seasons(frame, reference=[2024])

    assert list(table.index) == ["reference", "2024", "2025", "all"]
    reference_line = fit_line(frame[frame["Season"] == 2024])
    assert table.loc["2025", "negative_cost"] == pytest.approx(
        negative_cost(frame[frame["Season"] == 2025], reference_line))
    assert table.loc["2025", "negative_cost"] != pytest.approx(
        negative_cost(frame[frame["Season"] == 2025], fit_line(frame[frame["Season"] == 2025])))
    assert table.loc["2025", "points_per_value"] == pytest.approx(fit_line(frame[frame["Season"] == 2025])[1])
    assert table.loc["all", "asset_races"] == 6


def test_measure_seasons_refuses_a_reference_season_with_no_rows():
    frame = _frame([(2025, 2, 0.0, 10.0, -1.0), (2025, 2, 1.0, 11.0, 4.0)])

    with pytest.raises(ValueError, match="2023"):
        measure_seasons(frame, reference=[2023])


@pytest.mark.parametrize("factor, expected", [(1.24, False), (1.26, True), (0.76, False), (0.74, True)])
def test_a_measure_has_moved_when_more_than_25_percent_from_the_reference(factor, expected):
    reference = Measures(100, 10, 2.0, 10.0, 1.0, 10.0, 10.0)
    season = Measures(100, 10, 2.0 * factor, 10.0, 1.0, 10.0, 10.0)

    result = moved(reference, season)

    assert result.loc["points_per_value", "change"] == pytest.approx(factor - 1)
    assert bool(result.loc["points_per_value", "moved"]) is expected
    assert not result.drop("points_per_value")["moved"].any()
    assert set(result.index) == {"points_per_value", "negative_cost", "value_per_million", "races_left_mean"}
    assert not any(math.isnan(c) for c in result["change"])
