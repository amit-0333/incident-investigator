import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

COLUMNS = [
    "samples", "error_rate", "own_ms", "latency_ms_change", "error_rate_change",
    "request_rate_change", "cpu_percent_change", "memory_mb_change",
    "log_failed", "log_call_failed", "blamed_by_callers",
]


def zscore(normal: pd.DataFrame, rows: pd.DataFrame) -> np.ndarray:
    """Largest distance from normal, in standard deviations, over all columns."""
    std = normal[COLUMNS].std().clip(lower=0.01)
    return ((rows[COLUMNS] - normal[COLUMNS].mean()) / std).abs().max(axis=1).to_numpy()


def forest(normal: pd.DataFrame, rows: pd.DataFrame) -> np.ndarray:
    """Higher means more unusual."""
    model = IsolationForest(n_estimators=200, random_state=0).fit(normal[COLUMNS])
    return -model.score_samples(rows[COLUMNS])


def scores(method, normal: pd.DataFrame, rows: pd.DataFrame) -> pd.Series:
    """One score per incident and time: the most unusual of the services."""
    parts = []
    for service, group in rows.groupby("service"):
        values = method(normal[normal.service == service], group)
        parts.append(group[["incident", "time"]].assign(score=values))
    return pd.concat(parts).groupby(["incident", "time"]).score.max()