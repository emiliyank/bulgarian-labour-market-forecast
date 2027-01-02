"""Tests for the CLI skeleton and implemented data commands."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from lmf.cli import COMMANDS, app
from lmf.config import load_config
from tests.test_cedefop import write_cedefop_fixtures, write_clssi_fixture

runner = CliRunner()
LATER_COMMANDS = ("forecast", "index", "export")
REPO_CONFIG = Path(__file__).resolve().parents[1] / "config.yaml"


def test_help_lists_pipeline_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for name in COMMANDS:
        assert name in result.output
    lowered = result.output.lower()
    assert "download" in lowered
    assert "process" in lowered
    for name in LATER_COMMANDS:
        assert name in lowered
    assert "not yet available" not in lowered


@pytest.mark.parametrize("command", LATER_COMMANDS)
def test_later_command_help_describes_the_command(command: str) -> None:
    result = runner.invoke(app, [command, "--help"])
    assert result.exit_code == 0
    lowered = result.output.lower()
    assert command in lowered
    assert "not yet available" not in lowered


@pytest.mark.parametrize("command", LATER_COMMANDS)
def test_later_command_missing_inputs_fail(
    command: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for folder in (
        tmp_path / "data" / "raw",
        tmp_path / "data" / "processed",
        tmp_path / "data" / "reference",
        tmp_path / "data" / "output",
    ):
        folder.mkdir(parents=True, exist_ok=True)
    _write_cli_config(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, [command])
    assert result.exit_code == 1
    combined = f"{result.output}{result.stderr}"
    assert combined.strip()


def test_unknown_command_points_to_help() -> None:
    result = runner.invoke(app, ["not-a-command"])
    assert result.exit_code == 2
    combined = f"{result.output}{result.stderr}"
    assert "not-a-command" in combined
    assert "--help" in combined


def _write_complete_eurostat_fixture(
    path: Path, occupation_codes: tuple[str, ...]
) -> None:
    codes = ["TOTAL", *[f"OC{code}" for code in occupation_codes]]
    years = ["2011", "2012"]
    values: dict[str, float] = {}
    for isco_pos, _code in enumerate(codes):
        for time_pos, _year in enumerate(years):
            index = isco_pos * len(years) + time_pos
            values[str(index)] = 50.0 + isco_pos + time_pos
    payload = {
        "version": "2.0",
        "class": "dataset",
        "id": ["freq", "isco08", "age", "sex", "unit", "geo", "time"],
        "size": [1, len(codes), 1, 1, 1, 1, len(years)],
        "dimension": {
            "freq": {"category": {"index": {"A": 0}}},
            "isco08": {
                "category": {
                    "index": {code: position for position, code in enumerate(codes)}
                }
            },
            "age": {"category": {"index": {"Y15-74": 0}}},
            "sex": {"category": {"index": {"T": 0}}},
            "unit": {"category": {"index": {"THS_PER": 0}}},
            "geo": {"category": {"index": {"BG": 0}}},
            "time": {
                "category": {
                    "index": {year: position for position, year in enumerate(years)}
                }
            },
        },
        "value": values,
        "status": {"0": "b"},
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


def _write_cli_config(directory: Path) -> None:
    source = load_config(REPO_CONFIG)
    codes = ", ".join(f'"{code}"' for code in source.pipeline.occupation_codes)
    (directory / "config.yaml").write_text(
        f"""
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
  occupation_codes: [{codes}]
  cedefop_country: Bulgaria
  cedefop_small_persons: 10000
  cedefop_sum_tolerance_thousands: 1.0
  eurostat_small_thousands: 10.0
  jump_pct: 50
  http_timeout_seconds: 5
  eurostat_updated: "2026-12-10"
  expected_total:
    2011: 50.0
    2012: 51.0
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
""".strip()
        + "\n",
        encoding="utf-8",
    )


def test_download_and_eurostat_process_succeed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    raw = tmp_path / "data" / "raw"
    processed = tmp_path / "data" / "processed"
    reference = tmp_path / "data" / "reference"
    output = tmp_path / "data" / "output"
    for folder in (raw, processed, reference, output, raw / "eurostat"):
        folder.mkdir(parents=True, exist_ok=True)
    _write_cli_config(tmp_path)
    (reference / "occupations.csv").write_text(
        (REPO_CONFIG.parent / "data" / "reference" / "occupations.csv").read_text(
            encoding="utf-8"
        ),
        encoding="utf-8",
    )
    occupation_codes = load_config(REPO_CONFIG).pipeline.occupation_codes
    fixture_path = tmp_path / "eurostat.json"
    _write_complete_eurostat_fixture(fixture_path, occupation_codes)
    payload = fixture_path.read_bytes()
    write_cedefop_fixtures(tmp_path / "data" / "raw" / "cedefop")
    clssi_path = tmp_path / "clssi.xlsx"
    write_clssi_fixture(clssi_path)
    clssi_payload = clssi_path.read_bytes()

    class _FakeResponse:
        def __init__(self, content: bytes) -> None:
            self.status_code = 200
            self.content = content

    class _FakeClient:
        def __init__(self, **kwargs: object) -> None:
            return None

        def __enter__(self) -> _FakeClient:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def get(self, url: str, headers: dict[str, str] | None = None) -> _FakeResponse:
            if url.endswith(".xlsx"):
                return _FakeResponse(clssi_payload)
            return _FakeResponse(payload)

    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("lmf.sources.download.httpx.Client", _FakeClient)

    download_result = runner.invoke(app, ["download"])
    assert download_result.exit_code == 0, download_result.output
    assert (raw / "eurostat" / "lfsa_egai2d.json").exists()
    assert (raw / "eurostat" / "lfsa_egai2d.download.json").exists()

    process_result = runner.invoke(app, ["process"])
    assert process_result.exit_code == 0, process_result.output
    assert (processed / "employment.parquet").exists()


def test_backtest_help_describes_the_command() -> None:
    result = runner.invoke(app, ["backtest", "--help"])
    assert result.exit_code == 0
    lowered = result.output.lower()
    assert "backtest" in lowered
    assert "not yet available" not in lowered


def test_backtest_success_writes_choice_and_keeps_track_b_null(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from tests.fixtures.employment import write_employment_parquet

    for folder in (
        tmp_path / "data" / "raw",
        tmp_path / "data" / "processed",
        tmp_path / "data" / "reference",
        tmp_path / "data" / "output",
    ):
        folder.mkdir(parents=True, exist_ok=True)
    _write_cli_config(tmp_path)
    write_employment_parquet(tmp_path / "data" / "processed" / "employment.parquet")
    (tmp_path / "README.md").write_text("# Notes\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["backtest"])
    assert result.exit_code == 0, result.output
    processed = tmp_path / "data" / "processed"
    assert (processed / "backtest_cases.parquet").exists()
    assert (processed / "backtest_unavailable.parquet").exists()
    assert (processed / "model_choice.md").exists()
    config_text = (tmp_path / "config.yaml").read_text(encoding="utf-8")
    assert "track_b_chosen: null" in config_text
    loaded = load_config(tmp_path / "config.yaml")
    assert loaded.models.track_a_chosen is not None
    assert loaded.models.track_b_chosen is None


def test_backtest_missing_employment_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for folder in (
        tmp_path / "data" / "raw",
        tmp_path / "data" / "processed",
        tmp_path / "data" / "reference",
        tmp_path / "data" / "output",
    ):
        folder.mkdir(parents=True, exist_ok=True)
    _write_cli_config(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["backtest"])
    assert result.exit_code == 1
    combined = f"{result.output}{result.stderr}"
    assert "employment.parquet" in combined


def test_process_before_download_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for folder in (
        tmp_path / "data" / "raw",
        tmp_path / "data" / "processed",
        tmp_path / "data" / "reference",
        tmp_path / "data" / "output",
    ):
        folder.mkdir(parents=True, exist_ok=True)
    _write_cli_config(tmp_path)
    monkeypatch.chdir(tmp_path)
    result = runner.invoke(app, ["process"])
    assert result.exit_code == 1
    combined = f"{result.output}{result.stderr}"
    assert "Eurostat" in combined or "missing" in combined.lower()
