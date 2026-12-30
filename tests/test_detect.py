import pandas as pd

from src.detect import COLUMNS, forest, zscore


def test_unusual_row_scores_higher() -> None:
    normal = pd.DataFrame([{name: i % 3 for name in COLUMNS} for i in range(60)])
    rows = pd.DataFrame([{name: 1 for name in COLUMNS}, {name: 100 for name in COLUMNS}])
    for method in [zscore, forest]:
        usual, unusual = method(normal, rows)
        assert unusual > usual