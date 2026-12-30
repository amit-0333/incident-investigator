"""One app shared by all four services. The name decides what it calls."""

import asyncio
import sys
import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
import uvicorn
from fastapi import FastAPI, Header, HTTPException

from services.faults import Faults, Switch
from services.telemetry import Telemetry
from src.config import load_settings

PORTS = {"gateway": 8000, "orders": 8001, "inventory": 8002, "payments": 8003}
CALLS = {"gateway": ["orders"], "orders": ["inventory", "payments"]}


def create_app(name: str, data_dir: Path | None = None, noise: float = 0.0) -> FastAPI:
    settings = load_settings()
    telemetry = Telemetry(name, (data_dir or settings.data_dir) / "telemetry")
    client = httpx.AsyncClient(timeout=2.0, trust_env=False)
    faults = Faults(noise)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        task = asyncio.create_task(telemetry.run(settings.metric_interval_seconds))
        yield
        task.cancel()
        await client.aclose()

    app = FastAPI(title=name, lifespan=lifespan)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.post("/_control")
    def control(switch: Switch) -> dict[str, bool]:
        faults.set(switch)
        return {"ok": True}

    @app.get("/work")
    async def work(
        x_trace_id: str | None = Header(default=None),
        x_span_id: str | None = Header(default=None),
    ) -> dict:
        trace_id = x_trace_id or uuid.uuid4().hex
        span_id = uuid.uuid4().hex[:16]
        start = time.perf_counter()
        ok = False
        downstream = []
        try:
            try:
                await faults.apply()
            except RuntimeError as error:
                telemetry.write(
                    "logs",
                    {"level": "ERROR", "trace_id": trace_id, "message": "request failed"},
                )
                raise HTTPException(500, "internal error") from error
            for target in CALLS.get(name, []):
                try:
                    response = await client.get(
                        f"http://127.0.0.1:{faults.port(PORTS[target])}/work",
                        headers={"x-trace-id": trace_id, "x-span-id": span_id},
                    )
                    response.raise_for_status()
                except httpx.HTTPError as error:
                    message = f"call to {target} failed: {type(error).__name__}"
                    telemetry.write(
                        "logs", {"level": "ERROR", "trace_id": trace_id, "message": message}
                    )
                    raise HTTPException(502, f"{target} failed") from error
                downstream.append(response.json())
            ok = True
            telemetry.write(
                "logs", {"level": "INFO", "trace_id": trace_id, "message": "request completed"}
            )
        finally:
            ms = (time.perf_counter() - start) * 1000
            telemetry.request(trace_id, span_id, x_span_id, ms, ok)
        return {"service": name, "trace_id": trace_id, "downstream": downstream}

    return app


if __name__ == "__main__":
    service = sys.argv[1]
    folder = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    app = create_app(service, folder, noise=0.005)  # 0.5% random background errors
    uvicorn.run(app, host="127.0.0.1", port=PORTS[service], log_level="warning")