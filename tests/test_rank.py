import pandas as pd

from src.rank import diagnose, fit


def test_broken_service_is_ranked_first() -> None:
    rows, truth = [], {}
    for i in range(20):
        name = f"inc_{i}"
        truth[name] = {"kind": "latency", "target": "orders", "fault_start": 10, "fault_end": 90}
        for time in range(0, 100, 10):
            for service in ["gateway", "orders"]:
                slow = 200.0 if service == "orders" and time > 10 else 1.0
                rows.append({"incident": name, "service": service, "time": time, "own_ms": slow})
    table = pd.DataFrame(rows)
    result = diagnose(fit(table, truth), table[(table.incident == "inc_0") & (table.time == 50)])
    assert result["ranking"][0] == "orders"
    assert result["cause"] == "latency"