import pandas as pd

from src.detect import COLUMNS
from src.drift import drifted


def test_shifted_column_is_reported() -> None:
    reference = pd.DataFrame([{name: i % 3 for name in COLUMNS} for i in range(30)])
    assert drifted(reference, reference) == {}
    assert list(drifted(reference, reference.assign(own_ms=50))) == ["own_ms"]