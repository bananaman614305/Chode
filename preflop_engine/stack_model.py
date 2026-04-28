"""Utilities for preflop stack-depth modeling.

This module only models stack depth values for preflop contexts.
It does not identify spots, load charts, or make poker decisions.
"""


def effective_stack_bb(hero_stack_bb: float, villain_stack_bb: float) -> float:
    """Return the effective stack between hero and a single villain."""
    if hero_stack_bb <= 0 or villain_stack_bb <= 0:
        raise ValueError("Stacks must be greater than zero.")
    return min(hero_stack_bb, villain_stack_bb)


def average_effective_stack_bb(
    hero_stack_bb: float, villain_stacks_bb: list[float]
) -> float | None:
    """Return average effective stack against a list of villains."""
    if hero_stack_bb <= 0:
        raise ValueError("Hero stack must be greater than zero.")
    if not villain_stacks_bb:
        return None
    if any(stack <= 0 for stack in villain_stacks_bb):
        raise ValueError("Villain stacks must be greater than zero.")

    effective_stacks = [min(hero_stack_bb, stack) for stack in villain_stacks_bb]
    return sum(effective_stacks) / len(effective_stacks)


def shortest_effective_stack_bb(
    hero_stack_bb: float, villain_stacks_bb: list[float]
) -> float | None:
    """Return shortest effective stack against a list of villains."""
    if hero_stack_bb <= 0:
        raise ValueError("Hero stack must be greater than zero.")
    if not villain_stacks_bb:
        return None
    if any(stack <= 0 for stack in villain_stacks_bb):
        raise ValueError("Villain stacks must be greater than zero.")

    return min(min(hero_stack_bb, stack) for stack in villain_stacks_bb)


def contextual_open_stack_bb(
    hero_stack_bb: float,
    sb_stack_bb: float,
    bb_stack_bb: float,
    players_behind_stacks_bb: list[float] | None = None,
    dangerous_stacks_behind_bb: list[float] | None = None,
) -> float:
    """Compute weighted contextual stack for unopened preflop RFI spots."""
    if hero_stack_bb <= 0 or sb_stack_bb <= 0 or bb_stack_bb <= 0:
        raise ValueError("Hero, SB, and BB stacks must be greater than zero.")

    players_behind_stacks_bb = players_behind_stacks_bb or []
    dangerous_stacks_behind_bb = dangerous_stacks_behind_bb or []

    if any(stack <= 0 for stack in players_behind_stacks_bb):
        raise ValueError("Players-behind stacks must be greater than zero.")
    if any(stack <= 0 for stack in dangerous_stacks_behind_bb):
        raise ValueError("Dangerous stacks must be greater than zero.")

    eff_vs_bb = min(hero_stack_bb, bb_stack_bb)
    eff_vs_sb = min(hero_stack_bb, sb_stack_bb)

    avg_behind = average_effective_stack_bb(hero_stack_bb, players_behind_stacks_bb)
    if avg_behind is None:
        avg_behind = (eff_vs_sb + eff_vs_bb) / 2

    shortest_dangerous = shortest_effective_stack_bb(
        hero_stack_bb, dangerous_stacks_behind_bb
    )
    if shortest_dangerous is None:
        shortest_dangerous = min(eff_vs_sb, eff_vs_bb)

    return (
        0.45 * eff_vs_bb
        + 0.25 * eff_vs_sb
        + 0.20 * avg_behind
        + 0.10 * shortest_dangerous
    )


def clamp_stack_bb(stack_bb: float, min_bb: float = 30, max_bb: float = 200) -> float:
    """Clamp a stack value to the configured bounds."""
    if stack_bb <= 0:
        raise ValueError("Stack must be greater than zero.")
    if min_bb <= 0 or max_bb <= 0 or min_bb > max_bb:
        raise ValueError("Invalid clamp bounds.")
    return max(min_bb, min(stack_bb, max_bb))
