| Phase | Status | Results and decisions |
|---|---|---|
| 0 | Done | Python 3.13.3, Windows; tests and lint pass |
| 1 | Done | 4 services, telemetry, runner; services peak 226 MB |
| 2 | Done | 6 faults; 30 incidents saved; leakage test passes |
| 3 | Done | 30 incidents, 1252 rows, 23 columns; no-future-data test passes |
| 4 | Done | Z-score chosen: 24/24 caught, 11.9 false alarms/h, 9.5 s (Isolation Forest: 19/24, 6.0, 12 s) |
| 5 | Done | 75 train + 25 held out; out-of-fold top-1 62/62, cause 62/62, no-fault 13/13; confidence not calibrated; trained locally |
| 6 | Done | LangGraph agent; ML decides, Nemotron explains; evidence IDs checked |
| 7 | Done | Of 25: ML 25, rules 23, ML+LLM deciding 11, LLM 9. Prompt guide: 6 -> 8 of 23 on training. Changed design: ML decides |
| 8 | Done | API, model version, drift check, CI gate green; bad model blocked locally (0.07). Gate uses training incidents |
| 9 | Done | README, architecture, workflow, file guide, failure analysis, resume points; fresh-copy test skipped, CI used instead |