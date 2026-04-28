"""Generate fake placeholder preflop chart JSON files for testing.

This script produces dummy preflop charts that are intentionally not real poker
strategy. The generated output exists only to support coverage testing,
file-loading checks, and pipeline development.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from preflop_engine.chart_schema import (
    STACK_BUCKETS_BB,
    VALID_POSITIONS_BY_PLAYERS,
    PreflopChart,
)
from preflop_engine.sizing import (
    four_bet_size_bb,
    rfi_open_size_bb,
    sizing_rule_name,
    squeeze_size_bb,
    three_bet_size_bb,
)

DEFAULT_DUMMY_STRATEGY = {
    "AA": {"raise": 1.0},
    "AKs": {"raise": 0.8, "fold": 0.2},
    "AQo": {"raise": 0.6, "fold": 0.4},
    "76s": {"raise": 0.3, "fold": 0.7},
    "22": {"raise": 0.2, "fold": 0.8},
    "72o": {"fold": 1.0},
}

FACING_ACTION_BY_SPOT_TYPE: dict[str, str | None] = {
    "RFI": None,
    "FACING_RFI": "RAISE",
    "FACING_3BET": "THREE_BET",
    "FACING_4BET": "FOUR_BET",
    "BLIND_DEFENSE": "RAISE",
    "SB_VS_BB": "RAISE",
    "SQUEEZE": "RAISE_PLUS_CALLERS",
    "COLD_4BET": "THREE_BET",
    "JAM_CALL": "ALL_IN",
}

ACTIONS_BY_SPOT_TYPE: dict[str, list[str]] = {
    "RFI": ["fold", "raise"],
    "FACING_RFI": ["fold", "call", "three_bet"],
    "FACING_3BET": ["fold", "call", "four_bet"],
    "FACING_4BET": ["fold", "call", "five_bet_all_in"],
    "BLIND_DEFENSE": ["fold", "call", "three_bet"],
    "SB_VS_BB": ["fold", "call", "three_bet"],
    "SQUEEZE": ["fold", "squeeze"],
    "COLD_4BET": ["fold", "cold_four_bet"],
    "JAM_CALL": ["fold", "call"],
}

RAISE_EQUIVALENT_ACTION: dict[str, str] = {
    "RFI": "raise",
    "FACING_RFI": "three_bet",
    "FACING_3BET": "four_bet",
    "FACING_4BET": "five_bet_all_in",
    "BLIND_DEFENSE": "three_bet",
    "SB_VS_BB": "three_bet",
    "SQUEEZE": "squeeze",
    "COLD_4BET": "cold_four_bet",
    "JAM_CALL": "call",
}
def _map_strategy_for_actions(spot_type: str, actions: list[str]) -> dict[str, dict[str, float]]:
    mapped_raise_action = RAISE_EQUIVALENT_ACTION[spot_type]
    strategy: dict[str, dict[str, float]] = {}

    for hand, frequencies in DEFAULT_DUMMY_STRATEGY.items():
        hand_frequencies: dict[str, float] = {}
        for action, frequency in frequencies.items():
            target_action = mapped_raise_action if action == "raise" else action
            if target_action not in actions:
                continue
            hand_frequencies[target_action] = frequency

        if "fold" in actions and "fold" not in hand_frequencies:
            remaining = round(1.0 - sum(hand_frequencies.values()), 10)
            if remaining > 0:
                hand_frequencies["fold"] = remaining

        strategy[hand] = hand_frequencies

    return strategy


def build_dummy_chart(
    players: int,
    stack_bucket_bb: int,
    spot_type: str,
    hero_position: str,
    villain_position: str | None = None,
    in_position: bool | None = None,
    number_of_cold_callers: int = 0,
) -> dict[str, Any]:
    """Build and validate a dummy chart payload compatible with PreflopChart."""
    actions = ACTIONS_BY_SPOT_TYPE[spot_type]

    open_size = rfi_open_size_bb(hero_position) if spot_type == "RFI" else None

    if in_position is None:
        three_bet_size = None
    else:
        three_bet_size = three_bet_size_bb(in_position)

    if spot_type == "SQUEEZE" and in_position is not None and number_of_cold_callers > 0:
        squeeze_size = squeeze_size_bb(
            original_open_size_bb=2.5,
            number_of_cold_callers=number_of_cold_callers,
            in_position=in_position,
        )
    else:
        squeeze_size = None

    if in_position is not None and three_bet_size is not None:
        four_bet_size = four_bet_size_bb(three_bet_size, in_position)
    else:
        four_bet_size = None

    if spot_type == "RFI":
        sizing_rule = sizing_rule_name("RFI", position=hero_position)
    elif spot_type in {"FACING_RFI", "BLIND_DEFENSE", "SB_VS_BB", "COLD_4BET"} and in_position is not None:
        sizing_rule = sizing_rule_name("THREE_BET", in_position=in_position)
    elif spot_type == "SQUEEZE" and in_position is not None and number_of_cold_callers > 0:
        sizing_rule = sizing_rule_name(
            "SQUEEZE",
            in_position=in_position,
            number_of_cold_callers=number_of_cold_callers,
        )
    elif spot_type in {"FACING_3BET", "FACING_4BET"} and in_position is not None:
        sizing_rule = sizing_rule_name("FOUR_BET", in_position=in_position)
    else:
        sizing_rule = "dummy placeholder sizing for coverage tests only"

    chart_dict: dict[str, Any] = {
        "game": "NLHE",
        "players": players,
        "stack_bucket_bb": stack_bucket_bb,
        "spot_type": spot_type,
        "hero_position": hero_position,
        "villain_position": villain_position,
        "facing_action": FACING_ACTION_BY_SPOT_TYPE[spot_type],
        "actions": actions,
        "strategy": _map_strategy_for_actions(spot_type, actions),
        "open_size_bb": open_size,
        "three_bet_size_bb": three_bet_size,
        "four_bet_size_bb": four_bet_size,
        "squeeze_size_bb": squeeze_size,
        "sizing_rule": sizing_rule,
        "in_position": in_position,
        "number_of_cold_callers": number_of_cold_callers,
    }

    PreflopChart(**chart_dict)
    return chart_dict


def chart_filename(chart: dict[str, Any]) -> str:
    """Return a deterministic lowercase filename for a chart payload."""
    parts = [
        f"{chart['players']}p",
        f"{chart['stack_bucket_bb']}bb",
        str(chart["spot_type"]).lower(),
        str(chart["hero_position"]).lower(),
    ]

    if chart.get("villain_position"):
        parts[-1] = f"{parts[-1]}_vs_{str(chart['villain_position']).lower()}"

    if chart.get("in_position") is True:
        parts.append("ip")
    elif chart.get("in_position") is False:
        parts.append("oop")

    if chart.get("number_of_cold_callers", 0) > 0:
        parts.append(f"{chart['number_of_cold_callers']}cc")

    return "_".join(parts) + ".json"


def write_dummy_chart(chart: dict[str, Any], output_dir: str | Path) -> Path:
    """Write a chart JSON file into output_dir and return the resulting path."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    file_path = output_path / chart_filename(chart)
    file_path.write_text(json.dumps(chart, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return file_path


def generate_rfi_charts(output_dir: str | Path) -> list[Path]:
    """Generate RFI charts across all supported table sizes/positions/stacks."""
    written: list[Path] = []
    for players in sorted(VALID_POSITIONS_BY_PLAYERS):
        for position in VALID_POSITIONS_BY_PLAYERS[players]:
            for stack_bucket_bb in sorted(STACK_BUCKETS_BB):
                chart = build_dummy_chart(
                    players=players,
                    stack_bucket_bb=stack_bucket_bb,
                    spot_type="RFI",
                    hero_position=position,
                )
                written.append(write_dummy_chart(chart, output_dir=output_dir))
    return written


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate dummy preflop chart JSON files.")
    parser.add_argument(
        "--output-dir",
        default="data/generated_dummy_charts",
        help="Output directory for generated chart files.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    written = generate_rfi_charts(args.output_dir)
    print(f"Wrote {len(written)} dummy charts to {Path(args.output_dir)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
