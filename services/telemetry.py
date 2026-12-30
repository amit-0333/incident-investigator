"""Writes logs, spans and metrics as JSON lines, one file per service and type."""

import asyncio
import json
import time
from pathlib import Path

import psutil


class Telemetry:
    def __init__(self, service: str, folder: Path) -> None:
        self.service = service
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        self.process = psutil.Process()
        self.process.cpu_percent()  # first call only sets the starting point
        self.latencies: list[float] = []
        self.errors = 0

    def write(self, kind: str, row: dict) -> None:
        row = {"time": time.time(), "service": self.service, **row}
        with (self.folder / f"{self.service}_{kind}.jsonl").open("a", encoding="utf-8") as file:
            file.write(json.dumps(row) + "\n")

    def request(
        self, trace_id: str, span_id: str, parent_id: str | None, ms: float, ok: bool
    ) -> None:
        self.latencies.append(ms)
        self.errors += not ok
        self.write(
            "spans",
            {
                "trace_id": trace_id,
                "span_id": span_id,
                "parent_id": parent_id,
                "duration_ms": round(ms, 2),
                "ok": ok,
            },
        )

    def flush_metrics(self, seconds: float) -> None:
        count = len(self.latencies)
        self.write(
            "metrics",
            {
                "latency_ms": sum(self.latencies) / count if count else 0.0,
                "error_rate": self.errors / count if count else 0.0,
                "request_rate": count / seconds,
                "cpu_percent": self.process.cpu_percent(),
                "memory_mb": self.process.memory_info().rss / 1024**2,
            },
        )
        self.latencies, self.errors = [], 0

    async def run(self, interval: float) -> None:
        last = time.monotonic()
        while True:
            await asyncio.sleep(interval)
            now = time.monotonic()
            self.flush_metrics(now - last)
            last = now