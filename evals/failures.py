import json
from collections import Counter

from src.config import load_settings


def main() -> None:
    path = load_settings().data_dir / "holdout" / "answers.json"
    results = json.loads(path.read_text())
    for method in ["rules", "llm only", "ml only", "ml + llm"]:
        wrong = Counter()
        for row in results:
            truth, answer = row["truth"], row[method]
            if answer != truth:
                service = "right service" if answer[0] == truth[0] else "wrong service"
                wrong[f"{truth[1]} answered as {answer[1]} ({service})"] += 1
        print(f"\n{method}: {sum(wrong.values())} wrong")
        for text, count in wrong.most_common():
            print(f"  {count} x {text}")
    spoiled = sum(r["ml only"] == r["truth"] and r["ml + llm"] != r["truth"] for r in results)
    print(f"\nML was right but the LLM changed it to a wrong answer: {spoiled}")


if __name__ == "__main__":
    main()