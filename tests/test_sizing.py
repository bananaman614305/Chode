import pytest

from preflop_engine.sizing import (
    four_bet_size_bb,
    is_five_bet_all_in,
    rfi_open_size_bb,
    sizing_rule_name,
    squeeze_size_bb,
    three_bet_size_bb,
)


def test_rfi_open_size_bb_returns_3_for_btn() -> None:
    assert rfi_open_size_bb("BTN") == pytest.approx(3.0)


def test_rfi_open_size_bb_returns_3_for_sb() -> None:
    assert rfi_open_size_bb("SB") == pytest.approx(3.0)


def test_rfi_open_size_bb_returns_3_for_sb_btn() -> None:
    assert rfi_open_size_bb("SB_BTN") == pytest.approx(3.0)


def test_rfi_open_size_bb_returns_2_5_for_co() -> None:
    assert rfi_open_size_bb("CO") == pytest.approx(2.5)


def test_rfi_open_size_bb_rejects_empty_position() -> None:
    with pytest.raises(ValueError):
        rfi_open_size_bb("")


def test_three_bet_size_bb_returns_9_in_position() -> None:
    assert three_bet_size_bb(True) == pytest.approx(9.0)


def test_three_bet_size_bb_returns_12_out_of_position() -> None:
    assert three_bet_size_bb(False) == pytest.approx(12.0)


def test_squeeze_size_bb_calculates_ip_with_1_caller() -> None:
    assert squeeze_size_bb(2.5, 1, True) == pytest.approx(10.0)


def test_squeeze_size_bb_calculates_oop_with_1_caller() -> None:
    assert squeeze_size_bb(2.5, 1, False) == pytest.approx(12.5)


def test_squeeze_size_bb_calculates_ip_with_2_callers() -> None:
    assert squeeze_size_bb(3.0, 2, True) == pytest.approx(15.0)


def test_squeeze_size_bb_rejects_zero_or_negative_open_size() -> None:
    with pytest.raises(ValueError):
        squeeze_size_bb(0, 1, True)
    with pytest.raises(ValueError):
        squeeze_size_bb(-1, 1, False)


def test_squeeze_size_bb_rejects_zero_or_negative_cold_caller_count() -> None:
    with pytest.raises(ValueError):
        squeeze_size_bb(2.5, 0, True)
    with pytest.raises(ValueError):
        squeeze_size_bb(2.5, -1, False)


def test_four_bet_size_bb_calculates_ip_size() -> None:
    assert four_bet_size_bb(9.0, True) == pytest.approx(20.7)


def test_four_bet_size_bb_calculates_oop_size() -> None:
    assert four_bet_size_bb(12.0, False) == pytest.approx(33.6)


def test_four_bet_size_bb_rejects_zero_or_negative_facing_3bet_size() -> None:
    with pytest.raises(ValueError):
        four_bet_size_bb(0, True)
    with pytest.raises(ValueError):
        four_bet_size_bb(-1, False)


def test_is_five_bet_all_in_returns_true() -> None:
    assert is_five_bet_all_in() is True


def test_sizing_rule_name_returns_expected_strings() -> None:
    assert sizing_rule_name("RFI", position="BTN") == "RFI_BTN_3BB"
    assert sizing_rule_name("RFI", position="CO") == "RFI_CO_2_5BB"
    assert sizing_rule_name("THREE_BET", in_position=True) == "THREE_BET_IP_9BB"
    assert sizing_rule_name("THREE_BET", in_position=False) == "THREE_BET_OOP_12BB"
    assert sizing_rule_name(
        "SQUEEZE", in_position=True, number_of_cold_callers=1
    ) == "SQUEEZE_IP_1CC"
    assert sizing_rule_name(
        "SQUEEZE", in_position=False, number_of_cold_callers=2
    ) == "SQUEEZE_OOP_2CC"
    assert sizing_rule_name("FOUR_BET", in_position=True) == "FOUR_BET_IP_2_3X"
    assert sizing_rule_name("FOUR_BET", in_position=False) == "FOUR_BET_OOP_2_8X"
    assert sizing_rule_name("FIVE_BET") == "FIVE_BET_ALL_IN"


def test_sizing_rule_name_raises_value_error_for_unsupported_spot_type() -> None:
    with pytest.raises(ValueError):
        sizing_rule_name("UNKNOWN")
