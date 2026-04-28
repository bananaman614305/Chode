"""Chart coverage manifest and validation helpers.

This module defines expected preflop chart coverage.
It validates whether a directory or dictionary of charts contains expected
``ChartKey`` values.
It does not solve poker, does not generate strategy, and does not make
preflop or postflop decisions.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from preflop_engine.chart_loader import ChartKey, load_charts_from_directory
from preflop_engine.chart_schema import STACK_BUCKETS_BB, VALID_POSITIONS_BY_PLAYERS
from preflop_engine.sizing import rfi_open_size_bb


@dataclass(frozen=True)
class CoverageReport:
    expected_count: int
    actual_count: int
    missing_keys: list[ChartKey]
    extra_keys: list[ChartKey]

    @property
    def is_complete(self) -> bool:
        return not self.missing_keys


def _chart_key_sort_tuple(key: ChartKey) -> tuple[object, ...]:
    return (
        key.players,
        key.stack_bucket_bb,
        key.spot_type,
        key.hero_position,
        key.villain_position,
        key.open_size_bb,
        key.three_bet_size_bb,
        key.four_bet_size_bb,
        key.squeeze_size_bb,
        key.in_position,
        key.number_of_cold_callers,
    )


def expected_rfi_chart_keys() -> set[ChartKey]:
    expected: set[ChartKey] = set()

    for players in range(2, 9):
        for hero_position in VALID_POSITIONS_BY_PLAYERS[players]:
            for stack_bucket_bb in STACK_BUCKETS_BB:
                expected.add(
                    ChartKey(
                        players=players,
                        stack_bucket_bb=stack_bucket_bb,
                        spot_type="RFI",
                        hero_position=hero_position,
                        villain_position=None,
                        open_size_bb=rfi_open_size_bb(hero_position),
                        three_bet_size_bb=None,
                        four_bet_size_bb=None,
                        squeeze_size_bb=None,
                        in_position=None,
                        number_of_cold_callers=0,
                    )
                )

    return expected


def coverage_report(
    expected_keys: set[ChartKey],
    actual_keys: set[ChartKey],
) -> CoverageReport:
    missing_keys = sorted(expected_keys - actual_keys, key=_chart_key_sort_tuple)
    extra_keys = sorted(actual_keys - expected_keys, key=_chart_key_sort_tuple)

    return CoverageReport(
        expected_count=len(expected_keys),
        actual_count=len(actual_keys),
        missing_keys=missing_keys,
        extra_keys=extra_keys,
    )


def validate_chart_coverage(
    charts: dict[ChartKey, object],
    expected_keys: set[ChartKey],
) -> CoverageReport:
    return coverage_report(expected_keys=expected_keys, actual_keys=set(charts.keys()))


def validate_chart_directory_coverage(
    directory: str | Path,
    expected_keys: set[ChartKey],
) -> CoverageReport:
    charts = load_charts_from_directory(directory)
    return validate_chart_coverage(charts=charts, expected_keys=expected_keys)


def format_coverage_report(report: CoverageReport, max_items: int = 20) -> str:
    missing_preview = sorted(report.missing_keys, key=_chart_key_sort_tuple)[:max_items]
    extra_preview = sorted(report.extra_keys, key=_chart_key_sort_tuple)[:max_items]

    lines = [
        "Chart Coverage Report",
        f"- expected_count: {report.expected_count}",
        f"- actual_count: {report.actual_count}",
        f"- missing_count: {len(report.missing_keys)}",
        f"- extra_count: {len(report.extra_keys)}",
        f"- is_complete: {report.is_complete}",
    ]

    lines.append(f"- missing_keys_shown: {len(missing_preview)}")
    for key in missing_preview:
        lines.append(f"  - {key}")

    lines.append(f"- extra_keys_shown: {len(extra_preview)}")
    for key in extra_preview:
        lines.append(f"  - {key}")

    return "\n".join(lines)
