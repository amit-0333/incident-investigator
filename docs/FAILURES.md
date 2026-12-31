# Failure analysis

Based on the 25 held-out incidents, using the first design, where the LLM could override the model.

| Method | Wrong answers |
|---|---|
| ML only | 0 |
| Rules | 2 |
| ML + LLM | 14 |
| LLM only | 16 |

## ML + LLM
ML alone was right in all 14 cases that the LLM changed to a wrong answer.

| True cause | Wrong | Answered as latency | Answered as errors |
|---|---|---|---|
| Crash | 4 | 3 | 1 |
| Memory | 4 | 3 | 1 |
| CPU | 3 | 2 | 1 |
| Config | 3 | 0 | 3 |

## LLM only
All 16 wrong answers were also "errors" (10) or "latency" (6). Crash was called "errors" 4 times.

## Likely reason (not verified)
The LLM seems to name the most visible symptom instead of the cause. A crash or bad config produces failed calls, and memory or CPU faults can raise latency. The prompt did not say what normal values are.

## Rules
The two mistakes: a config fault read as latency, and a crash read as no fault.

## What changed
The model now decides and the LLM only explains.