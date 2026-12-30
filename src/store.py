"""Turn the JSON lines into Parquet files and report memory use."""

from pathlib import Path

import duckdb

from src.config import load_settings


def to_parquet(data_dir: Path) -> dict[str, int]:
    out = data_dir / "parquet"
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for kind in ["logs", "spans", "metrics"]:
        source = (data_dir / "telemetry" / f"*_{kind}.jsonl").as_posix()
        target = (out / f"{kind}.parquet").as_posix()
        duckdb.sql(f"SELECT * FROM read_json_auto('{source}')").write_parquet(target)
        counts[kind] = duckdb.sql(f"SELECT count(*) FROM '{target}'").fetchall()[0][0]
    return counts


def peak_memory_mb(data_dir: Path) -> list[tuple[str, float]]:
    metrics = (data_dir / "parquet" / "metrics.parquet").as_posix()
    query = f"SELECT service, max(memory_mb) FROM '{metrics}' GROUP BY service ORDER BY service"
    return duckdb.sql(query).fetchall()


def main() -> None:
    data_dir = load_settings().data_dir
    print("rows:", to_parquet(data_dir))
    memory = peak_memory_mb(data_dir)
    for service, mb in memory:
        print(f"{service}: {mb:.0f} MB")
    print(f"total: {sum(mb for _, mb in memory):.0f} MB")


if __name__ == "__main__":
    main()