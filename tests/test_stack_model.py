import pytest

from preflop_engine.stack_model import (
    average_effective_stack_bb,
    clamp_stack_bb,
    contextual_open_stack_bb,
    effective_stack_bb,
    shortest_effective_stack_bb,
)


def test_effective_stack_bb_returns_min_stack() -> None:
    assert effective_stack_bb(100, 80) == pytest.approx(80)


def test_effective_stack_bb_rejects_zero_or_negative_stacks() -> None:
    with pytest.raises(ValueError):
        effective_stack_bb(0, 50)
    with pytest.raises(ValueError):
        effective_stack_bb(50, -1)


def test_average_effective_stack_bb_with_multiple_villains() -> None:
    # effective values: min(100,120)=100, min(100,50)=50, min(100,80)=80
    assert average_effective_stack_bb(100, [120, 50, 80]) == pytest.approx(76.6666666667)


def test_average_effective_stack_bb_returns_none_for_empty_list() -> None:
    assert average_effective_stack_bb(100, []) is None


def test_average_effective_stack_bb_rejects_invalid_stacks() -> None:
    with pytest.raises(ValueError):
        average_effective_stack_bb(0, [50])
    with pytest.raises(ValueError):
        average_effective_stack_bb(100, [50, 0])


def test_shortest_effective_stack_bb_with_multiple_villains() -> None:
    # effective values: 90, 40, 75 => shortest 40
    assert shortest_effective_stack_bb(90, [120, 40, 75]) == pytest.approx(40)


def test_shortest_effective_stack_bb_returns_none_for_empty_list() -> None:
    assert shortest_effective_stack_bb(100, []) is None


def test_shortest_effective_stack_bb_rejects_invalid_stacks() -> None:
    with pytest.raises(ValueError):
        shortest_effective_stack_bb(0, [20])
    with pytest.raises(ValueError):
        shortest_effective_stack_bb(100, [20, -5])


def test_contextual_open_stack_bb_with_full_inputs() -> None:
    # eff_vs_bb=min(100,70)=70
    # eff_vs_sb=min(100,50)=50
    # avg_behind = avg(min(100,120), min(100,80), min(100,40)) = avg(100,80,40) = 73.3333333333
    # shortest_dangerous = min(min(100,60), min(100,30)) = 30
    # context = 0.45*70 + 0.25*50 + 0.20*73.3333333333 + 0.10*30 = 61.6666666667
    result = contextual_open_stack_bb(
        hero_stack_bb=100,
        sb_stack_bb=50,
        bb_stack_bb=70,
        players_behind_stacks_bb=[120, 80, 40],
        dangerous_stacks_behind_bb=[60, 30],
    )
    assert result == pytest.approx(61.6666666667)


def test_contextual_open_stack_bb_players_behind_fallback() -> None:
    # eff_vs_bb=80, eff_vs_sb=60
    # avg_behind fallback=(80+60)/2=70
    # shortest_dangerous=min(min(100,90), min(100,75))=75
    # context=0.45*80+0.25*60+0.20*70+0.10*75=72.5
    result = contextual_open_stack_bb(
        hero_stack_bb=100,
        sb_stack_bb=60,
        bb_stack_bb=80,
        players_behind_stacks_bb=[],
        dangerous_stacks_behind_bb=[90, 75],
    )
    assert result == pytest.approx(72.5)


def test_contextual_open_stack_bb_dangerous_fallback() -> None:
    # eff_vs_bb=80, eff_vs_sb=60
    # avg_behind=avg(min(100,120),min(100,40))=70
    # shortest_dangerous fallback=min(80,60)=60
    # context=0.45*80+0.25*60+0.20*70+0.10*60=71
    result = contextual_open_stack_bb(
        hero_stack_bb=100,
        sb_stack_bb=60,
        bb_stack_bb=80,
        players_behind_stacks_bb=[120, 40],
        dangerous_stacks_behind_bb=[],
    )
    assert result == pytest.approx(71)


def test_contextual_open_stack_bb_rejects_invalid_stacks() -> None:
    with pytest.raises(ValueError):
        contextual_open_stack_bb(0, 40, 50)
    with pytest.raises(ValueError):
        contextual_open_stack_bb(100, 40, 50, players_behind_stacks_bb=[30, 0])
    with pytest.raises(ValueError):
        contextual_open_stack_bb(100, 40, 50, dangerous_stacks_behind_bb=[-1])


def test_clamp_stack_bb_clamps_below_30_to_30() -> None:
    assert clamp_stack_bb(20) == pytest.approx(30)


def test_clamp_stack_bb_clamps_above_200_to_200() -> None:
    assert clamp_stack_bb(250) == pytest.approx(200)


def test_clamp_stack_bb_leaves_in_range_values_unchanged() -> None:
    assert clamp_stack_bb(80) == pytest.approx(80)


def test_clamp_stack_bb_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError):
        clamp_stack_bb(0)
    with pytest.raises(ValueError):
        clamp_stack_bb(50, min_bb=0, max_bb=100)
    with pytest.raises(ValueError):
        clamp_stack_bb(50, min_bb=120, max_bb=100)
