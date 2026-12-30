import json

import pytest

from src.report import check_answer


def test_made_up_evidence_is_rejected() -> None:
    answer = {
        "service": "orders",
        "cause": "latency",
        "evidence": ["E1"],
        "explanation": "slow",
        "alternatives": [],
        "next_step": "check orders",
    }
    assert check_answer(json.dumps(answer), {"E1": "orders is slow"}).service == "orders"
    with pytest.raises(ValueError):
        check_answer(json.dumps({**answer, "evidence": ["E9"]}), {"E1": "orders is slow"})