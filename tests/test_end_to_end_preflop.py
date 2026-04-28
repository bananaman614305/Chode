"""End-to-end preflop smoke tests using intentionally fake dummy charts.

These fixtures validate chart loading + stack interpolation + logging wiring only,
not poker strategy quality.
"""

import pytest

from preflop_engine.chart_loader import load_charts_from_directory
from preflop_engine.decision_engine import (
    PreflopDecisionRequest,
    get_preflop_action_frequencies,
)
from preflop_engine.logger import log_decision_result, read_log_records


@pytest.fixture
def dummy_charts():
    return load_charts_from_directory("data/charts")


def test_end_to_end_preflop_interpolation_smoke_test(dummy_charts):
    request = PreflopDecisionRequest(
        players=6,
        hero_position="BTN",
        hero_hand="A5s",
        spot_type="RFI",
        actual_stack_bb=87,
        open_size_bb=3.0,
        number_of_cold_callers=0,
    )

    result = get_preflop_action_frequencies(dummy_charts, request)

    assert result.bucket_weights[75] == pytest.approx(0.52)
    assert result.bucket_weights[100] == pytest.approx(0.48)
    assert result.action_frequencies["raise_3bb"] == pytest.approx(0.796)
    assert result.action_frequencies["fold"] == pytest.approx(0.204)
    assert len(result.chart_keys_used) == 2


def test_end_to_end_preflop_exact_bucket_uses_100bb_chart_only(dummy_charts):
    request = PreflopDecisionRequest(
        players=6,
        hero_position="BTN",
        hero_hand="KQo",
        spot_type="RFI",
        actual_stack_bb=100,
        open_size_bb=3.0,
        number_of_cold_callers=0,
    )

    result = get_preflop_action_frequencies(dummy_charts, request)

    assert result.bucket_weights == {100: 1.0}
    assert len(result.chart_keys_used) == 1
    assert result.chart_keys_used[0].stack_bucket_bb == 100
    assert result.action_frequencies["raise_3bb"] == pytest.approx(0.65)
    assert result.action_frequencies["fold"] == pytest.approx(0.35)


def test_end_to_end_preflop_logs_result_and_reads_jsonl(tmp_path, dummy_charts):
    request = PreflopDecisionRequest(
        players=6,
        hero_position="BTN",
        hero_hand="A5s",
        spot_type="RFI",
        actual_stack_bb=87,
        open_size_bb=3.0,
        number_of_cold_callers=0,
    )
    result = get_preflop_action_frequencies(dummy_charts, request)

    log_path = tmp_path / "preflop_smoke.jsonl"
    log_decision_result(result, log_path)

    rows = read_log_records(log_path)

    assert len(rows) == 1
    assert rows[0]["hero_hand"] == "A5s"
    assert rows[0]["spot_type"] == "RFI"
    assert "raise_3bb" in rows[0]["action_frequencies"]
    assert "fold" in rows[0]["action_frequencies"]
