import json
from typing import Literal

from pydantic import BaseModel, Field

Service = Literal["gateway", "orders", "inventory", "payments", "none"]
Cause = Literal[
    "latency", "errors", "crash", "cpu", "memory", "config", "no fault", "not sure"
]


class Report(BaseModel):
    service: Service
    cause: Cause
    evidence: list[str] = Field(min_length=1)
    explanation: str
    alternatives: list[str]
    next_step: str


def check_answer(text: str, evidence: dict[str, str]) -> Report:
    """Raise ValueError unless the answer is valid and cites only real evidence."""
    start, end = text.find("{"), text.rfind("}")
    report = Report.model_validate(json.loads(text[start : end + 1]))
    unknown = [key for key in report.evidence if key not in evidence]
    if unknown:
        raise ValueError(f"evidence does not exist: {unknown}")
    return report