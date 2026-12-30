from src.config import load_settings


def test_settings_load() -> None:
    settings = load_settings()
    assert settings.metric_interval_seconds == 2
    assert settings.data_dir.name == "data"
