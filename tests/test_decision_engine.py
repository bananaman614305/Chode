import pytest

from preflop_engine.chart_loader import ChartKey
from preflop_engine.chart_schema import PreflopChart
from preflop_engine.decision_engine import (
    PreflopDecisionRequest,
    build_chart_key,
    get_hand_frequencies_from_chart,
    get_preflop_action_frequencies,
    request_from_spot,
)
from preflop_engine.spot_identifier import PreflopSpot


def _chart(
    *,
    stack_bucket_bb: int,
    hero_position: str = "BTN",
    villain_position: str = "HJ",
    strategy: dict[str, dict[str, float]] | None = None,
) -> PreflopChart:
    return PreflopChart(
        players=6,
        stack_bucket_bb=stack_bucket_bb,
        spot_type="FACING_RFI",
        hero_position=hero_position,
        villain_position=villain_position,
        actions=["FOLD", "CALL", "RAISE_9.0"],
        strategy=strategy
        or {
            "AKs": {"FOLD": 0.0, "CALL": 0.2, "RAISE_9.0": 0.8},
        },
        open_size_bb=2.5,
        in_position=True,
        number_of_cold_callers=0,
    )


def _request(actual_stack_bb: float, hero_hand: str = "AKs") -> PreflopDecisionRequest:
    return PreflopDecisionRequest(
        players=6,
        hero_position="BTN",
        hero_hand=hero_hand,
        spot_type="FACING_RFI",
        actual_stack_bb=actual_stack_bb,
        villain_position="HJ",
        open_size_bb=2.5,
        in_position=True,
        number_of_cold_callers=0,
    )


def test_request_from_spot_maps_fields_correctly():
    spot = PreflopSpot(
        players=6,
        hero_position="BTN",
        spot_type="FACING_RFI",
        aggressor_position="HJ",
        number_of_cold_callers=1,
        in_position=True,
    )

    request = request_from_spot(
        spot=spot,
        hero_hand="AKs",
        actual_stack_bb=100,
        open_size_bb=2.5,
        three_bet_size_bb=9.0,
    )

    assert request.players == 6
    assert request.hero_position == "BTN"
    assert request.hero_hand == "AKs"
    assert request.spot_type == "FACING_RFI"
    assert request.actual_stack_bb == 100
    assert request.villain_position == "HJ"
    assert request.open_size_bb == 2.5
    assert request.three_bet_size_bb == 9.0
    assert request.in_position is True
    assert request.number_of_cold_callers == 1


def test_build_chart_key_creates_expected_key():
    request = _request(actual_stack_bb=100)

    key = build_chart_key(request, stack_bucket_bb=100)

    assert key == ChartKey(
        players=6,
        stack_bucket_bb=100,
        spot_type="FACING_RFI",
        hero_position="BTN",
        villain_position="HJ",
        open_size_bb=2.5,
        three_bet_size_bb=None,
        four_bet_size_bb=None,
        squeeze_size_bb=None,
        in_position=True,
        number_of_cold_callers=0,
    )


def test_get_hand_frequencies_from_chart_returns_frequencies():
    chart = _chart(stack_bucket_bb=100)

    result = get_hand_frequencies_from_chart(chart, "AKs")

    assert result["CALL"] == pytest.approx(0.2)
    assert result["RAISE_9.0"] == pytest.approx(0.8)


def test_get_hand_frequencies_from_chart_raises_key_error_for_missing_hand():
    chart = _chart(stack_bucket_bb=100)

    with pytest.raises(KeyError, match="Hand 'QQ'"):
        get_hand_frequencies_from_chart(chart, "QQ")


def test_get_preflop_action_frequencies_returns_exact_bucket_strategy_when_exact_stack():
    request = _request(actual_stack_bb=100)
    chart_100 = _chart(
        stack_bucket_bb=100,
        strategy={"AKs": {"FOLD": 0.1, "CALL": 0.3, "RAISE_9.0": 0.6}},
    )
    key_100 = build_chart_key(request, 100)
    charts = {key_100: chart_100}

    result = get_preflop_action_frequencies(charts, request)

    assert result.bucket_weights == {100: 1.0}
    assert result.action_frequencies == pytest.approx(
        {"FOLD": 0.1, "CALL": 0.3, "RAISE_9.0": 0.6}
    )


def test_get_preflop_action_frequencies_interpolates_between_75_and_100_at_87bb():
    request = _request(actual_stack_bb=87)
    chart_75 = _chart(
        stack_bucket_bb=75,
        strategy={"AKs": {"FOLD": 0.4, "CALL": 0.1, "RAISE_9.0": 0.5}},
    )
    chart_100 = _chart(
        stack_bucket_bb=100,
        strategy={"AKs": {"FOLD": 0.1, "CALL": 0.4, "RAISE_9.0": 0.5}},
    )
    charts = {
        build_chart_key(request, 75): chart_75,
        build_chart_key(request, 100): chart_100,
    }

    result = get_preflop_action_frequencies(charts, request)

    assert result.bucket_weights[75] == pytest.approx(0.52)
    assert result.bucket_weights[100] == pytest.approx(0.48)
    assert result.action_frequencies["FOLD"] == pytest.approx(0.256)
    assert result.action_frequencies["CALL"] == pytest.approx(0.244)
    assert result.action_frequencies["RAISE_9.0"] == pytest.approx(0.5)


def test_get_preflop_action_frequencies_includes_chart_keys_used():
    request = _request(actual_stack_bb=87)
    key_75 = build_chart_key(request, 75)
    key_100 = build_chart_key(request, 100)
    charts = {
        key_75: _chart(stack_bucket_bb=75),
        key_100: _chart(stack_bucket_bb=100),
    }

    result = get_preflop_action_frequencies(charts, request)

    assert result.chart_keys_used == [key_75, key_100]


def test_get_preflop_action_frequencies_raises_key_error_for_missing_chart():
    request = _request(actual_stack_bb=87)
    charts = {build_chart_key(request, 75): _chart(stack_bucket_bb=75)}

    with pytest.raises(KeyError, match="Missing required chart"):
        get_preflop_action_frequencies(charts, request)


def test_get_preflop_action_frequencies_raises_key_error_for_missing_hand():
    request = _request(actual_stack_bb=100, hero_hand="QQ")
    chart_100 = _chart(stack_bucket_bb=100, strategy={"AKs": {"FOLD": 0.0, "CALL": 1.0}})
    charts = {build_chart_key(request, 100): chart_100}

    with pytest.raises(KeyError, match="Missing hero hand 'QQ'"):
        get_preflop_action_frequencies(charts, request)


def test_get_preflop_action_frequencies_rejects_invalid_stack():
    request = _request(actual_stack_bb=0)

    with pytest.raises(ValueError, match="actual_stack_bb"):
        get_preflop_action_frequencies({}, request)
