"""Pydantic schemas for precomputed preflop chart data."""

from __future__ import annotations

import re
from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SUPPORTED_PLAYERS = {2, 3, 4, 5, 6, 7, 8}
STACK_BUCKETS_BB = {30, 50, 75, 100, 150, 200}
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

_PAIR_HAND_PATTERN = re.compile(r"^([AKQJT98765432])\1$")
_NON_PAIR_HAND_PATTERN = re.compile(r"^([AKQJT98765432])([AKQJT98765432])(s|o)$")
_RANK_ORDER = "AKQJT98765432"


def is_valid_169_hand_code(hand: str) -> bool:
    """Return True when ``hand`` is a valid 169-hand preflop code."""
    if not isinstance(hand, str):
        return False

    if _PAIR_HAND_PATTERN.match(hand):
        return True

    non_pair_match = _NON_PAIR_HAND_PATTERN.match(hand)
    if not non_pair_match:
        return False

    first_rank, second_rank, _suitedness = non_pair_match.groups()

    if first_rank == second_rank:
        return False

    return _RANK_ORDER.index(first_rank) < _RANK_ORDER.index(second_rank)


class PreflopChart(BaseModel):
    """Schema for offline precomputed preflop strategy charts."""

    model_config: ClassVar[ConfigDict] = ConfigDict(extra="forbid")

    game: str = "NLHE"
    players: int
    stack_bucket_bb: int
    spot_type: str
    hero_position: str
    villain_position: str | None = None
    facing_action: str | None = None
    actions: list[str]
    strategy: dict[str, dict[str, float]]
    open_size_bb: float | None = None
    three_bet_size_bb: float | None = None
    four_bet_size_bb: float | None = None
    squeeze_size_bb: float | None = None
    sizing_rule: str | None = None
    in_position: bool | None = None
    number_of_cold_callers: int = Field(default=0, ge=0)

    @field_validator("players")
    @classmethod
    def validate_players(cls, value: int) -> int:
        if value not in SUPPORTED_PLAYERS:
            raise ValueError(f"players must be one of {sorted(SUPPORTED_PLAYERS)}")
        return value

    @field_validator("stack_bucket_bb")
    @classmethod
    def validate_stack_bucket(cls, value: int) -> int:
        if value not in STACK_BUCKETS_BB:
            raise ValueError(
                f"stack_bucket_bb must be one of {sorted(STACK_BUCKETS_BB)}"
            )
        return value

    @field_validator("spot_type")
    @classmethod
    def validate_spot_type(cls, value: str) -> str:
        if value not in ALLOWED_SPOT_TYPES:
            raise ValueError(f"spot_type must be one of {sorted(ALLOWED_SPOT_TYPES)}")
        return value

    @field_validator("actions")
    @classmethod
    def validate_actions(cls, value: list[str]) -> list[str]:
        if not value:
            raise ValueError("actions cannot be empty")
        return value

    @model_validator(mode="after")
    def validate_positions_and_strategy(self) -> "PreflopChart":
        valid_positions = VALID_POSITIONS_BY_PLAYERS[self.players]

        if self.hero_position not in valid_positions:
            raise ValueError(
                f"hero_position {self.hero_position!r} is invalid for "
                f"{self.players}-max; expected one of {valid_positions}"
            )

        if (
            self.villain_position is not None
            and self.villain_position not in valid_positions
        ):
            raise ValueError(
                f"villain_position {self.villain_position!r} is invalid for "
                f"{self.players}-max; expected one of {valid_positions}"
            )

        action_set = set(self.actions)
        for hand, frequencies in self.strategy.items():
            if not is_valid_169_hand_code(hand):
                raise ValueError(f"invalid 169-hand code: {hand!r}")

            for action, frequency in frequencies.items():
                if action not in action_set:
                    raise ValueError(
                        f"action {action!r} in strategy[{hand!r}] must exist in actions"
                    )
                if not 0.0 <= frequency <= 1.0:
                    raise ValueError(
                        f"frequency for {hand!r}/{action!r} must be between 0 and 1"
                    )

            if abs(sum(frequencies.values()) - 1.0) > 0.001:
                raise ValueError(
                    f"frequencies for {hand!r} must sum to approximately 1.0"
                )

        return self
