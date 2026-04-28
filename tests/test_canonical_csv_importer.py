import csv
import json

import pytest
from pydantic import ValidationError

from preflop_engine.importers.canonical_csv import (
    chart_filename,
    import_canonical_csv_to_json,
    parse_optional_bool,
    parse_optional_float,
    parse_optional_int,
    read_canonical_csv,
    rows_to_charts,
    write_charts_to_directory,
)


BASE_COLUMNS = [
    "players",
    "stack_bucket_bb",
    "spot_type",
    "hero_position",
    "villain_position",
    "facing_action",
    "open_size_bb",
    "three_bet_size_bb",
    "four_bet_size_bb",
    "squeeze_size_bb",
    "sizing_rule",
    "in_position",
    "number_of_cold_callers",
    "hand",
    "action",
    "frequency",
]


def _base_row(**overrides):
    row = {
        "players": "6",
        "stack_bucket_bb": "100",
        "spot_type": "RFI",
        "hero_position": "BTN",
        "villain_position": "",
        "facing_action": "",
        "open_size_bb": "3.0",
        "three_bet_size_bb": "",
        "four_bet_size_bb": "",
        "squeeze_size_bb": "",
        "sizing_rule": "BTN_RFI_FIXED_3BB",
        "in_position": "",
        "number_of_cold_callers": "0",
        "hand": "A5s",
        "action": "raise_3bb",
        "frequency": "1.0",
    }
    row.update(overrides)
    return row


def _write_csv(path, rows, fieldnames=BASE_COLUMNS):
    with path.open("w", encoding="utf-8", newline="") as file_obj:
        writer = csv.DictWriter(file_obj, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def test_parse_optional_float_handles_empty_and_numeric_values():
    assert parse_optional_float(None) is None
    assert parse_optional_float("") is None
    assert parse_optional_float("3.25") == 3.25

    with pytest.raises(ValueError, match="Invalid float"):
        parse_optional_float("abc")


def test_parse_optional_bool_handles_variants_and_empty_values():
    assert parse_optional_bool(None) is None
    assert parse_optional_bool("") is None
    assert parse_optional_bool("yes") is True
    assert parse_optional_bool("Y") is True
    assert parse_optional_bool("1") is True
    assert parse_optional_bool("false") is False
    assert parse_optional_bool("N") is False
    assert parse_optional_bool("0") is False

    with pytest.raises(ValueError, match="Invalid bool"):
        parse_optional_bool("maybe")


def test_parse_optional_int_handles_empty_and_numeric_values():
    assert parse_optional_int(None) == 0
    assert parse_optional_int("") == 0
    assert parse_optional_int("", default=4) == 4
    assert parse_optional_int("2") == 2

    with pytest.raises(ValueError, match="Invalid int"):
        parse_optional_int("x")


def test_read_canonical_csv_missing_file_raises(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_canonical_csv(tmp_path / "missing.csv")


def test_read_canonical_csv_missing_required_columns_raises(tmp_path):
    csv_path = tmp_path / "missing_required.csv"
    _write_csv(
        csv_path,
        [{"players": "6", "stack_bucket_bb": "100"}],
        fieldnames=["players", "stack_bucket_bb"],
    )

    with pytest.raises(ValueError, match="missing required columns"):
        read_canonical_csv(csv_path)


def test_read_canonical_csv_empty_csv_raises(tmp_path):
    csv_path = tmp_path / "empty.csv"
    _write_csv(csv_path, [])

    with pytest.raises(ValueError, match="no data rows"):
        read_canonical_csv(csv_path)


def test_rows_to_charts_builds_one_valid_rfi_chart_from_multiple_rows():
    rows = [
        _base_row(hand="A5s", action="raise_3bb", frequency="0.9"),
        _base_row(hand="A5s", action="fold", frequency="0.1"),
        _base_row(hand="AA", action="raise_3bb", frequency="1.0"),
    ]

    charts = rows_to_charts(rows)

    assert len(charts) == 1
    chart = charts[0]
    assert chart.players == 6
    assert chart.stack_bucket_bb == 100
    assert chart.actions == ["raise_3bb", "fold"]
    assert chart.strategy["A5s"]["raise_3bb"] == 0.9
    assert chart.strategy["A5s"]["fold"] == 0.1


def test_rows_to_charts_groups_rows_by_stack_bucket():
    rows = [
        _base_row(hand="AA", action="raise_3bb", frequency="1.0", stack_bucket_bb="100"),
        _base_row(hand="AA", action="raise_3bb", frequency="1.0", stack_bucket_bb="150"),
    ]

    charts = rows_to_charts(rows)

    assert len(charts) == 2
    assert sorted(chart.stack_bucket_bb for chart in charts) == [100, 150]


def test_rows_to_charts_missing_required_hand_action_or_frequency_raises():
    with pytest.raises(ValueError, match="hand"):
        rows_to_charts([_base_row(hand="")])

    with pytest.raises(ValueError, match="action"):
        rows_to_charts([_base_row(action="")])

    with pytest.raises(ValueError, match="frequency"):
        rows_to_charts([_base_row(frequency="")])


def test_rows_to_charts_bad_hand_code_raises_validation_error():
    rows = [_base_row(hand="AK", action="raise_3bb", frequency="1.0")]

    with pytest.raises(ValidationError):
        rows_to_charts(rows)


def test_chart_filename_is_deterministic_and_json():
    rows = [
        _base_row(
            spot_type="FACING_RFI",
            hero_position="BB",
            villain_position="BTN",
            hand="AA",
            action="raise_10bb",
            frequency="1.0",
            in_position="false",
        )
    ]
    chart = rows_to_charts(rows)[0]

    name_one = chart_filename(chart)
    name_two = chart_filename(chart)

    assert name_one == name_two
    assert name_one.endswith(".json")


def test_write_charts_to_directory_writes_valid_json(tmp_path):
    rows = [_base_row(hand="AA", action="raise_3bb", frequency="1.0")]
    charts = rows_to_charts(rows)

    paths = write_charts_to_directory(charts, tmp_path)

    assert len(paths) == 1
    payload = json.loads(paths[0].read_text(encoding="utf-8"))
    assert payload["players"] == 6
    assert payload["stack_bucket_bb"] == 100


def test_write_charts_to_directory_rejects_duplicate_filenames(tmp_path):
    rows = [
        _base_row(hand="AA", action="raise_3bb", frequency="1.0"),
        _base_row(hand="KK", action="raise_3bb", frequency="1.0"),
    ]
    chart = rows_to_charts(rows)[0]

    with pytest.raises(ValueError, match="Duplicate chart filename"):
        write_charts_to_directory([chart, chart], tmp_path)


def test_import_canonical_csv_to_json_writes_expected_chart_files(tmp_path):
    csv_path = tmp_path / "input.csv"
    _write_csv(
        csv_path,
        [
            _base_row(hand="AA", action="raise_3bb", frequency="1.0", stack_bucket_bb="100"),
            _base_row(hand="AA", action="raise_3bb", frequency="1.0", stack_bucket_bb="150"),
        ],
    )

    written = import_canonical_csv_to_json(csv_path, tmp_path / "out")

    assert len(written) == 2
    assert all(path.suffix == ".json" for path in written)
