"""Collected data may contain only known fields and known log messages."""

import json
import re

import pytest

from src.config import load_settings

FIELDS = {
    "time", "service", "level", "trace_id", "message",
    "span_id", "parent_id", "duration_ms", "ok",
    "latency_ms", "error_rate", "request_rate", "cpu_percent", "memory_mb",
}
MESSAGE = re.compile(
    r"request completed|request failed|new version deployed|call to \w+ failed: \w+(Error|Timeout)"
)


def test_no_fault_information_in_telemetry() -> None:
    files = list(load_settings().data_dir.glob("**/incidents/*/telemetry/*.jsonl"))
    if not files:
        pytest.skip("no incidents collected yet")
    for file in files:
        for line in file.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            assert set(row) <= FIELDS, f"unknown field in {file}"
            if "message" in row:
                assert MESSAGE.fullmatch(row["message"]), row["message"]