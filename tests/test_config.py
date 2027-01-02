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

sources:
  eurostat:
    url: "https://example.test/eurostat.json"
  clssi:
    url: "https://example.test/clssi.xlsx"
  cedefop_dir: data/raw/cedefop

pipeline:
  occupation_codes:
    - "11"
    - "12"
    - "13"
    - "14"
    - "21"
    - "22"
    - "23"
    - "24"
    - "25"
    - "26"
    - "31"
    - "32"
    - "33"
    - "34"
    - "35"
    - "41"
    - "42"
    - "43"
    - "44"
    - "51"
    - "52"
    - "53"
    - "54"
    - "61"
    - "62"
    - "63"
    - "71"
    - "72"
    - "73"
    - "74"
    - "75"
    - "81"
    - "82"
    - "83"
    - "91"
    - "92"
    - "93"
    - "94"
    - "95"
    - "96"
  cedefop_country: Bulgaria
  cedefop_small_persons: 10000
  cedefop_sum_tolerance_thousands: 1.0
  eurostat_small_thousands: 10.0
  jump_pct: 50
  http_timeout_seconds: 60
  eurostat_updated: "2026-12-10"
  expected_total:
    2011: 2962.2
    2025: 2921.1

models:
  candidates: [naive, linear_trend, damped_trend, average]
  damped_phi: 0.9
  origins: [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
  horizons: [1, 2, 3, 4, 5]
  selection_horizons: [3, 4, 5]
  break_years: [2011, 2019, 2021, 2024]
  share_sum_tolerance: 1.0e-9
  mase_guard: unavailable
  track_a_chosen: null
  track_b_chosen: null
forecast_scenarios:
  origin_year: 2025
  outlook_years: [2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034, 2035]
  scenario_year: 2035
  n_draws: 40
  interval_low: 0.10
  interval_high: 0.90
  low_annual_gap: 0.005
  high_annual_gap: 0.005
  low_assumption: "Low total path uses a 0.5 point yearly downward shift."
  high_assumption: "High total path uses a 0.5 point yearly upward shift."
shortage_index:
  growth_start_year: 2025
  growth_end_year: 2035
  replacement_start_year: 2025
  replacement_end_year: 2035
  min_components: 2
  n_confidence_runs: 40
  confidence_high: 0.80
  confidence_medium: 0.60
  openings_rel_tolerance: 0.10
  survey_path: data/reference/ea_employer_survey_2026.csv
  education_year: 2023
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
    assert config.sources.eurostat_url == "https://example.test/eurostat.json"
    assert config.sources.clssi_url == "https://example.test/clssi.xlsx"
    assert config.sources.cedefop_dir == (tmp_path / "data/raw/cedefop").resolve()
    assert len(config.pipeline.occupation_codes) == 40
    assert config.pipeline.occupation_codes[0] == "11"
    assert config.pipeline.cedefop_country == "Bulgaria"
    assert config.pipeline.cedefop_small_persons == 10000
    assert config.pipeline.cedefop_sum_tolerance_thousands == 1.0
    assert config.pipeline.eurostat_small_thousands == 10.0
    assert config.pipeline.jump_pct == 50
    assert config.pipeline.http_timeout_seconds == 60
    assert config.pipeline.eurostat_updated == "2026-12-10"
    assert config.pipeline.expected_total[2011] == 2962.2
    assert config.pipeline.expected_total[2025] == 2921.1
    assert config.models.candidates == (
        "naive",
        "linear_trend",
        "damped_trend",
        "average",
    )
    assert config.models.damped_phi == 0.9
    assert config.models.origins == (
        2016,
        2017,
        2018,
        2019,
        2020,
        2021,
        2022,
        2023,
        2024,
    )
    assert config.models.horizons == (1, 2, 3, 4, 5)
    assert config.models.selection_horizons == (3, 4, 5)
    assert config.models.break_years == (2011, 2019, 2021, 2024)
    assert config.models.share_sum_tolerance == 1.0e-9
    assert config.models.mase_guard == "unavailable"
    assert config.models.track_a_chosen is None
    assert config.models.track_b_chosen is None
    assert config.forecast_scenarios.origin_year == 2025
    assert config.forecast_scenarios.outlook_years[-1] == 2035
    assert config.forecast_scenarios.n_draws == 40
    assert config.forecast_scenarios.interval_low == 0.10
    assert config.forecast_scenarios.interval_high == 0.90
    assert config.shortage_index.min_components == 2
    assert config.shortage_index.n_confidence_runs == 40
    assert config.shortage_index.education_year == 2023
    assert config.shortage_index.survey_path == (
        tmp_path / "data/reference/ea_employer_survey_2026.csv"
    ).resolve()


def test_repeated_loads_return_identical_settings(tmp_path: Path) -> None:
    path = _write_config(tmp_path, VALID_CONFIG)
    first = load_config(path)
    second = load_config(path)
    assert first == second
    assert first.seed == second.seed
    assert first.data == second.data
    assert first.sources == second.sources
    assert first.pipeline == second.pipeline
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
    start = VALID_CONFIG.find("forecast_scenarios:")
    end = VALID_CONFIG.find("shortage_index:")
    content = VALID_CONFIG[:start] + VALID_CONFIG[end:]
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError, match="Missing required configuration key: forecast_scenarios"
    ):
        load_config(path)


def test_missing_forecast_inner_key_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace("  n_draws: 40\n", "")
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError,
        match="Missing required configuration key: forecast_scenarios.n_draws",
    ):
        load_config(path)


def test_invalid_forecast_draws_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace("  n_draws: 40", "  n_draws: 0")
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError,
        match="Invalid configuration key forecast_scenarios.n_draws",
    ):
        load_config(path)


def test_unknown_shortage_key_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace(
        "  education_year: 2023\n",
        "  education_year: 2023\n  extra_shortage: 1\n",
    )
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError, match="Unknown configuration key: shortage_index.extra_shortage"
    ):
        load_config(path)


def test_null_forecast_mapping_stops(tmp_path: Path) -> None:
    start = VALID_CONFIG.find("forecast_scenarios:")
    end = VALID_CONFIG.find("shortage_index:")
    content = (
        VALID_CONFIG[:start] + "forecast_scenarios: null\n" + VALID_CONFIG[end:]
    )
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError,
        match=(
            "Invalid type for configuration key forecast_scenarios: "
            "expected mapping, got NoneType"
        ),
    ):
        load_config(path)


def test_missing_models_key_stops(tmp_path: Path) -> None:
    start = VALID_CONFIG.find("models:")
    end = VALID_CONFIG.find("forecast_scenarios:")
    content = VALID_CONFIG[:start] + VALID_CONFIG[end:]
    path = _write_config(tmp_path, content)
    with pytest.raises(ConfigError, match="Missing required configuration key: models"):
        load_config(path)


def test_missing_inner_models_key_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace("  damped_phi: 0.9\n", "")
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError, match="Missing required configuration key: models.damped_phi"
    ):
        load_config(path)


def test_invalid_damped_phi_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace("  damped_phi: 0.9", "  damped_phi: high")
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError,
        match=(
            "Invalid type for configuration key models.damped_phi: "
            "expected number, got str"
        ),
    ):
        load_config(path)


def test_unknown_models_key_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace(
        "  track_b_chosen: null\n",
        "  track_b_chosen: null\n  extra_model: 1\n",
    )
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError, match="Unknown configuration key: models.extra_model"
    ):
        load_config(path)


def test_null_models_mapping_stops(tmp_path: Path) -> None:
    start = VALID_CONFIG.find("models:")
    end = VALID_CONFIG.find("forecast_scenarios:")
    content = VALID_CONFIG[:start] + "models: null\n" + VALID_CONFIG[end:]
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError,
        match=(
            "Invalid type for configuration key models: "
            "expected mapping, got NoneType"
        ),
    ):
        load_config(path)


def test_missing_sources_stops(tmp_path: Path) -> None:
    content = VALID_CONFIG.replace(
        """
sources:
  eurostat:
    url: "https://example.test/eurostat.json"
  clssi:
    url: "https://example.test/clssi.xlsx"
  cedefop_dir: data/raw/cedefop
""",
        "",
    )
    path = _write_config(tmp_path, content)
    with pytest.raises(
        ConfigError, match="Missing required configuration key: sources"
    ):
        load_config(path)


def test_missing_pipeline_stops(tmp_path: Path) -> None:
    start = content_without_pipeline()
    path = _write_config(tmp_path, start)
    with pytest.raises(
        ConfigError, match="Missing required configuration key: pipeline"
    ):
        load_config(path)


def content_without_pipeline() -> str:
    lines = []
    skipping = False
    for line in VALID_CONFIG.splitlines(keepends=True):
        if line.startswith("pipeline:"):
            skipping = True
            continue
        if skipping and line.startswith("models:"):
            skipping = False
        if not skipping:
            lines.append(line)
    return "".join(lines)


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
