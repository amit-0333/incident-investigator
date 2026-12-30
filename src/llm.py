import hashlib
import json
import os
import sys
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

from src.config import ROOT

URL = "https://integrate.api.nvidia.com/v1/chat/completions"
MODEL = "nvidia/nemotron-3.5-super-vl-120b-a12b"


class LLM:
    def __init__(self, cache: Path = ROOT / "data" / "llm_cache", max_calls: int = 20) -> None:
        load_dotenv(ROOT / ".env")
        self.key = os.getenv("LLM_API_KEY", "")
        self.cache = cache
        self.calls_left = max_calls
        self.tokens = 0
        self.client = httpx.Client(timeout=90.0)

    def ask(self, prompt: str) -> str:
        name = hashlib.sha256(f"{MODEL}\n{prompt}".encode()).hexdigest()
        saved = self.cache / f"{name}.json"
        if saved.exists():  # same question again: no API call
            return json.loads(saved.read_text(encoding="utf-8"))["answer"]
        if not self.key:
            raise RuntimeError("LLM_API_KEY is missing in .env")

        body = {
            "model": MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0,
            "max_tokens": 2000,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        data = self._send(body)
        answer = data["choices"][0]["message"]["content"]
        if not answer:
            raise RuntimeError("the LLM returned an empty answer")
        self.tokens += data.get("usage", {}).get("total_tokens", 0)
        self.cache.mkdir(parents=True, exist_ok=True)
        saved.write_text(json.dumps({"answer": answer}), encoding="utf-8")
        return answer

    def _send(self, body: dict) -> dict:
        headers = {"Authorization": f"Bearer {self.key}"}
        for attempt in range(3):
            if self.calls_left <= 0:
                raise RuntimeError("LLM call limit reached")
            self.calls_left -= 1
            try:
                response = self.client.post(URL, json=body, headers=headers)
                if response.status_code != 429 and response.status_code < 500:
                    response.raise_for_status()  # a wrong key or model fails at once
                    return response.json()
            except httpx.TransportError:
                pass  # network problem: try again
            if attempt < 2:
                time.sleep(5 * (attempt + 1))
        raise RuntimeError("LLM not available after 3 tries")


if __name__ == "__main__":
    print(LLM().ask(" ".join(sys.argv[1:]) or "Reply with the single word: ready"))