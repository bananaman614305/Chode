import pytest

from preflop_engine.spot_identifier import (
    PreflopAction,
    identify_preflop_spot,
    is_in_position,
    position_order,
    validate_position,
)


def test_position_order_returns_expected_6max_order():
    assert position_order(6) == ["LJ", "HJ", "CO", "BTN", "SB", "BB"]


def test_position_order_invalid_table_size_raises_value_error():
    with pytest.raises(ValueError):
        position_order(9)


def test_validate_position_accepts_valid_position():
    validate_position(6, "BTN")


def test_validate_position_rejects_invalid_position():
    with pytest.raises(ValueError):
        validate_position(6, "UTG")


def test_is_in_position_btn_vs_bb_is_true():
    assert is_in_position(6, "BTN", "BB") is True


def test_is_in_position_bb_vs_btn_is_false():
    assert is_in_position(6, "BB", "BTN") is False


def test_is_in_position_heads_up_sb_btn_vs_bb_is_true():
    assert is_in_position(2, "SB_BTN", "BB") is True


def test_no_prior_action_returns_rfi():
    spot = identify_preflop_spot(players=6, hero_position="CO", actions=[])
    assert spot.spot_type == "RFI"
    assert spot.facing_action is None


def test_sb_first_in_returns_rfi():
    spot = identify_preflop_spot(players=6, hero_position="SB", actions=[])
    assert spot.spot_type == "RFI"


def test_bb_facing_sb_open_returns_sb_vs_bb():
    spot = identify_preflop_spot(
        players=6,
        hero_position="BB",
        actions=[PreflopAction(actor_position="SB", action_type="RAISE")],
    )
    assert spot.spot_type == "SB_VS_BB"


def test_hero_facing_one_open_returns_facing_rfi():
    spot = identify_preflop_spot(
        players=6,
        hero_position="BTN",
        actions=[PreflopAction(actor_position="HJ", action_type="RAISE")],
    )
    assert spot.spot_type == "FACING_RFI"
    assert spot.opener_position == "HJ"


def test_raise_plus_caller_returns_squeeze_with_caller_count():
    spot = identify_preflop_spot(
        players=6,
        hero_position="BB",
        actions=[
            PreflopAction(actor_position="HJ", action_type="RAISE"),
            PreflopAction(actor_position="CO", action_type="CALL"),
        ],
    )
    assert spot.spot_type == "SQUEEZE"
    assert spot.number_of_cold_callers == 1


def test_facing_3bet_as_original_opener_returns_facing_3bet():
    spot = identify_preflop_spot(
        players=6,
        hero_position="HJ",
        actions=[
            PreflopAction(actor_position="HJ", action_type="RAISE"),
            PreflopAction(actor_position="CO", action_type="THREE_BET"),
        ],
    )
    assert spot.spot_type == "FACING_3BET"


def test_facing_raise_plus_3bet_as_non_opener_returns_cold_4bet():
    spot = identify_preflop_spot(
        players=6,
        hero_position="BTN",
        actions=[
            PreflopAction(actor_position="HJ", action_type="RAISE"),
            PreflopAction(actor_position="CO", action_type="THREE_BET"),
        ],
    )
    assert spot.spot_type == "COLD_4BET"


def test_facing_4bet_returns_facing_4bet():
    spot = identify_preflop_spot(
        players=6,
        hero_position="CO",
        actions=[
            PreflopAction(actor_position="HJ", action_type="RAISE"),
            PreflopAction(actor_position="BTN", action_type="THREE_BET"),
            PreflopAction(actor_position="HJ", action_type="FOUR_BET"),
        ],
    )
    assert spot.spot_type == "FACING_4BET"
    assert spot.four_bettor_position == "HJ"


def test_facing_all_in_returns_jam_call():
    spot = identify_preflop_spot(
        players=6,
        hero_position="HJ",
        actions=[
            PreflopAction(actor_position="LJ", action_type="RAISE"),
            PreflopAction(actor_position="CO", action_type="THREE_BET"),
            PreflopAction(actor_position="LJ", action_type="FIVE_BET_ALL_IN"),
        ],
    )
    assert spot.spot_type == "JAM_CALL"
    assert spot.facing_action == "ALL_IN"


def test_limp_call_before_any_raise_raises_value_error():
    with pytest.raises(ValueError):
        identify_preflop_spot(
            players=6,
            hero_position="BTN",
            actions=[PreflopAction(actor_position="LJ", action_type="CALL")],
        )


def test_unsupported_action_type_raises_value_error():
    with pytest.raises(ValueError):
        identify_preflop_spot(
            players=6,
            hero_position="BTN",
            actions=[PreflopAction(actor_position="LJ", action_type="CHECK")],
        )


def test_invalid_actor_position_raises_value_error():
    with pytest.raises(ValueError):
        identify_preflop_spot(
            players=6,
            hero_position="BTN",
            actions=[PreflopAction(actor_position="UTG", action_type="RAISE")],
        )
