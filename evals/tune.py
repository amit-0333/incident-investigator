import json

import joblib

from services.app import PORTS
from src.agent import PROMPT, build_graph, describe
from src.config import ROOT, load_settings
from src.guide import GUIDE
from src.llm import LLM
from src.report import check_answer


class NoLLM:  # lets us replay detection without paying for an agent answer
    def ask(self, prompt: str) -> str:
        return "{}"


def main() -> None:
    data_dir = load_settings().data_dir  # training incidents only, never holdout
    model = joblib.load(ROOT / "models" / "model.joblib")
    detector = joblib.load(ROOT / "models" / "detector.joblib")
    detect = build_graph(NoLLM(), model, detector)
    llm = LLM(max_calls=100)
    prompts = {"old": PROMPT, "new": GUIDE + "\n\n" + PROMPT}
    right = {name: 0 for name in prompts}
    total = 0

    for truth_file in sorted((data_dir / "truth").glob("inc_*.json"))[::3]:
        state = detect.invoke({"folder": data_dir / "incidents" / truth_file.stem})
        if "rows" not in state:
            continue  # no alarm, so the LLM would not be called
        fault = json.loads(truth_file.read_text())
        quiet = fault["kind"] == "off"
        truth = ("none", "no fault") if quiet else (fault["target"], fault["kind"])
        evidence = describe(state["rows"], list(PORTS))
        facts = "\n".join(f"{key}: {text}" for key, text in evidence.items())
        total += 1
        line = f"{truth_file.stem} truth={truth}"
        for name, prompt in prompts.items():
            try:
                text = llm.ask(prompt.format(guess="not available", evidence=facts))
                report = check_answer(text, evidence)
                answer = (report.service, report.cause)
            except ValueError:
                answer = ("none", "not sure")
            right[name] += answer[1] == truth[1] and (quiet or answer[0] == truth[0])
            line += f" {name}={answer}"
        print(line, flush=True)
    print({name: f"{count} of {total}" for name, count in right.items()})


if __name__ == "__main__":
    main()