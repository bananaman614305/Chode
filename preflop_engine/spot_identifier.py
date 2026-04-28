"""Identify normalized v1 preflop spot types from simplified game-state inputs.

This module only classifies preflop spot *types* (for example, ``RFI`` or
``FACING_3BET``). It does not load strategy charts, does not perform stack
interpolation, and does not make final action decisions.
"""

from __future__ import annotations

from dataclasses import dataclass

VALID_POSITIONS_BY_PLAYERS = {
    2: ["SB_BTN", "BB"],
    3: ["BTN", "SB", "BB"],
    4: ["CO", "BTN", "SB", "BB"],
    5: ["HJ", "CO", "BTN", "SB", "BB"],
    6: ["LJ", "HJ", "CO", "BTN", "SB", "BB"],
    7: ["UTG", "LJ", "HJ", "CO", "BTN", "SB", "BB"],
    8: ["UTG", "UTG1", "LJ", "HJ", "CO", "BTN", "SB", "BB"],
}

ALLOWED_SPOT_TYPES = {
    "RFI",
    "FACING_RFI",
    "FACING_3BET",
    "FACING_4BET",
    "BLIND_DEFENSE",
    "SB_VS_BB",
    "SQUEEZE",
    "COLD_4BET",
    "JAM_CALL",
}

_ALLOWED_ACTION_TYPES = {
    "FOLD",
    "CALL",
    "RAISE",
    "THREE_BET",
    "FOUR_BET",
    "FIVE_BET_ALL_IN",
    "ALL_IN",
}


@dataclass(frozen=True)
class PreflopAction:
    actor_position: str
    action_type: str
    amount_bb: float | None = None


@dataclass(frozen=True)
class PreflopSpot:
    players: int
    hero_position: str
    spot_type: str
    aggressor_position: str | None = None
    opener_position: str | None = None
    three_bettor_position: str | None = None
    four_bettor_position: str | None = None
    number_of_cold_callers: int = 0
    facing_action: str | None = None
    in_position: bool | None = None


def validate_position(players: int, position: str) -> None:
    """Validate that ``position`` is legal for ``players`` table size."""
    if players not in VALID_POSITIONS_BY_PLAYERS:
        raise ValueError(
            f"unsupported players count {players}; expected one of "
            f"{sorted(VALID_POSITIONS_BY_PLAYERS)}"
        )

    valid_positions = VALID_POSITIONS_BY_PLAYERS[players]
    if position not in valid_positions:
        raise ValueError(
            f"invalid position {position!r} for {players}-max; "
            f"expected one of {valid_positions}"
        )


def position_order(players: int) -> list[str]:
    """Return supported positions for ``players`` from earliest to latest."""
    if players not in VALID_POSITIONS_BY_PLAYERS:
        raise ValueError(
            f"unsupported players count {players}; expected one of "
            f"{sorted(VALID_POSITIONS_BY_PLAYERS)}"
        )
    return list(VALID_POSITIONS_BY_PLAYERS[players])


def is_in_position(players: int, hero_position: str, villain_position: str) -> bool:
    """Return whether hero is in position postflop versus villain."""
    validate_position(players, hero_position)
    validate_position(players, villain_position)

    if hero_position == villain_position:
        raise ValueError("hero_position and villain_position must be different")

    if players == 2 and hero_position == "SB_BTN" and villain_position == "BB":
        return True
    if players == 2 and hero_position == "BB" and villain_position == "SB_BTN":
        return False

    if hero_position == "BTN" and villain_position != "BTN":
        return True
    if hero_position == "BB" and villain_position != "SB":
        return False
    if hero_position == "SB":
        return False

    precedence = ["UTG", "UTG1", "LJ", "HJ", "CO", "BTN", "SB", "BB"]
    hero_rank = precedence.index(hero_position)
    villain_rank = precedence.index(villain_position)
    return hero_rank > villain_rank


def _build_spot(
    *,
    players: int,
    hero_position: str,
    spot_type: str,
    aggressor_position: str | None = None,
    opener_position: str | None = None,
    three_bettor_position: str | None = None,
    four_bettor_position: str | None = None,
    number_of_cold_callers: int = 0,
    facing_action: str | None = None,
) -> PreflopSpot:
    if spot_type not in ALLOWED_SPOT_TYPES:
        raise ValueError(f"spot_type must be one of {sorted(ALLOWED_SPOT_TYPES)}")

    in_position = None
    if aggressor_position is not None:
        in_position = is_in_position(players, hero_position, aggressor_position)

    return PreflopSpot(
        players=players,
        hero_position=hero_position,
        spot_type=spot_type,
        aggressor_position=aggressor_position,
        opener_position=opener_position,
        three_bettor_position=three_bettor_position,
        four_bettor_position=four_bettor_position,
        number_of_cold_callers=number_of_cold_callers,
        facing_action=facing_action,
        in_position=in_position,
    )


def identify_preflop_spot(
    players: int,
    hero_position: str,
    actions: list[PreflopAction],
) -> PreflopSpot:
    """Classify a deterministic v1 preflop spot from prior actions."""
    validate_position(players, hero_position)

    opener_position: str | None = None
    three_bettor_position: str | None = None
    four_bettor_position: str | None = None
    latest_all_in_position: str | None = None
    cold_callers = 0
    state = "NO_AGGRESSION"

    for action in actions:
        validate_position(players, action.actor_position)
        if action.action_type not in _ALLOWED_ACTION_TYPES:
            raise ValueError(
                f"unsupported action_type {action.action_type!r}; expected one of "
                f"{sorted(_ALLOWED_ACTION_TYPES)}"
            )

        if action.action_type == "FOLD":
            continue

        if action.action_type == "CALL":
            if state == "NO_AGGRESSION":
                raise ValueError("limps are unsupported in v1 (CALL before any raise)")
            if state == "OPEN_RAISE":
                cold_callers += 1
                continue
            raise ValueError("CALL after 3-bet or later streets is unsupported in v1")

        if action.action_type == "RAISE":
            if state != "NO_AGGRESSION":
                raise ValueError("RAISE is only valid as the original open in v1")
            opener_position = action.actor_position
            state = "OPEN_RAISE"
            continue

        if action.action_type == "THREE_BET":
            if state != "OPEN_RAISE" or opener_position is None:
                raise ValueError("THREE_BET must follow an original RAISE")
            three_bettor_position = action.actor_position
            state = "THREE_BET"
            continue

        if action.action_type == "FOUR_BET":
            if state != "THREE_BET" or three_bettor_position is None:
                raise ValueError("FOUR_BET must follow a THREE_BET")
            four_bettor_position = action.actor_position
            state = "FOUR_BET"
            continue

        if action.action_type in {"FIVE_BET_ALL_IN", "ALL_IN"}:
            if state == "NO_AGGRESSION":
                raise ValueError("ALL_IN before any raise sequence is unsupported in v1")
            latest_all_in_position = action.actor_position
            state = "ALL_IN"
            continue

    if latest_all_in_position is not None:
        return _build_spot(
            players=players,
            hero_position=hero_position,
            spot_type="JAM_CALL",
            aggressor_position=latest_all_in_position,
            opener_position=opener_position,
            three_bettor_position=three_bettor_position,
            four_bettor_position=four_bettor_position,
            number_of_cold_callers=cold_callers,
            facing_action="ALL_IN",
        )

    if opener_position is None:
        return _build_spot(players=players, hero_position=hero_position, spot_type="RFI")

    if three_bettor_position is None:
        if cold_callers > 0:
            return _build_spot(
                players=players,
                hero_position=hero_position,
                spot_type="SQUEEZE",
                aggressor_position=opener_position,
                opener_position=opener_position,
                number_of_cold_callers=cold_callers,
                facing_action="RAISE_PLUS_CALLERS",
            )

        if hero_position == "BB" and opener_position in {"SB", "SB_BTN"}:
            return _build_spot(
                players=players,
                hero_position=hero_position,
                spot_type="SB_VS_BB",
                aggressor_position=opener_position,
                opener_position=opener_position,
                facing_action="RAISE",
            )

        return _build_spot(
            players=players,
            hero_position=hero_position,
            spot_type="FACING_RFI",
            aggressor_position=opener_position,
            opener_position=opener_position,
            facing_action="RAISE",
        )

    if four_bettor_position is None:
        if hero_position != opener_position:
            spot_type = "COLD_4BET"
        else:
            spot_type = "FACING_3BET"

        return _build_spot(
            players=players,
            hero_position=hero_position,
            spot_type=spot_type,
            aggressor_position=three_bettor_position,
            opener_position=opener_position,
            three_bettor_position=three_bettor_position,
            number_of_cold_callers=cold_callers,
            facing_action="THREE_BET",
        )

    return _build_spot(
        players=players,
        hero_position=hero_position,
        spot_type="FACING_4BET",
        aggressor_position=four_bettor_position,
        opener_position=opener_position,
        three_bettor_position=three_bettor_position,
        four_bettor_position=four_bettor_position,
        number_of_cold_callers=cold_callers,
        facing_action="FOUR_BET",
    )
