import pandas as pd
from lightgbm import LGBMClassifier

SETTINGS = {
    "n_estimators": 100,
    "num_leaves": 7,
    "min_child_samples": 10,
    "random_state": 0,
    "verbose": -1,
}


def fit(table: pd.DataFrame, truth: dict) -> dict:
    """Train the service ranker and the cause classifier."""
    features = [c for c in table.columns if c not in ["incident", "service", "time"]]
    kind = table.incident.map(lambda i: truth[i]["kind"])
    target = table.incident.map(lambda i: truth[i]["target"])
    begin = table.incident.map(lambda i: truth[i]["fault_start"])
    end = table.incident.map(lambda i: truth[i]["fault_end"])
    faulty = (kind != "off") & (table.time > begin + 10) & (table.time <= end)
    normal = (kind == "off") | (table.time <= begin)

    ranker = LGBMClassifier(**SETTINGS)
    ranker.fit(table[faulty][features], (table.service == target)[faulty])

    culprits = faulty & (table.service == target)
    # One random service per normal moment teaches the "no fault" answer.
    quiet = table[normal].sample(frac=1, random_state=0).drop_duplicates(["incident", "time"])
    rows = pd.concat([table[culprits], quiet])
    labels = pd.concat([kind[culprits], pd.Series("off", index=quiet.index)])
    cause = LGBMClassifier(**SETTINGS).fit(rows[features], labels)
    return {"features": features, "ranker": ranker, "cause": cause, "calibrator": None}


def diagnose(model: dict, rows: pd.DataFrame, threshold: float = 0.5) -> dict:
    """rows: one row per service, all at the same moment."""
    features = model["features"]
    scores = model["ranker"].predict_proba(rows[features])[:, 1]
    order = scores.argsort()[::-1]
    best = rows.iloc[[order[0]]]
    probabilities = model["cause"].predict_proba(best[features])[0]
    cause = str(model["cause"].classes_[probabilities.argmax()])
    raw = [float(scores[order[0]] / scores.sum()), float(probabilities.max())]

    if model["calibrator"] is None:
        confidence = min(raw)  # not calibrated
    else:
        confidence = float(model["calibrator"].predict_proba([raw])[0, 1])
    answer = "no fault" if cause == "off" else cause
    if confidence < threshold:
        answer = "not sure"
    return {
        "ranking": rows.service.iloc[order].tolist(),
        "cause": cause,
        "answer": answer,
        "confidence": confidence,
        "raw": raw,
    }