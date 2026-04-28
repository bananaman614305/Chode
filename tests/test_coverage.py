import json

from preflop_engine.chart_loader import ChartKey
from preflop_engine.coverage import (
    coverage_report,
    expected_rfi_chart_keys,
    format_coverage_report,
    validate_chart_coverage,
    validate_chart_directory_coverage,
)


def _key(players: int = 6, stack_bucket_bb: int = 100, hero_position: str = "BTN") -> ChartKey:
    open_size = 3.0 if hero_position in {"BTN", "SB", "SB_BTN"} else 2.5
    return ChartKey(
        players=players,
        stack_bucket_bb=stack_bucket_bb,
        spot_type="RFI",
        hero_position=hero_position,
        villain_position=None,
        open_size_bb=open_size,
        three_bet_size_bb=None,
        four_bet_size_bb=None,
        squeeze_size_bb=None,
        in_position=None,
        number_of_cold_callers=0,
    )


def test_expected_rfi_chart_keys_returns_210_keys():
    keys = expected_rfi_chart_keys()
    assert len(keys) == 210


def test_expected_rfi_chart_keys_includes_6max_btn_100bb_3bb_open():
    keys = expected_rfi_chart_keys()
    assert _key(players=6, stack_bucket_bb=100, hero_position="BTN") in keys


def test_expected_rfi_chart_keys_includes_6max_co_100bb_2_5bb_open():
    keys = expected_rfi_chart_keys()
    assert _key(players=6, stack_bucket_bb=100, hero_position="CO") in keys


def test_coverage_report_complete_when_actual_equals_expected():
    expected = {_key(hero_position="BTN"), _key(hero_position="CO")}

    report = coverage_report(expected_keys=expected, actual_keys=set(expected))

    assert report.expected_count == 2
    assert report.actual_count == 2
    assert report.missing_keys == []
    assert report.extra_keys == []
    assert report.is_complete


def test_coverage_report_reports_missing_keys():
    expected = {_key(hero_position="BTN"), _key(hero_position="CO")}
    actual = {_key(hero_position="BTN")}

    report = coverage_report(expected_keys=expected, actual_keys=actual)

    assert len(report.missing_keys) == 1
    assert _key(hero_position="CO") in report.missing_keys
    assert not report.is_complete


def test_coverage_report_reports_extra_keys():
    expected = {_key(hero_position="BTN")}
    actual = {_key(hero_position="BTN"), _key(hero_position="CO")}

    report = coverage_report(expected_keys=expected, actual_keys=actual)

    assert len(report.extra_keys) == 1
    assert _key(hero_position="CO") in report.extra_keys


def test_validate_chart_coverage_uses_chart_dictionary_keys():
    expected = {_key(hero_position="BTN"), _key(hero_position="CO")}
    charts = {
        _key(hero_position="BTN"): {"dummy": True},
    }

    report = validate_chart_coverage(charts=charts, expected_keys=expected)

    assert report.actual_count == 1
    assert report.expected_count == 2
    assert report.missing_keys == [_key(hero_position="CO")]


def test_format_coverage_report_includes_counts():
    report = coverage_report(
        expected_keys={_key(hero_position="BTN"), _key(hero_position="CO")},
        actual_keys={_key(hero_position="BTN")},
    )

    rendered = format_coverage_report(report)

    assert "expected_count: 2" in rendered
    assert "actual_count: 1" in rendered
    assert "missing_count: 1" in rendered
    assert "extra_count: 0" in rendered


def test_format_coverage_report_limits_displayed_items_to_max_items():
    expected = {
        _key(players=6, stack_bucket_bb=100, hero_position="LJ"),
        _key(players=6, stack_bucket_bb=100, hero_position="HJ"),
        _key(players=6, stack_bucket_bb=100, hero_position="CO"),
    }

    report = coverage_report(expected_keys=expected, actual_keys=set())

    rendered = format_coverage_report(report, max_items=2)

    assert "missing_keys_shown: 2" in rendered
    assert rendered.count("ChartKey(") == 2


def test_validate_chart_directory_coverage_with_minimal_valid_rfi_json(tmp_path):
    payload = {
        "players": 6,
        "stack_bucket_bb": 100,
        "spot_type": "RFI",
        "hero_position": "BTN",
        "actions": ["FOLD", "RAISE_3.0"],
        "strategy": {
            "AA": {"FOLD": 0.0, "RAISE_3.0": 1.0},
            "AKs": {"FOLD": 0.1, "RAISE_3.0": 0.9},
        },
        "open_size_bb": 3.0,
        "number_of_cold_callers": 0,
    }
    chart_path = tmp_path / "btn_100bb_rfi.json"
    chart_path.write_text(json.dumps(payload), encoding="utf-8")

    expected = {_key(players=6, stack_bucket_bb=100, hero_position="BTN")}

    report = validate_chart_directory_coverage(tmp_path, expected_keys=expected)

    assert report.is_complete
    assert report.missing_keys == []
    assert report.extra_keys == []
