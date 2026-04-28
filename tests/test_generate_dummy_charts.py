import json

from preflop_engine.chart_schema import STACK_BUCKETS_BB, VALID_POSITIONS_BY_PLAYERS, PreflopChart
from preflop_engine.sizing import rfi_open_size_bb as canonical_rfi_open_size_bb
from preflop_engine.sizing import squeeze_size_bb as canonical_squeeze_size_bb
from scripts.generate_dummy_charts import (
    build_dummy_chart,
    chart_filename,
    generate_rfi_charts,
    main,
    write_dummy_chart,
)


def test_build_dummy_chart_rfi_btn_sb_sb_btn_use_3bb_open_size():
    for players, position in ((6, "BTN"), (6, "SB"), (2, "SB_BTN")):
        chart = build_dummy_chart(
            players=players,
            stack_bucket_bb=100,
            spot_type="RFI",
            hero_position=position,
        )
        assert chart["open_size_bb"] == canonical_rfi_open_size_bb(position) == 3.0


def test_build_dummy_chart_rfi_co_utg_use_2_5bb_open_size():
    for players, position in ((6, "CO"), (8, "UTG")):
        chart = build_dummy_chart(
            players=players,
            stack_bucket_bb=100,
            spot_type="RFI",
            hero_position=position,
        )
        assert chart["open_size_bb"] == canonical_rfi_open_size_bb(position) == 2.5


def test_build_dummy_chart_valid_rfi_btn_6max_100bb():
    chart = build_dummy_chart(
        players=6,
        stack_bucket_bb=100,
        spot_type="RFI",
        hero_position="BTN",
    )
    parsed = PreflopChart(**chart)
    assert parsed.spot_type == "RFI"


def test_build_dummy_chart_valid_facing_rfi_with_villain_position():
    chart = build_dummy_chart(
        players=6,
        stack_bucket_bb=100,
        spot_type="FACING_RFI",
        hero_position="BB",
        villain_position="BTN",
        in_position=False,
    )
    parsed = PreflopChart(**chart)
    assert parsed.villain_position == "BTN"


def test_build_dummy_chart_valid_squeeze_with_one_cold_caller():
    chart = build_dummy_chart(
        players=6,
        stack_bucket_bb=100,
        spot_type="SQUEEZE",
        hero_position="SB",
        villain_position="CO",
        in_position=False,
        number_of_cold_callers=1,
    )
    parsed = PreflopChart(**chart)
    assert parsed.squeeze_size_bb == canonical_squeeze_size_bb(2.5, 1, False) == 12.5


def test_chart_filename_is_deterministic_and_json_suffix():
    chart = build_dummy_chart(
        players=6,
        stack_bucket_bb=100,
        spot_type="FACING_RFI",
        hero_position="BB",
        villain_position="BTN",
        in_position=False,
    )
    first = chart_filename(chart)
    second = chart_filename(chart)
    assert first == second
    assert first.endswith(".json")


def test_write_dummy_chart_writes_valid_json(tmp_path):
    chart = build_dummy_chart(
        players=6,
        stack_bucket_bb=100,
        spot_type="RFI",
        hero_position="BTN",
    )
    path = write_dummy_chart(chart, tmp_path)
    data = json.loads(path.read_text(encoding="utf-8"))
    parsed = PreflopChart(**data)
    assert parsed.hero_position == "BTN"


def test_generate_rfi_charts_expected_count(tmp_path):
    paths = generate_rfi_charts(tmp_path)
    expected = sum(len(VALID_POSITIONS_BY_PLAYERS[p]) for p in range(2, 9)) * len(STACK_BUCKETS_BB)
    assert len(paths) == expected == 210


def test_generate_rfi_charts_all_parse_with_preflop_chart(tmp_path):
    paths = generate_rfi_charts(tmp_path)
    for path in paths:
        payload = json.loads(path.read_text(encoding="utf-8"))
        PreflopChart(**payload)


def test_cli_main_generates_rfi_charts(tmp_path, capsys):
    code = main(["--output-dir", str(tmp_path)])
    assert code == 0
    out = capsys.readouterr().out
    assert "Wrote 210 dummy charts" in out
