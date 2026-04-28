import json

import pytest

from preflop_engine.chart_loader import ChartKey
from preflop_engine.decision_engine import PreflopDecisionRequest, PreflopDecisionResult
from preflop_engine.logger import (
    append_log_record,
    decision_result_to_log_record,
    log_decision_result,
    read_log_records,
)


def _decision_result() -> PreflopDecisionResult:
    request = PreflopDecisionRequest(
        players=6,
        hero_position="BTN",
        hero_hand="AKs",
        spot_type="FACING_RFI",
        actual_stack_bb=87.0,
        villain_position="HJ",
        open_size_bb=2.5,
        in_position=True,
        number_of_cold_callers=0,
    )
    chart_keys = [
        ChartKey(
            players=6,
            stack_bucket_bb=75,
            spot_type="FACING_RFI",
            hero_position="BTN",
            villain_position="HJ",
            open_size_bb=2.5,
            in_position=True,
            number_of_cold_callers=0,
        ),
        ChartKey(
            players=6,
            stack_bucket_bb=100,
            spot_type="FACING_RFI",
            hero_position="BTN",
            villain_position="HJ",
            open_size_bb=2.5,
            in_position=True,
            number_of_cold_callers=0,
        ),
    ]

    return PreflopDecisionResult(
        request=request,
        bucket_weights={75: 0.52, 100: 0.48},
        chart_keys_used=chart_keys,
        action_frequencies={"FOLD": 0.1, "CALL": 0.3, "RAISE_9.0": 0.6},
    )


def test_decision_result_to_log_record_maps_fields_correctly():
    result = _decision_result()

    record = decision_result_to_log_record(result)

    assert record.timestamp_utc.endswith("+00:00")
    assert record.players == result.request.players
    assert record.hero_position == result.request.hero_position
    assert record.hero_hand == result.request.hero_hand
    assert record.spot_type == result.request.spot_type
    assert record.actual_stack_bb == result.request.actual_stack_bb
    assert record.bucket_weights == result.bucket_weights
    assert record.action_frequencies == result.action_frequencies


def test_decision_result_to_log_record_chart_keys_are_json_serializable_dicts():
    record = decision_result_to_log_record(_decision_result())

    assert isinstance(record.chart_keys_used, list)
    assert all(isinstance(key, dict) for key in record.chart_keys_used)
    assert record.chart_keys_used[0]["stack_bucket_bb"] == 75
    json.dumps(record.chart_keys_used)


def test_decision_result_to_log_record_optional_metadata_is_preserved():
    record = decision_result_to_log_record(
        _decision_result(),
        selected_action="RAISE_9.0",
        hand_id="hand-123",
        table_id="table-7",
        notes="hero timed down",
    )

    assert record.selected_action == "RAISE_9.0"
    assert record.hand_id == "hand-123"
    assert record.table_id == "table-7"
    assert record.notes == "hero timed down"


def test_append_log_record_creates_parent_directories(tmp_path):
    result = _decision_result()
    record = decision_result_to_log_record(result)
    target = tmp_path / "nested" / "logs" / "preflop.jsonl"

    append_log_record(record, target)

    assert target.exists()


def test_append_log_record_writes_one_valid_jsonl_line(tmp_path):
    record = decision_result_to_log_record(_decision_result())
    target = tmp_path / "preflop.jsonl"

    append_log_record(record, target)

    lines = target.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert json.loads(lines[0])["hero_hand"] == "AKs"


def test_read_log_records_returns_empty_list_for_missing_file(tmp_path):
    target = tmp_path / "does_not_exist.jsonl"

    assert read_log_records(target) == []


def test_read_log_records_reads_multiple_records(tmp_path):
    target = tmp_path / "preflop.jsonl"
    first = decision_result_to_log_record(_decision_result(), hand_id="h1")
    second = decision_result_to_log_record(_decision_result(), hand_id="h2")

    append_log_record(first, target)
    append_log_record(second, target)

    rows = read_log_records(target)
    assert len(rows) == 2
    assert rows[0]["hand_id"] == "h1"
    assert rows[1]["hand_id"] == "h2"


def test_read_log_records_ignores_blank_lines(tmp_path):
    target = tmp_path / "preflop.jsonl"
    target.write_text(
        '{"hero_hand":"AKs"}\n\n   \n{"hero_hand":"QQ"}\n',
        encoding="utf-8",
    )

    rows = read_log_records(target)

    assert rows == [{"hero_hand": "AKs"}, {"hero_hand": "QQ"}]


def test_read_log_records_raises_value_error_for_invalid_json_line(tmp_path):
    target = tmp_path / "preflop.jsonl"
    target.write_text('{"hero_hand":"AKs"}\nnot-json\n', encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON on line 2"):
        read_log_records(target)


def test_log_decision_result_writes_and_returns_record(tmp_path):
    target = tmp_path / "preflop.jsonl"
    result = _decision_result()

    record = log_decision_result(
        result,
        target,
        selected_action="CALL",
        hand_id="h-42",
        table_id="t-9",
        notes="reviewed",
    )

    rows = read_log_records(target)

    assert len(rows) == 1
    assert rows[0]["selected_action"] == "CALL"
    assert rows[0]["hand_id"] == "h-42"
    assert rows[0]["table_id"] == "t-9"
    assert rows[0]["notes"] == "reviewed"
    assert rows[0]["hero_hand"] == record.hero_hand
