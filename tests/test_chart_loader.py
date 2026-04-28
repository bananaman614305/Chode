import json

import pytest
from pydantic import ValidationError

from preflop_engine.chart_loader import (
    ChartKey,
    chart_key,
    get_chart,
    load_chart_from_file,
    load_charts_from_directory,
)


def _valid_payload(**overrides):
    payload = {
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
    payload.update(overrides)
    return payload


def _write_chart(path, payload):
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_load_chart_from_file_valid_json_succeeds(tmp_path):
    chart_path = tmp_path / "chart.json"
    _write_chart(chart_path, _valid_payload())

    chart = load_chart_from_file(chart_path)

    assert chart.players == 6
    assert chart.spot_type == "RFI"


def test_load_chart_from_file_missing_file_raises(tmp_path):
    missing = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):
        load_chart_from_file(missing)


def test_load_chart_from_file_invalid_json_raises_value_error(tmp_path):
    bad_json = tmp_path / "bad.json"
    bad_json.write_text("{not valid json", encoding="utf-8")

    with pytest.raises(ValueError, match="Invalid JSON"):
        load_chart_from_file(bad_json)


def test_load_chart_from_file_invalid_chart_raises_validation_error(tmp_path):
    invalid_chart = tmp_path / "invalid_chart.json"
    _write_chart(invalid_chart, _valid_payload(players=9))

    with pytest.raises(ValidationError):
        load_chart_from_file(invalid_chart)


def test_load_charts_from_directory_recursively_loads_multiple_json_charts(tmp_path):
    _write_chart(tmp_path / "chart_a.json", _valid_payload(hero_position="HJ"))
    nested = tmp_path / "nested"
    nested.mkdir()
    _write_chart(nested / "chart_b.json", _valid_payload(hero_position="CO"))

    charts = load_charts_from_directory(tmp_path)

    assert len(charts) == 2


def test_load_charts_from_directory_ignores_non_json_files(tmp_path):
    _write_chart(tmp_path / "chart.json", _valid_payload())
    (tmp_path / "notes.txt").write_text("ignore me", encoding="utf-8")

    charts = load_charts_from_directory(tmp_path)

    assert len(charts) == 1


def test_load_charts_from_directory_duplicate_keys_raise_value_error(tmp_path):
    _write_chart(tmp_path / "a.json", _valid_payload())
    nested = tmp_path / "nested"
    nested.mkdir()
    _write_chart(nested / "b.json", _valid_payload())

    with pytest.raises(ValueError, match="Duplicate chart key"):
        load_charts_from_directory(tmp_path)


def test_load_charts_from_directory_missing_directory_raises(tmp_path):
    missing = tmp_path / "does_not_exist"

    with pytest.raises(FileNotFoundError):
        load_charts_from_directory(missing)


def test_load_charts_from_directory_file_path_raises_not_a_directory(tmp_path):
    file_path = tmp_path / "chart.json"
    _write_chart(file_path, _valid_payload())

    with pytest.raises(NotADirectoryError):
        load_charts_from_directory(file_path)


def test_get_chart_returns_matching_chart(tmp_path):
    chart_path = tmp_path / "chart.json"
    _write_chart(chart_path, _valid_payload())
    chart = load_chart_from_file(chart_path)
    charts = {chart_key(chart): chart}
    key = ChartKey(
        players=6,
        stack_bucket_bb=100,
        spot_type="RFI",
        hero_position="HJ",
        villain_position="BB",
        open_size_bb=None,
        three_bet_size_bb=None,
        four_bet_size_bb=None,
        squeeze_size_bb=None,
        in_position=None,
        number_of_cold_callers=0,
    )

    result = get_chart(charts, key)

    assert result is chart


def test_get_chart_missing_key_raises_key_error(tmp_path):
    chart_path = tmp_path / "chart.json"
    _write_chart(chart_path, _valid_payload())
    chart = load_chart_from_file(chart_path)
    charts = {chart_key(chart): chart}
    missing_key = ChartKey(
        players=6,
        stack_bucket_bb=100,
        spot_type="RFI",
        hero_position="CO",
        villain_position="BB",
        open_size_bb=None,
        three_bet_size_bb=None,
        four_bet_size_bb=None,
        squeeze_size_bb=None,
        in_position=None,
        number_of_cold_callers=0,
    )

    with pytest.raises(KeyError, match="Chart not found"):
        get_chart(charts, missing_key)
