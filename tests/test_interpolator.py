import pytest

from preflop_engine.interpolator import (
    find_stack_buckets,
    interpolate_action_frequencies,
    interpolate_hand_strategy,
    normalize_frequencies,
    stack_bucket_weights,
)


def test_find_stack_buckets_returns_exact_bucket_twice():
    assert find_stack_buckets(100) == (100, 100)


def test_find_stack_buckets_returns_between_bucket_pair():
    assert find_stack_buckets(87) == (75, 100)


def test_find_stack_buckets_clamps_below_minimum():
    assert find_stack_buckets(20) == (30, 30)


def test_find_stack_buckets_clamps_above_maximum():
    assert find_stack_buckets(250) == (200, 200)


def test_find_stack_buckets_rejects_zero_or_negative():
    with pytest.raises(ValueError):
        find_stack_buckets(0)
    with pytest.raises(ValueError):
        find_stack_buckets(-1)


def test_stack_bucket_weights_returns_full_weight_for_exact_bucket():
    assert stack_bucket_weights(100) == {100: 1.0}


def test_stack_bucket_weights_returns_expected_values_for_87bb():
    weights = stack_bucket_weights(87)
    assert weights[75] == pytest.approx(0.52)
    assert weights[100] == pytest.approx(0.48)
    assert sum(weights.values()) == pytest.approx(1.0)


def test_stack_bucket_weights_clamps_below_and_above_range():
    assert stack_bucket_weights(20) == {30: 1.0}
    assert stack_bucket_weights(250) == {200: 1.0}


def test_stack_bucket_weights_rejects_zero_or_negative():
    with pytest.raises(ValueError):
        stack_bucket_weights(0)
    with pytest.raises(ValueError):
        stack_bucket_weights(-5)


def test_interpolate_action_frequencies_blends_matching_action_sets():
    result = interpolate_action_frequencies(
        lower_frequencies={"raise_2_5bb": 0.70, "fold": 0.30},
        upper_frequencies={"raise_2_5bb": 0.90, "fold": 0.10},
        lower_weight=0.52,
        upper_weight=0.48,
    )

    assert result["raise_2_5bb"] == pytest.approx(0.796)
    assert result["fold"] == pytest.approx(0.204)
    assert sum(result.values()) == pytest.approx(1.0)


def test_interpolate_action_frequencies_handles_missing_actions_as_zero():
    result = interpolate_action_frequencies(
        lower_frequencies={"raise": 1.0},
        upper_frequencies={"call": 1.0},
        lower_weight=0.5,
        upper_weight=0.5,
    )

    assert result["raise"] == pytest.approx(0.5)
    assert result["call"] == pytest.approx(0.5)
    assert sum(result.values()) == pytest.approx(1.0)


def test_interpolate_action_frequencies_rejects_negative_weights():
    with pytest.raises(ValueError):
        interpolate_action_frequencies(
            lower_frequencies={"fold": 1.0},
            upper_frequencies={"fold": 1.0},
            lower_weight=-0.1,
            upper_weight=1.1,
        )


def test_interpolate_action_frequencies_rejects_invalid_weight_sum():
    with pytest.raises(ValueError):
        interpolate_action_frequencies(
            lower_frequencies={"fold": 1.0},
            upper_frequencies={"fold": 1.0},
            lower_weight=0.6,
            upper_weight=0.6,
        )


def test_interpolate_action_frequencies_rejects_frequency_outside_bounds():
    with pytest.raises(ValueError):
        interpolate_action_frequencies(
            lower_frequencies={"fold": 1.2},
            upper_frequencies={"fold": 0.0},
            lower_weight=0.5,
            upper_weight=0.5,
        )


def test_normalize_frequencies_normalizes_correctly():
    result = normalize_frequencies({"raise": 3.0, "fold": 1.0})
    assert result["raise"] == pytest.approx(0.75)
    assert result["fold"] == pytest.approx(0.25)
    assert sum(result.values()) == pytest.approx(1.0)


def test_normalize_frequencies_rejects_empty_dict():
    with pytest.raises(ValueError):
        normalize_frequencies({})


def test_normalize_frequencies_rejects_negative_frequencies():
    with pytest.raises(ValueError):
        normalize_frequencies({"raise": -0.1, "fold": 1.1})


def test_normalize_frequencies_rejects_zero_total():
    with pytest.raises(ValueError):
        normalize_frequencies({"raise": 0.0, "fold": 0.0})


def test_interpolate_hand_strategy_blends_two_hand_strategies():
    lower = {"AKo": {"raise": 0.8, "fold": 0.2}}
    upper = {"AKo": {"raise": 0.6, "fold": 0.4}}

    result = interpolate_hand_strategy(lower, upper, 0.25, 0.75)

    assert result["AKo"]["raise"] == pytest.approx(0.65)
    assert result["AKo"]["fold"] == pytest.approx(0.35)
    assert sum(result["AKo"].values()) == pytest.approx(1.0)


def test_interpolate_hand_strategy_includes_hands_from_both_sides():
    lower = {"AKo": {"raise": 1.0}}
    upper = {"KQo": {"call": 1.0}}

    result = interpolate_hand_strategy(lower, upper, 0.5, 0.5)

    assert set(result) == {"AKo", "KQo"}


def test_interpolate_hand_strategy_renormalizes_single_sided_hands():
    lower = {"AKo": {"raise": 1.0}}
    upper = {}

    result = interpolate_hand_strategy(lower, upper, 0.25, 0.75)

    assert result["AKo"]["raise"] == pytest.approx(1.0)
    assert sum(result["AKo"].values()) == pytest.approx(1.0)


def test_interpolate_hand_strategy_raises_if_blended_hand_total_is_zero():
    lower = {"AKo": {"raise": 0.0, "fold": 0.0}}
    upper = {}

    with pytest.raises(ValueError):
        interpolate_hand_strategy(lower, upper, 0.5, 0.5)
