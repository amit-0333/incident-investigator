# Incident Investigator

Finds **which service is breaking and why** in a small microservice system. Machine learning makes the decision, an LLM agent explains it with evidence, and a human approves the next step.

> All results come from a **simulated system with injected faults**, not from production.

## Workflow

```mermaid
flowchart TD
    subgraph Sim[Simulated system]
        L[Load generator] --> G[gateway] --> O[orders]
        O --> I[inventory]
        O --> P[payments]
    end
    Sim --> T[Logs, metrics and spans]
    T --> F[Features using only past data]
    F --> D{Z-score alarm?}
    D -- No --> N[No fault]
    D -- Yes --> R[LightGBM: which service and what cause]
    R --> E[Numbered evidence for top 3 suspects]
    E --> X[LLM explains the decision]
    X --> V{Cited evidence exists?}
    V -- No, retry once --> X
    V -- Yes --> H[Human approval]
```

If the explanation fails the check twice, it is rejected and the model's decision is still reported.

## Faults

Latency, errors, crash, CPU load, memory leak and bad config, plus incidents with no fault. Random traffic, background errors and harmless deploys add noise.

## Live demo

A service is crashed while the system runs, then detected and diagnosed (4× speed).

![Live demo](docs/images/demo.gif)


## Results

100 incidents: 75 for training and 25 held out, collected in separate runs.

### Held-out incidents (25: 22 faults, 3 without)

| Method | Right service | Right cause | Fully right | Confident but wrong |
|---|---|---|---|---|
| **ML only** | **22/22** | **22/22** | **25/25** | **0/25** |
| Hand-written rules | 21/22 | 20/22 | 23/25 | 2/25 |
| ML + LLM deciding | 12/22 | 8/22 | 11/25 | 14/25 |
| LLM only | 11/22 | 7/22 | 9/25 | 16/25 |

All methods shared one detector, which raised an alarm for all 22 faults and stayed quiet on the 3 others.

### Detection (first 30 incidents, cross-validated)

| Detector | Faults caught | False alarms per hour | Median time to detect |
|---|---|---|---|
| **Z-score rule** | **24/24** | 11.9 | **9.5 s** |
| Isolation Forest | 19/24 | 6.0 | 12.0 s |

Isolation Forest caught none of the 4 memory leaks.

## What I learned

**The LLM made the system worse when it was allowed to decide.** ML plus LLM scored 11/25 against 25/25 for ML alone. A short prompt guide improved the LLM alone only from 6 to 8 of 23 training incidents. I changed the design: **the model decides and the LLM only explains.**

A likely reason, not verified, is that the LLM saw bare numbers without knowing what normal looks like.

## Safety

- Fault switches are never written to telemetry, and a test checks this.
- Ground truth is stored apart from what the agent reads.
- Log text is never sent to the LLM, only computed numbers and counts.
- Cited evidence IDs must exist.
- The agent is read-only; approval is only recorded.

## Limitations

- Only four services and simulated faults, so the task is easier than real life.
- 25 test incidents is a small sample. 25/25 does not mean it is always right.
- Confidence is not calibrated, because cross-validation had no wrong answers to learn from.
- The CI gate uses training incidents. It catches broken models, not slightly worse ones.
- The evidence check confirms that IDs exist, not that the explanation is correct.
- The fault control endpoint has no authentication and is for local simulation only.

## Screenshots

### Agent report
![Agent report](docs/images/agent-report.png)

### API
![API report](docs/images/api-report.png)

### Training run
![MLflow run](docs/images/mlflow-run.png)

*Out-of-fold results on the 75 training incidents (1 = 100%).*

### Bad model blocked
![Gate blocked](docs/images/gate-blocked.png)

## Run it (Windows)

Needs Python 3.13. The services used about 226 MB of RAM at peak.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # add your NVIDIA API key
pytest -q
```

Collect data (about 3.5 hours, safe to stop and resume), then train and evaluate:

```powershell
python -m runner.collect train
python -m runner.collect test
python -m src.features
python -m src.train
python -m src.fit_detector
python -m evals.compare
```

`evals.compare` now uses the explain-only agent, so its "ML + LLM" row matches ML. The table above shows the earlier design.

## Demo

```powershell
python -m src.agent inc_000                    # investigate one incident
uvicorn src.api:app --port 9000                # API at /docs
python -m evals.make_bad
python -m evals.gate models\bad.joblib         # should say BLOCKED
```

## Docs
[Architecture](docs/ARCHITECTURE.md) · [Workflow](docs/WORKFLOW.md) · [File guide](docs/FILES.md) · [Failure analysis](docs/FAILURES.md)

## Stack

Python, FastAPI, DuckDB, scikit-learn, LightGBM, LangGraph, Nemotron (NVIDIA API), MLflow, pytest, ruff, GitHub Actions.