"""Switches that break a service on purpose. They are never written to telemetry."""

import asyncio
import os
import random
import time
from typing import Literal

from pydantic import BaseModel, Field

MAX_LEAK_MB = 200


class Switch(BaseModel):
    kind: Literal["off", "latency", "errors", "crash", "cpu", "memory", "config"] = "off"
    strength: float = Field(default=0.0, ge=0.0, le=1.0)


class Faults:
    def __init__(self, noise: float = 0.0) -> None:
        self.noise = noise
        self.switch = Switch()
        self.leak: list[bytes] = []

    def set(self, switch: Switch) -> None:
        if switch.kind == "crash":
            os._exit(1)  # the runner will restart the service
        self.switch = switch
        if switch.kind == "off":
            self.leak.clear()

    async def apply(self) -> None:
        """Called once for every request."""
        if random.random() < self.noise:
            raise RuntimeError
        kind, strength = self.switch.kind, self.switch.strength
        if kind == "latency":
            await asyncio.sleep(0.5 * strength)  # at most 500 ms
        elif kind == "errors" and random.random() < strength:
            raise RuntimeError
        elif kind == "cpu":
            end = time.perf_counter() + 0.05 * strength  # at most 50 ms busy
            while time.perf_counter() < end:
                pass
        elif kind == "memory" and len(self.leak) < MAX_LEAK_MB:
            self.leak.append(b"x" * int(1024**2 * strength))  # at most 1 MB each

    def port(self, port: int) -> int:
        """A bad config sends some calls to the wrong port."""
        if self.switch.kind == "config" and random.random() < self.switch.strength:
            return port + 1000
        return port