"""Deterministic preflop chart-integration utilities.

This module integrates precomputed chart lookup and stack-based interpolation for
preflop spots only.

It does not solve poker.
It does not randomize actions.
It does not handle postflop.
It does not apply exploit adjustments.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import isclose

from preflop_engine.chart_loader import ChartKey, get_chart
from preflop_engine.chart_schema import PreflopChart
from preflop_engine.interpolator import (
    interpolate_action_frequencies,
    stack_bucket_weights,
)
from preflop_engine.spot_identifier import PreflopSpot


@dataclass(frozen=True)
class PreflopDecisionRequest:
    players: int
    hero_position: str
    hero_hand: str
    spot_type: str
    actual_stack_bb: float
    villain_position: str | None = None
    open_size_bb: float | None = None
    three_bet_size_bb: float | None = None
    four_bet_size_bb: float | None = None
    squeeze_size_bb: float | None = None
    in_position: bool | None = None
    number_of_cold_callers: int = 0


@dataclass(frozen=True)
class PreflopDecisionResult:
    request: PreflopDecisionRequest
    bucket_weights: dict[int, float]
    chart_keys_used: list[ChartKey]
    action_frequencies: dict[str, float]


def request_from_spot(
    spot: PreflopSpot,
    hero_hand: str,
    actual_stack_bb: float,
    open_size_bb: float | None = None,
    three_bet_size_bb: float | None = None,
    four_bet_size_bb: float | None = None,
    squeeze_size_bb: float | None = None,
) -> PreflopDecisionRequest:
    """Convert an already identified ``PreflopSpot`` into request metadata."""
    return PreflopDecisionRequest(
        players=spot.players,
        hero_position=spot.hero_position,
        hero_hand=hero_hand,
        spot_type=spot.spot_type,
        actual_stack_bb=actual_stack_bb,
        villain_position=spot.aggressor_position,
        open_size_bb=open_size_bb,
        three_bet_size_bb=three_bet_size_bb,
        four_bet_size_bb=four_bet_size_bb,
        squeeze_size_bb=squeeze_size_bb,
        in_position=spot.in_position,
        number_of_cold_callers=spot.number_of_cold_callers,
    )


def build_chart_key(
    request: PreflopDecisionRequest,
    stack_bucket_bb: int,
) -> ChartKey:
    """Build a deterministic ``ChartKey`` from request metadata + stack bucket."""
    return ChartKey(
        players=request.players,
        stack_bucket_bb=stack_bucket_bb,
        spot_type=request.spot_type,
        hero_position=request.hero_position,
        villain_position=request.villain_position,
        open_size_bb=request.open_size_bb,
        three_bet_size_bb=request.three_bet_size_bb,
        four_bet_size_bb=request.four_bet_size_bb,
        squeeze_size_bb=request.squeeze_size_bb,
        in_position=request.in_position,
        number_of_cold_callers=request.number_of_cold_callers,
    )


def get_hand_frequencies_from_chart(
    chart: PreflopChart,
    hero_hand: str,
) -> dict[str, float]:
    """Return one hand's action frequencies from a chart."""
    try:
        return chart.strategy[hero_hand]
    except KeyError as exc:
        raise KeyError(
            f"Hand {hero_hand!r} not found in chart strategy for "
            f"hero_position={chart.hero_position!r}, spot_type={chart.spot_type!r}, "
            f"stack_bucket_bb={chart.stack_bucket_bb}"
        ) from exc


def _normalize_if_needed(action_frequencies: dict[str, float]) -> dict[str, float]:
    total = sum(action_frequencies.values())
    if total <= 0:
        raise ValueError("action frequencies must sum to greater than 0")
    if isclose(total, 1.0, abs_tol=1e-12):
        return action_frequencies
    return {action: frequency / total for action, frequency in action_frequencies.items()}


def get_preflop_action_frequencies(
    charts: dict[ChartKey, PreflopChart],
    request: PreflopDecisionRequest,
) -> PreflopDecisionResult:
    """Return deterministic preflop action frequencies for one hand in one spot."""
    if request.actual_stack_bb <= 0:
        raise ValueError("request.actual_stack_bb must be greater than 0")

    bucket_weights = stack_bucket_weights(request.actual_stack_bb)
    ordered_bucket_weights = dict(sorted(bucket_weights.items()))

    chart_keys_used: list[ChartKey] = []
    hand_frequencies_by_bucket: dict[int, dict[str, float]] = {}

    for bucket in ordered_bucket_weights:
        key = build_chart_key(request, bucket)
        chart_keys_used.append(key)
        try:
            chart = get_chart(charts, key)
        except KeyError as exc:
            raise KeyError(f"Missing required chart for key: {key}") from exc

        try:
            hand_frequencies_by_bucket[bucket] = get_hand_frequencies_from_chart(
                chart,
                request.hero_hand,
            )
        except KeyError as exc:
            raise KeyError(
                f"Missing hero hand {request.hero_hand!r} in chart for key: {key}"
            ) from exc

    if len(ordered_bucket_weights) == 1:
        only_bucket = next(iter(ordered_bucket_weights))
        final_frequencies = hand_frequencies_by_bucket[only_bucket]
    else:
        (lower_bucket, lower_weight), (upper_bucket, upper_weight) = (
            list(ordered_bucket_weights.items())
        )
        final_frequencies = interpolate_action_frequencies(
            lower_frequencies=hand_frequencies_by_bucket[lower_bucket],
            upper_frequencies=hand_frequencies_by_bucket[upper_bucket],
            lower_weight=lower_weight,
            upper_weight=upper_weight,
        )

    normalized = _normalize_if_needed(final_frequencies)

    return PreflopDecisionResult(
        request=request,
        bucket_weights=ordered_bucket_weights,
        chart_keys_used=chart_keys_used,
        action_frequencies=normalized,
    )
