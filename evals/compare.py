import json
import time

import joblib

from evals.rules import rules
from services.app import PORTS
from src.agent import PROMPT, build_graph, describe
from src.config import ROOT, load_settings
from src.llm import LLM
from src.report import check_answer

METHODS = ["rules", "llm only", "ml only", "ml + llm"]


def llm_only(llm: LLM, rows) -> tuple[str, str]:
    evidence = describe(rows, list(PORTS))
    facts = "\n".join(f"{key}: {text}" for key, text in evidence.items())
    prompt = PROMPT.format(guess="not available", evidence=facts)
    for _ in range(2):  # same single retry as the agent
        try:
            report = check_answer(llm.ask(prompt), evidence)
            return report.service, report.cause
        except ValueError as error:
            prompt += f"\nYour last answer was rejected: {str(error)[:300]}"
    return "none", "not sure"


def score(results: list[dict], method: str) -> dict:
    faults = [r for r in results if r["truth"][1] != "no fault"]
    quiet = [r for r in results if r["truth"][1] == "no fault"]
    right = {
        r["incident"]: r[method][1] == r["truth"][1]
        and (r["truth"][1] == "no fault" or r[method][0] == r["truth"][0])
        for r in results
    }
    answered = [r for r in results if r[method][1] != "not sure"]
    return {
        "right service": f"{sum(r[method][0] == r['truth'][0] for r in faults)} of {len(faults)}",
        "right cause": f"{sum(r[method][1] == r['truth'][1] for r in faults)} of {len(faults)}",
        "no fault right": f"{sum(right[r['incident']] for r in quiet)} of {len(quiet)}",
        "fully right": f"{sum(right.values())} of {len(results)}",
        "confident but wrong": f"{sum(not right[r['incident']] for r in answered)} "
        f"of {len(answered)}",
    }


def main() -> None:
    holdout = load_settings().data_dir / "holdout"
    model = joblib.load(ROOT / "models" / "model.joblib")
    detector = joblib.load(ROOT / "models" / "detector.joblib")
    full, alone = LLM(max_calls=100), LLM(max_calls=100)
    agent = build_graph(full, model, detector)

    results, seconds, alarms = [], 0.0, 0
    for truth_file in sorted((holdout / "truth").glob("inc_*.json")):
        incident = truth_file.stem
        print(f"{incident} ...", flush=True)
        start = time.perf_counter()
        state = agent.invoke({"folder": holdout / "incidents" / incident})
        fault = json.loads(truth_file.read_text())
        quiet = fault["kind"] == "off"
        row = {
            "incident": incident,
            "truth": ("none", "no fault") if quiet else (fault["target"], fault["kind"]),
        }
        if "rows" not in state:  # no alarm: every method shares the same detector
            row.update({method: ("none", "no fault") for method in METHODS})
        else:
            seconds += time.perf_counter() - start
            alarms += 1
            ml, report = state["ml"], state["report"]
            answer = ml["answer"]
            service = "none" if answer == "no fault" else ml["ranking"][0]
            row["rules"] = rules(state["rows"])
            row["llm only"] = llm_only(alone, state["rows"])
            row["ml only"] = (service, answer)
            row["ml + llm"] = (report["service"], report["cause"])
        results.append(row)

    summary = {method: score(results, method) for method in METHODS}
    print(json.dumps(summary, indent=2))
    print(f"alarms: {alarms} of {len(results)}")
    if alarms:
        print(f"ml + llm per investigation: {seconds / alarms:.1f} s")
        print(f"new tokens: llm only {alone.tokens}, ml + llm {full.tokens}")
    (ROOT / "evals" / "results.json").write_text(json.dumps(summary, indent=2))
    (holdout / "answers.json").write_text(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()