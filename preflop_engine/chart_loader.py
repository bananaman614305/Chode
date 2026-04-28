"""Utilities for loading offline precomputed preflop chart JSON files."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from preflop_engine.chart_schema import PreflopChart


@dataclass(frozen=True)
class ChartKey:
    """Hashable key that uniquely identifies an offline preflop chart."""

    players: int
    stack_bucket_bb: int
    spot_type: str
    hero_position: str
    villain_position: str | None = None
    open_size_bb: float | None = None
    three_bet_size_bb: float | None = None
    four_bet_size_bb: float | None = None
    squeeze_size_bb: float | None = None
    in_position: bool | None = None
    number_of_cold_callers: int = 0


def load_chart_from_file(path: str | Path) -> PreflopChart:
    """Load one offline precomputed preflop chart JSON file into ``PreflopChart``."""

    chart_path = Path(path)
    if not chart_path.exists():
        raise FileNotFoundError(f"Chart file not found: {chart_path}")

    try:
        payload = json.loads(chart_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in chart file {chart_path}: {exc.msg}") from exc

    return PreflopChart.model_validate(payload)


def chart_key(chart: PreflopChart) -> ChartKey:
    """Build a ``ChartKey`` from offline precomputed preflop chart metadata."""

    return ChartKey(
        players=chart.players,
        stack_bucket_bb=chart.stack_bucket_bb,
        spot_type=chart.spot_type,
        hero_position=chart.hero_position,
        villain_position=chart.villain_position,
        open_size_bb=chart.open_size_bb,
        three_bet_size_bb=chart.three_bet_size_bb,
        four_bet_size_bb=chart.four_bet_size_bb,
        squeeze_size_bb=chart.squeeze_size_bb,
        in_position=chart.in_position,
        number_of_cold_callers=chart.number_of_cold_callers,
    )


def load_charts_from_directory(directory: str | Path) -> dict[ChartKey, PreflopChart]:
    """Recursively load offline precomputed preflop chart JSON files from a directory."""

    root = Path(directory)
    if not root.exists():
        raise FileNotFoundError(f"Chart directory not found: {root}")
    if not root.is_dir():
        raise NotADirectoryError(f"Chart path is not a directory: {root}")

    charts: dict[ChartKey, PreflopChart] = {}
    for json_file in sorted(root.rglob("*.json")):
        chart = load_chart_from_file(json_file)
        key = chart_key(chart)
        if key in charts:
            raise ValueError(f"Duplicate chart key found for file: {json_file}")
        charts[key] = chart

    return charts


def get_chart(charts: dict[ChartKey, PreflopChart], key: ChartKey) -> PreflopChart:
    """Return one offline precomputed preflop chart by ``ChartKey``."""

    try:
        return charts[key]
    except KeyError as exc:
        raise KeyError(f"Chart not found for key: {key}") from exc
