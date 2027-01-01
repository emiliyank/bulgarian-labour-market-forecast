"""Tests for the typed configuration loader."""

from pathlib import Path

import pytest

from lmf.config import ConfigError, load_config

VALID_CONFIG = """
seed: 42

data:
  raw: data/raw
  reference: data/reference
  processed: data/processed
  output: data/output

models: null
forecast_scenarios: null
shortage_index: null
"""


def _write_config(directory: Path, content: str) -> Path:
    path = directory / "config.yaml"
    path.write_text(content, encoding="utf-8")
    return path


def test_valid_config_loads_required_fields(tmp_path: Path) -> None:
    path = _write_config(tmp_path, VALID_CONFIG)
    config = load_config(path)

    assert config.seed == 42
    assert config.data.raw == (tmp_path / "data/raw").resolve()
    assert config.data.reference == (tmp_path / "data/reference").resolve()
    assert config.data.processed == (tmp_path / "data/processed").resolve()
    assert config.data.output == (tmp_path / "data/output").resolve()
    assert config.models is None
    assert config.forecast_scenarios is None
    assert config.shortage_index is None


def test_repeated_loads_return_identical_settings(tmp_path: Path) -> None:
    path = _write_config(tmp_path, VALID_CONFIG)
    first = load_config(path)
    second = load_config(path)
    assert first == second
    assert first.seed == second.seed
    assert first.data == second.data
    assert first.models == second.models
    assert first.forecast_scenarios == second.forecast_scenarios
    assert first.shortage_index == second.shortage_index


def test_missing_file_stops(tmp_path: Path) -> None:
    missing = tmp_path / "config.yaml"
    with pytest.raises(ConfigError, match="Configuration file not found: config.yaml"):
        load_config(missing)


def test_invalid_yaml_stops(tmp_path: Path) -> None:
    path = _write_config(tmp_path, "seed: [\n")
    with pytest.raises(ConfigError, match="Invalid YAML in config.yaml"):
        load_config(path)


def test_empty_file_stops(tmp_path: Path) -> None:
    path = _write_config(tmp_path, "")
    with pytest.raises(
        ConfigError, match="Invalid configuration in config.yaml: expected a mapping"
    ):
        load_config(path)


def test_missing_seed_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace("seed: 42\n", "")
    path = _write_config(tmp_path, content)
    with pytest.raises(ConfigError, match="Missing required configuration key: seed"):
        load_config(path)


def test_boolean_seed_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace("seed: 42", "seed: true")
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError,
        match="Invalid type for configuration key seed: expected int, got bool",
    ):
        load_config(path)


def test_non_integer_seed_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace("seed: 42", "seed: abc")
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError,
        match="Invalid type for configuration key seed: expected int, got str",
    ):
        load_config(path)


def test_missing_data_path_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace("  raw: data/raw\n", "")
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError, match="Missing required configuration key: data.raw"
    ):
        load_config(path)


def test_missing_placeholder_key_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace("models: null\n", "")
    path = _write_config(tmp_path, content)
    with pytest.raises(ConfigError, match="Missing required configuration key: models"):
        load_config(path)


def test_unknown_key_stops(tmp_path: Path) -> None:
    path = _write_config(tmp_path, VALID_CONFIG + "extra: 1\n")
    with pytest.raises(ConfigError, match="Unknown configuration key: extra"):
        load_config(path)


def test_unreadable_path_stops(tmp_path: Path) -> None:
    path = tmp_path / "config.yaml"
    path.mkdir()
    with pytest.raises(
        ConfigError, match="Configuration file is unreadable: config.yaml"
    ):
        load_config(path)
