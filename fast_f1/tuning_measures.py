"""The four measures `StrategyFastF1`'s tuning values were set from, per season.

`fastf1_v2` step 15.1 set the negative penalty, budget reward and price-rise reward from
these measures on 2023-25 (``docs/fastf1_v2/log.md``, *Step 15.1*). This module takes them
again for any complete seasons, and says which have moved from a reference set of seasons
(``docs/fastf1_retune_v1/``).

    PYTHONPATH=. venv/bin/python -m fast_f1.tuning_measures
"""
from __future__ import annotations

import argparse
import dataclasses
import logging
import sys
from typing import Iterable, Protocol, Sequence

import numpy as np
import pandas as pd

from common import AssetType, setup_logging
from fast_f1.signal import TABLE_SEASONS, load_signal_tables
from import_data.import_history import load_all_archive_data

logger = logging.getLogger(__name__)

# The first race with a signal value: race 1 has no recent points to value from.
FIRST_MEASURED_RACE = 2

# A measure has moved when a season's figure is more than this share from the reference's.
MOVED_THRESHOLD = 0.25

# The measures the moved check compares.
CHECKED_MEASURES = ("points_per_value", "negative_cost", "value_per_million", "races_left_mean")

DEFAULT_SEASONS = (*TABLE_SEASONS, 2026)

COLUMNS = ["Season", "Race", "AssetType", "Asset", "Value", "Price", "Points", "RacesLeft"]


class ValueSource(Protocol):
    """What the measures need from ``SignalTables``."""

    def values(self, season: int, race: int) -> dict[str, float]: ...


@dataclasses.dataclass(frozen=True)
class Measures:
    """The four measures, on one set of asset-races.

    Attributes:
        asset_races: How many asset-races were measured.
        negatives: How many of them scored below zero.
        points_per_value: The slope of fantasy points on value.
        negative_cost: How far a negative falls below a given line, in value units.
        value_per_million: The median across races of each race's slope of value on price.
        races_left_mean: The mean of the races left in the season after each asset-race.
        races_left_median: Their median.
    """
    asset_races: int
    negatives: int
    points_per_value: float
    negative_cost: float
    value_per_million: float
    races_left_mean: float
    races_left_median: float


def asset_races(
    tables: ValueSource,
    driver_archive: pd.DataFrame,
    constructor_archive: pd.DataFrame,
    seasons: Iterable[int],
) -> pd.DataFrame:
    """Every asset-race from race 2 of each season that has a value, a price and points.

    Args:
        tables: Each race's signal values, as ``SignalTables.values`` gives them.
        driver_archive: ``load_all_archive_data(AssetType.DRIVER)``.
        constructor_archive: ``load_all_archive_data(AssetType.CONSTRUCTOR)``.
        seasons: The seasons to take, each complete.

    Returns:
        One row per asset-race, in ``COLUMNS``. ``RacesLeft`` is the season's last priced
        race minus the race.

    Raises:
        ValueError: A season has no priced race, or a priced race not yet scored, as the
            archive prices a race before it is run.
    """
    archives = {AssetType.DRIVER: driver_archive, AssetType.CONSTRUCTOR: constructor_archive}
    rows = []
    for season in seasons:
        priced = {t: a[(a["Season"] == season) & a["Price"].notna()] for t, a in archives.items()}
        last_race = _last_complete_race(season, priced.values())
        for race in range(FIRST_MEASURED_RACE, last_race + 1):
            values = tables.values(season, race)
            for asset_type, frame in priced.items():
                in_race = frame[frame["Race"] == race]
                for asset, price, points in zip(in_race[asset_type.value], in_race["Price"], in_race["Points"]):
                    if asset in values:
                        rows.append((season, race, asset_type.value, asset, values[asset], price, points,
                                     last_race - race))
    return pd.DataFrame(rows, columns=COLUMNS)


def _last_complete_race(season: int, priced: Iterable[pd.DataFrame]) -> int:
    """A season's last priced race, refusing a season not complete."""
    frames = [p[["Race", "Points"]] for p in priced if not p.empty]
    if not frames:
        msg = f"No priced race in season {season}"
        logger.error(msg)
        raise ValueError(msg)
    rows = pd.concat(frames)
    unscored = sorted(rows[rows["Points"].isna()]["Race"].unique())
    if unscored:
        msg = f"Season {season} is not complete: races {unscored} are priced but not scored"
        logger.error(msg)
        raise ValueError(msg)
    return int(rows["Race"].max())


def fit_line(frame: pd.DataFrame) -> tuple[float, float]:
    """The least-squares line of points on value, as (intercept, slope)."""
    slope, intercept = np.polyfit(frame["Value"], frame["Points"], 1)
    return float(intercept), float(slope)


def negative_cost(frame: pd.DataFrame, line: tuple[float, float]) -> float:
    """How far the asset-races below zero points fall below ``line``, on average, in value units.

    Raises:
        ValueError: No asset-race is negative.
    """
    negatives = frame[frame["Points"] < 0]
    if negatives.empty:
        msg = "No negative asset-race to measure"
        logger.error(msg)
        raise ValueError(msg)
    intercept, slope = line
    gaps = intercept + slope * negatives["Value"] - negatives["Points"]
    return float(gaps.mean() / slope)


def value_per_million(frame: pd.DataFrame) -> float:
    """The median across races of each race's least-squares slope of value on price."""
    slopes = [np.polyfit(race["Price"], race["Value"], 1)[0]
              for _, race in frame.groupby(["Season", "Race"])]
    return float(np.median(slopes))


def measure(frame: pd.DataFrame, line: tuple[float, float]) -> Measures:
    """The four measures on ``frame``, its negatives measured against ``line``."""
    return Measures(
        asset_races=len(frame),
        negatives=int((frame["Points"] < 0).sum()),
        points_per_value=fit_line(frame)[1],
        negative_cost=negative_cost(frame, line),
        value_per_million=value_per_million(frame),
        races_left_mean=float(frame["RacesLeft"].mean()),
        races_left_median=float(frame["RacesLeft"].median()),
    )


def measure_seasons(frame: pd.DataFrame, reference: Sequence[int]) -> pd.DataFrame:
    """The measures for the reference seasons pooled, each season, and every season pooled.

    Every negative is measured against the line fitted on the reference seasons, as step
    15.1 did, so a season's negative cost does not move with its own line.

    Returns:
        One row per ``Measures`` field, indexed ``reference``, each season, then ``all``.

    Raises:
        ValueError: A reference season has no asset-races.
    """
    missing = sorted(set(reference) - set(frame["Season"]))
    if missing:
        msg = f"No asset-races for reference seasons {missing}"
        logger.error(msg)
        raise ValueError(msg)
    reference_rows = frame[frame["Season"].isin(reference)]
    line = fit_line(reference_rows)
    subsets = {"reference": reference_rows}
    subsets |= {str(season): rows for season, rows in frame.groupby("Season")}
    subsets["all"] = frame
    return pd.DataFrame({name: dataclasses.asdict(measure(rows, line)) for name, rows in subsets.items()}).T


def moved(reference: Measures, season: Measures, threshold: float = MOVED_THRESHOLD) -> pd.DataFrame:
    """Each checked measure's change from ``reference`` to ``season``, and whether it moved.

    Returns:
        Indexed by measure, with ``reference``, ``season``, ``change`` (as a share of the
        reference) and ``moved`` (the change is more than ``threshold`` either way).
    """
    rows = {}
    for name in CHECKED_MEASURES:
        before, after = getattr(reference, name), getattr(season, name)
        change = after / before - 1
        rows[name] = {"reference": before, "season": after, "change": change, "moved": abs(change) > threshold}
    return pd.DataFrame(rows).T


def parse_arguments(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse the command line."""
    parser = argparse.ArgumentParser(description="StrategyFastF1's tuning measures, per season")
    parser.add_argument("--seasons", type=int, nargs="+", default=list(DEFAULT_SEASONS),
                        help=f"complete seasons to measure (default: {' '.join(map(str, DEFAULT_SEASONS))})")
    parser.add_argument("--reference", type=int, nargs="+", default=list(TABLE_SEASONS),
                        help="seasons the values were set from, and the negatives' line is fitted on "
                             f"(default: {' '.join(map(str, TABLE_SEASONS))})")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Log each season's measures and, for each season outside the reference, which moved."""
    args = parse_arguments(argv)
    frame = asset_races(
        load_signal_tables(),
        load_all_archive_data(AssetType.DRIVER),
        load_all_archive_data(AssetType.CONSTRUCTOR),
        args.seasons,
    )
    table = measure_seasons(frame, args.reference)
    logger.info(f"Measures, negatives against the {args.reference} line:\n{table.to_string()}")
    reference = Measures(**table.loc["reference"].to_dict())
    for season in sorted(set(args.seasons) - set(args.reference)):
        result = moved(reference, Measures(**table.loc[str(season)].to_dict()))
        logger.info(f"{season} against the reference, moved if over {MOVED_THRESHOLD:.0%}:\n{result.to_string()}")
    return 0


if __name__ == "__main__":
    setup_logging()
    sys.exit(main())
