"""Utilities for preflop stack-bucket interpolation and action-frequency blending.

This module only handles interpolation between supported stack buckets and
frequency blending across already-validated strategy dictionaries.

It does not load charts.
It does not identify preflop spots.
It does not make final poker decisions.
It does not implement postflop logic.

The functions here assume incoming strategy data has already been validated by
``chart_schema.py``.
"""

from __future__ import annotations

from math import isclose

STACK_BUCKETS_BB = (30, 50, 75, 100, 150, 200)


def find_stack_buckets(actual_stack_bb: float) -> tuple[int, int]:
    """Return nearest lower/upper stack buckets for a given stack depth."""
    if actual_stack_bb <= 0:
        raise ValueError("actual_stack_bb must be greater than 0")

    minimum = STACK_BUCKETS_BB[0]
    maximum = STACK_BUCKETS_BB[-1]

    if actual_stack_bb <= minimum:
        return minimum, minimum

    if actual_stack_bb >= maximum:
        return maximum, maximum

    for index, bucket in enumerate(STACK_BUCKETS_BB):
        if actual_stack_bb == bucket:
            return bucket, bucket

        if actual_stack_bb < bucket:
            lower = STACK_BUCKETS_BB[index - 1]
            upper = bucket
            return lower, upper

    # Defensive fallback; unreachable due to range checks above.
    return maximum, maximum


def stack_bucket_weights(actual_stack_bb: float) -> dict[int, float]:
    """Return linear interpolation weights for the relevant stack buckets."""
    lower, upper = find_stack_buckets(actual_stack_bb)

    if lower == upper:
        return {lower: 1.0}

    span = upper - lower
    lower_weight = (upper - actual_stack_bb) / span
    upper_weight = (actual_stack_bb - lower) / span

    return {lower: lower_weight, upper: upper_weight}


def interpolate_action_frequencies(
    lower_frequencies: dict[str, float],
    upper_frequencies: dict[str, float],
    lower_weight: float,
    upper_weight: float,
) -> dict[str, float]:
    """Blend two action-frequency mappings using provided interpolation weights."""
    if lower_weight < 0 or upper_weight < 0:
        raise ValueError("Weights must be non-negative")

    if not isclose(lower_weight + upper_weight, 1.0, abs_tol=0.001):
        raise ValueError("Weights must sum to approximately 1.0")

    for action, frequency in lower_frequencies.items():
        if frequency < 0 or frequency > 1:
            raise ValueError(f"Frequency for action '{action}' must be within [0, 1]")

    for action, frequency in upper_frequencies.items():
        if frequency < 0 or frequency > 1:
            raise ValueError(f"Frequency for action '{action}' must be within [0, 1]")

    blended: dict[str, float] = {}
    for action in set(lower_frequencies) | set(upper_frequencies):
        lower_value = lower_frequencies.get(action, 0.0)
        upper_value = upper_frequencies.get(action, 0.0)
        blended[action] = (lower_value * lower_weight) + (upper_value * upper_weight)

    total = sum(blended.values())
    if total > 0 and not isclose(total, 1.0, abs_tol=1e-12):
        blended = {action: value / total for action, value in blended.items()}

    return blended


def interpolate_hand_strategy(
    lower_strategy: dict[str, dict[str, float]],
    upper_strategy: dict[str, dict[str, float]],
    lower_weight: float,
    upper_weight: float,
) -> dict[str, dict[str, float]]:
    """Blend hand-level strategy dictionaries using action-frequency interpolation."""
    if lower_weight < 0 or upper_weight < 0:
        raise ValueError("Weights must be non-negative")

    if not isclose(lower_weight + upper_weight, 1.0, abs_tol=0.001):
        raise ValueError("Weights must sum to approximately 1.0")

    blended_strategy: dict[str, dict[str, float]] = {}
    all_hands = set(lower_strategy) | set(upper_strategy)

    for hand in all_hands:
        lower_freqs = lower_strategy.get(hand, {})
        upper_freqs = upper_strategy.get(hand, {})
        blended = interpolate_action_frequencies(
            lower_freqs,
            upper_freqs,
            lower_weight,
            upper_weight,
        )

        total = sum(blended.values())
        if total <= 0:
            raise ValueError(f"Blended frequencies for hand '{hand}' sum to zero")

        if not isclose(total, 1.0, abs_tol=1e-12):
            blended = {action: value / total for action, value in blended.items()}

        blended_strategy[hand] = blended

    return blended_strategy


def normalize_frequencies(frequencies: dict[str, float]) -> dict[str, float]:
    """Return a copy of frequencies normalized so the values sum to 1.0."""
    if not frequencies:
        raise ValueError("frequencies must not be empty")

    for action, frequency in frequencies.items():
        if frequency < 0:
            raise ValueError(f"Frequency for action '{action}' cannot be negative")

    total = sum(frequencies.values())
    if total <= 0:
        raise ValueError("Total frequency must be greater than 0")

    return {action: frequency / total for action, frequency in frequencies.items()}
