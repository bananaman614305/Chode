"""Canonical CSV importer for preflop charts.

This module imports normalized canonical CSV data that has already been transformed
into a row-per-hand-action-frequency format.

It does not parse native HRC files directly.
It does not solve poker hands.
It outputs validated PreflopChart-compatible data.
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

from preflop_engine.chart_schema import PreflopChart

REQUIRED_COLUMNS = {
    "players",
    "stack_bucket_bb",
    "spot_type",
    "hero_position",
    "hand",
    "action",
    "frequency",
}


def parse_optional_float(value: str | None) -> float | None:
    """Parse an optional float value from CSV text."""
    if value is None or value == "":
        return None

    try:
        return float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid float value: {value!r}") from exc


def parse_optional_bool(value: str | None) -> bool | None:
    """Parse an optional bool value from CSV text."""
    if value is None or value == "":
        return None

    normalized = value.strip().lower()
    if normalized in {"true", "1", "yes", "y"}:
        return True
    if normalized in {"false", "0", "no", "n"}:
        return False

    raise ValueError(f"Invalid bool value: {value!r}")


def parse_optional_int(value: str | None, default: int = 0) -> int:
    """Parse an optional int value from CSV text."""
    if value is None or value == "":
        return default

    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid int value: {value!r}") from exc


def read_canonical_csv(path: str | Path) -> list[dict[str, str]]:
    """Read rows from a canonical preflop CSV file."""
    csv_path = Path(path)
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    with csv_path.open("r", encoding="utf-8", newline="") as file_obj:
        reader = csv.DictReader(file_obj)
        if reader.fieldnames is None:
            raise ValueError("CSV file is missing a header row")

        missing_columns = REQUIRED_COLUMNS - set(reader.fieldnames)
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(f"CSV missing required columns: {missing}")

        rows = list(reader)

    if not rows:
        raise ValueError("CSV file has no data rows")

    return rows


def chart_group_key(row: dict[str, str]) -> tuple:
    """Return a deterministic grouping key for chart-level metadata."""
    return (
        row.get("players", ""),
        row.get("stack_bucket_bb", ""),
        row.get("spot_type", ""),
        row.get("hero_position", ""),
        row.get("villain_position", ""),
        row.get("facing_action", ""),
        row.get("open_size_bb", ""),
        row.get("three_bet_size_bb", ""),
        row.get("four_bet_size_bb", ""),
        row.get("squeeze_size_bb", ""),
        row.get("sizing_rule", ""),
        row.get("in_position", ""),
        row.get("number_of_cold_callers", ""),
    )


def rows_to_charts(rows: list[dict[str, str]]) -> list[PreflopChart]:
    """Convert canonical CSV rows into validated PreflopChart models."""
    grouped_rows: dict[tuple, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        grouped_rows[chart_group_key(row)].append(row)

    charts: list[PreflopChart] = []
    for group_rows in grouped_rows.values():
        first_row = group_rows[0]
        actions_ordered: list[str] = []
        strategy: dict[str, dict[str, float]] = {}

        for row in group_rows:
            hand = row.get("hand")
            action = row.get("action")
            frequency_text = row.get("frequency")

            if hand is None or hand == "":
                raise ValueError("Row is missing required value: hand")
            if action is None or action == "":
                raise ValueError("Row is missing required value: action")
            if frequency_text is None or frequency_text == "":
                raise ValueError("Row is missing required value: frequency")

            try:
                frequency = float(frequency_text)
            except (TypeError, ValueError) as exc:
                raise ValueError(
                    f"Invalid frequency for hand={hand!r}, action={action!r}: "
                    f"{frequency_text!r}"
                ) from exc

            if action not in actions_ordered:
                actions_ordered.append(action)

            hand_strategy = strategy.setdefault(hand, {})
            hand_strategy[action] = frequency

        chart_data = {
            "players": parse_optional_int(first_row.get("players"), default=0),
            "stack_bucket_bb": parse_optional_int(
                first_row.get("stack_bucket_bb"), default=0
            ),
            "spot_type": first_row.get("spot_type"),
            "hero_position": first_row.get("hero_position"),
            "villain_position": first_row.get("villain_position") or None,
            "facing_action": first_row.get("facing_action") or None,
            "actions": actions_ordered,
            "strategy": strategy,
            "open_size_bb": parse_optional_float(first_row.get("open_size_bb")),
            "three_bet_size_bb": parse_optional_float(
                first_row.get("three_bet_size_bb")
            ),
            "four_bet_size_bb": parse_optional_float(first_row.get("four_bet_size_bb")),
            "squeeze_size_bb": parse_optional_float(first_row.get("squeeze_size_bb")),
            "sizing_rule": first_row.get("sizing_rule") or None,
            "in_position": parse_optional_bool(first_row.get("in_position")),
            "number_of_cold_callers": parse_optional_int(
                first_row.get("number_of_cold_callers"), default=0
            ),
        }
        charts.append(PreflopChart(**chart_data))

    return charts


def chart_to_json_dict(chart: PreflopChart) -> dict:
    """Return a JSON-serializable dictionary from a chart model."""
    if hasattr(chart, "model_dump"):
        return chart.model_dump()
    return chart.dict()


def chart_filename(chart: PreflopChart) -> str:
    """Return a deterministic filename for a chart."""
    parts = [
        f"{chart.players}p",
        f"{chart.stack_bucket_bb}bb",
        chart.spot_type.lower(),
        chart.hero_position.lower(),
    ]

    if chart.villain_position:
        parts.extend(["vs", chart.villain_position.lower()])

    if chart.in_position is not None:
        parts.append("ip" if chart.in_position else "oop")

    if chart.number_of_cold_callers > 0:
        parts.append(f"{chart.number_of_cold_callers}cc")

    return "_".join(parts) + ".json"


def write_charts_to_directory(
    charts: list[PreflopChart],
    output_dir: str | Path,
) -> list[Path]:
    """Write chart JSON files into a target directory."""
    target_dir = Path(output_dir)
    target_dir.mkdir(parents=True, exist_ok=True)

    filenames: set[str] = set()
    written_paths: list[Path] = []

    for chart in charts:
        filename = chart_filename(chart)
        if filename in filenames:
            raise ValueError(f"Duplicate chart filename generated: {filename}")

        filenames.add(filename)
        output_path = target_dir / filename
        payload = chart_to_json_dict(chart)
        output_path.write_text(
            json.dumps(payload, indent=2, sort_keys=True),
            encoding="utf-8",
        )
        written_paths.append(output_path)

    return written_paths


def import_canonical_csv_to_json(
    csv_path: str | Path,
    output_dir: str | Path,
) -> list[Path]:
    """Import a canonical CSV and emit validated chart JSON files."""
    rows = read_canonical_csv(csv_path)
    charts = rows_to_charts(rows)
    return write_charts_to_directory(charts, output_dir)


if __name__ == "__main__":
    import sys

    if len(sys.argv) != 3:
        raise SystemExit(
            "Usage: python -m preflop_engine.importers.canonical_csv "
            "input.csv output_dir"
        )

    written = import_canonical_csv_to_json(sys.argv[1], sys.argv[2])
    print(f"Wrote {len(written)} chart files")
