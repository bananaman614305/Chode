"""Preflop decision logging utilities.

This module logs preflop decision outputs for later review.
It does not make decisions.
It does not choose random actions.
It does not perform analytics.
It does not handle postflop.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from preflop_engine.decision_engine import PreflopDecisionResult


@dataclass(frozen=True)
class PreflopDecisionLogRecord:
    timestamp_utc: str
    players: int
    hero_position: str
    hero_hand: str
    spot_type: str
    actual_stack_bb: float
    bucket_weights: dict[int, float]
    action_frequencies: dict[str, float]
    chart_keys_used: list[dict]
    selected_action: str | None = None
    hand_id: str | None = None
    table_id: str | None = None
    notes: str | None = None


def decision_result_to_log_record(
    result: PreflopDecisionResult,
    selected_action: str | None = None,
    hand_id: str | None = None,
    table_id: str | None = None,
    notes: str | None = None,
) -> PreflopDecisionLogRecord:
    """Convert one ``PreflopDecisionResult`` into a serializable log record."""
    return PreflopDecisionLogRecord(
        timestamp_utc=datetime.now(timezone.utc).isoformat(),
        players=result.request.players,
        hero_position=result.request.hero_position,
        hero_hand=result.request.hero_hand,
        spot_type=result.request.spot_type,
        actual_stack_bb=result.request.actual_stack_bb,
        bucket_weights=dict(result.bucket_weights),
        action_frequencies=dict(result.action_frequencies),
        chart_keys_used=[asdict(key) for key in result.chart_keys_used],
        selected_action=selected_action,
        hand_id=hand_id,
        table_id=table_id,
        notes=notes,
    )


def append_log_record(record: PreflopDecisionLogRecord, path: str | Path) -> None:
    """Append one JSON object line to a UTF-8 JSONL file."""
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    payload = json.dumps(asdict(record), ensure_ascii=False)
    with output_path.open("a", encoding="utf-8") as handle:
        handle.write(payload)
        handle.write("\n")


def read_log_records(path: str | Path) -> list[dict]:
    """Read all valid JSON objects from a JSONL file."""
    input_path = Path(path)
    if not input_path.exists():
        return []

    records: list[dict] = []
    with input_path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            stripped = line.strip()
            if not stripped:
                continue
            try:
                parsed = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Invalid JSON on line {line_number} of {input_path}: {exc.msg}"
                ) from exc
            records.append(parsed)

    return records


def log_decision_result(
    result: PreflopDecisionResult,
    path: str | Path,
    selected_action: str | None = None,
    hand_id: str | None = None,
    table_id: str | None = None,
    notes: str | None = None,
) -> PreflopDecisionLogRecord:
    """Convert, append, and return one preflop decision log record."""
    record = decision_result_to_log_record(
        result=result,
        selected_action=selected_action,
        hand_id=hand_id,
        table_id=table_id,
        notes=notes,
    )
    append_log_record(record, path)
    return record
