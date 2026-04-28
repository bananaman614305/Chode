"""Fixed v1 preflop sizing rules.

This module encodes deterministic preflop sizing rules for v1.
It does not choose actions, does not load charts, does not solve poker
hands, and does not handle postflop logic.
"""

BTN_OPEN_SIZE_BB = 3.0
SB_OPEN_SIZE_BB = 3.0
DEFAULT_OPEN_SIZE_BB = 2.5
IP_THREE_BET_SIZE_BB = 9.0
OOP_THREE_BET_SIZE_BB = 12.0
IP_FOUR_BET_MULTIPLIER = 2.3
OOP_FOUR_BET_MULTIPLIER = 2.8


def rfi_open_size_bb(position: str) -> float:
    if not position:
        raise ValueError("position must be non-empty")

    if position in {"BTN", "SB", "SB_BTN"}:
        return BTN_OPEN_SIZE_BB

    return DEFAULT_OPEN_SIZE_BB


def three_bet_size_bb(in_position: bool) -> float:
    if in_position:
        return IP_THREE_BET_SIZE_BB

    return OOP_THREE_BET_SIZE_BB


def squeeze_size_bb(
    original_open_size_bb: float,
    number_of_cold_callers: int,
    in_position: bool,
) -> float:
    if original_open_size_bb <= 0:
        raise ValueError("original_open_size_bb must be > 0")
    if number_of_cold_callers < 1:
        raise ValueError("number_of_cold_callers must be >= 1")

    if in_position:
        return float((3 + number_of_cold_callers) * original_open_size_bb)

    return float((4 + number_of_cold_callers) * original_open_size_bb)


def four_bet_size_bb(
    facing_three_bet_size_bb: float,
    in_position: bool,
) -> float:
    if facing_three_bet_size_bb <= 0:
        raise ValueError("facing_three_bet_size_bb must be > 0")

    if in_position:
        return IP_FOUR_BET_MULTIPLIER * facing_three_bet_size_bb

    return OOP_FOUR_BET_MULTIPLIER * facing_three_bet_size_bb


def is_five_bet_all_in() -> bool:
    return True


def sizing_rule_name(
    spot_type: str,
    position: str | None = None,
    in_position: bool | None = None,
    number_of_cold_callers: int = 0,
) -> str:
    if spot_type == "RFI":
        if not position:
            raise ValueError("position is required for RFI")
        open_size = rfi_open_size_bb(position)
        if open_size == 3.0:
            return f"RFI_{position}_3BB"
        return f"RFI_{position}_2_5BB"

    if spot_type == "THREE_BET":
        if in_position is None:
            raise ValueError("in_position is required for THREE_BET")
        return "THREE_BET_IP_9BB" if in_position else "THREE_BET_OOP_12BB"

    if spot_type == "SQUEEZE":
        if in_position is None:
            raise ValueError("in_position is required for SQUEEZE")
        if number_of_cold_callers < 1:
            raise ValueError("number_of_cold_callers must be >= 1 for SQUEEZE")
        return (
            f"SQUEEZE_IP_{number_of_cold_callers}CC"
            if in_position
            else f"SQUEEZE_OOP_{number_of_cold_callers}CC"
        )

    if spot_type == "FOUR_BET":
        if in_position is None:
            raise ValueError("in_position is required for FOUR_BET")
        return "FOUR_BET_IP_2_3X" if in_position else "FOUR_BET_OOP_2_8X"

    if spot_type == "FIVE_BET":
        return "FIVE_BET_ALL_IN"

    raise ValueError(f"Unsupported spot_type: {spot_type}")
