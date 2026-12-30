import pandas as pd

from services.app import CALLS


def rules(rows: pd.DataFrame) -> tuple[str, str]:
    """Hand-written baseline. Returns (service, cause). Never tuned on test data."""
    data = rows.set_index("service")
    if data.samples.min() < 8:  # gap in metrics
        return data.samples.idxmin(), "crash"
    if data.memory_mb_change.max() > 20:
        return data.memory_mb_change.idxmax(), "memory"
    if data.cpu_percent_change.max() > 10:
        return data.cpu_percent_change.idxmax(), "cpu"
    for caller, targets in CALLS.items():  # calls fail, but the target saw no failure
        for target in targets:
            refused = data.blamed_by_callers[target] > 2 and data.log_failed[target] == 0
            if refused and data.error_rate[target] == 0:
                return caller, "config"
    if data.log_failed.max() > 2:
        return data.log_failed.idxmax(), "errors"
    if data.own_ms.max() > 50:
        return data.own_ms.idxmax(), "latency"
    return "none", "no fault"