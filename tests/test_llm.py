from pathlib import Path

import httpx

from src.llm import LLM


def test_answer_is_cached(tmp_path: Path) -> None:
    calls = []

    def reply(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        return httpx.Response(200, json={"choices": [{"message": {"content": "hi"}}]})

    llm = LLM(cache=tmp_path)
    llm.key = "test"
    llm.client = httpx.Client(transport=httpx.MockTransport(reply))
    assert llm.ask("hello") == "hi"
    assert llm.ask("hello") == "hi"
    assert len(calls) == 1