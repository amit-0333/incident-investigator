# File guide

## src (core logic)
| File | Description |
|---|---|
| `config.py` | Loads project settings |
| `store.py` | Converts JSON lines to Parquet, reports memory |
| `features.py` | Builds the feature table from past data only |
| `detect.py` | Z-score and Isolation Forest scoring |
| `fit_detector.py` | Saves normal values and the alarm threshold |
| `rank.py` | Trains and runs the service and cause models |
| `train.py` | Cross-validates, saves the model, logs to MLflow |
| `predict.py` | Quick prediction for one incident |
| `llm.py` | LLM calls with retry, cache and call limit |
| `report.py` | Report format and evidence check |
| `sources.py` | Says which file and time window each evidence item came from |
| `agent.py` | LangGraph investigation flow |
| `guide.py` | Prompt guide used in the tuning experiment |
| `api.py` | Investigate and approve endpoints |
| `drift.py` | Checks whether data has shifted since training |
| `__init__.py` | Marks the folder as a Python package |

## services (simulated system)
| File | Description |
|---|---|
| `app.py` | One app that runs as any of the four services |
| `faults.py` | Switches that break a service on purpose |
| `load.py` | Sends fake traffic |
| `telemetry.py` | Writes logs, spans and metrics |

## runner (process control)
| File | Description |
|---|---|
| `run.py` | Starts, health-checks and restarts services |
| `collect.py` | Runs incidents and saves data and answers |

## evals (measurement)
| File | Description |
|---|---|
| `detect.py` | Compares the two detectors |
| `rules.py` | Hand-written baseline |
| `compare.py` | Compares rules, LLM, ML and ML plus LLM |
| `failures.py` | Summarises each method's wrong answers |
| `tune.py` | Compares old and new prompts on training data |
| `export_gate.py` | Creates the data for the CI gate |
| `gate.py` | Passes or blocks a model |
| `make_bad.py` | Builds a broken model to test the gate |
| `gate.csv` | Data used by the gate |
| `results.json` | Held-out results from the first design |

## tests
Each `test_*.py` checks one area: config, services, store, faults, leakage, features, detection, ranking, LLM cache, report, prompt injection, API and drift.

## Other
| Path | Description |
|---|---|
| `configs/settings.toml` | Data folder and metric interval |
| `models/` | Saved model and detector |
| `data/` | Collected data, not on GitHub |
| `docs/` | Documentation and images |
| `.github/workflows/ci.yml` | Lint, tests and model gate |
| `pyproject.toml` | pytest and ruff settings |
| `requirements.txt` | Python libraries |
| `.env.example` | Template for the API key |