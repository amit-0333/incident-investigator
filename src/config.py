"""Load project settings from configs/settings.toml."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    metric_interval_seconds: int


def load_settings(path: Path = ROOT / "configs" / "settings.toml") -> Settings:
    with path.open("rb") as file:
        raw = tomllib.load(file)
    return Settings(
        data_dir=ROOT / raw["data_dir"],
        metric_interval_seconds=raw["metric_interval_seconds"],
    )
