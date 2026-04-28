import pytest
from pydantic import ValidationError

from preflop_engine.chart_schema import PreflopChart


def _valid_payload():
    return {
        "players": 6,
        "stack_bucket_bb": 100,
        "spot_type": "RFI",
        "hero_position": "HJ",
        "villain_position": "BB",
        "actions": ["FOLD", "RAISE_2.5"],
        "strategy": {
            "AA": {"FOLD": 0.0, "RAISE_2.5": 1.0},
            "AKs": {"FOLD": 0.2, "RAISE_2.5": 0.8},
        },
        "number_of_cold_callers": 0,
    }


def test_valid_chart_succeeds():
    chart = PreflopChart(**_valid_payload())
    assert chart.players == 6


def test_invalid_player_count_fails():
    payload = _valid_payload()
    payload["players"] = 9
    with pytest.raises(ValidationError):
        PreflopChart(**payload)


def test_invalid_stack_bucket_fails():
    payload = _valid_payload()
    payload["stack_bucket_bb"] = 40
    with pytest.raises(ValidationError):
        PreflopChart(**payload)


def test_invalid_hero_position_fails():
    payload = _valid_payload()
    payload["hero_position"] = "UTG1"
    with pytest.raises(ValidationError):
        PreflopChart(**payload)


def test_invalid_spot_type_fails():
    payload = _valid_payload()
    payload["spot_type"] = "THREE_BET"
    with pytest.raises(ValidationError):
        PreflopChart(**payload)


def test_invalid_hand_code_fails():
    payload = _valid_payload()
    payload["strategy"] = {"AK": {"FOLD": 0.0, "RAISE_2.5": 1.0}}
    with pytest.raises(ValidationError):
        PreflopChart(**payload)


def test_invalid_action_fails():
    payload = _valid_payload()
    payload["strategy"] = {"AA": {"CALL": 1.0}}
    with pytest.raises(ValidationError):
        PreflopChart(**payload)


def test_frequencies_not_summing_to_one_fail():
    payload = _valid_payload()
    payload["strategy"] = {"AA": {"FOLD": 0.2, "RAISE_2.5": 0.7}}
    with pytest.raises(ValidationError):
        PreflopChart(**payload)


def test_negative_cold_callers_fail():
    payload = _valid_payload()
    payload["number_of_cold_callers"] = -1
    with pytest.raises(ValidationError):
        PreflopChart(**payload)
