"""Tests for the public forecast JSON export."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lmf.config import load_config
from lmf.errors import PipelineError
from lmf.export import run_export
from lmf.forecast import run_forecast
from lmf.models import load_employment
from lmf.shortage import run_index
from tests.fixtures.forecast import write_phase3_workspace


@pytest.fixture(scope="module")
def export_workspace(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("export")
    write_phase3_workspace(root, track_a_chosen="average")
    config = load_config(root / "config.yaml")
    run_forecast(
        config,
        config_path=root / "config.yaml",
        readme_path=root / "README.md",
    )
    run_index(load_config(root / "config.yaml"))
    run_export(load_config(root / "config.yaml"))
    return root


def _payload(root: Path) -> dict[str, object]:
    return json.loads(
        (root / "data" / "output" / "forecast_v1.json").read_text(encoding="utf-8")
    )


def test_public_file_structure_and_ranges(export_workspace: Path) -> None:
    payload = _payload(export_workspace)
    assert payload["version"] == "1.0.0"
    tracks = payload["tracks"]
    assert isinstance(tracks, dict)
    assert tracks["track_a_39"]["excludes"] == ["63"]
    assert tracks["track_b_40_filled"]["model"] == "average"
    assignment = tracks["track_b_40_filled"]["model_assignment"]
    assert "no scored horizons 3 to 5" in assignment
    occupations = payload["occupations"]
    assert isinstance(occupations, list)
    assert len(occupations) == 40
    oc11 = next(item for item in occupations if item["code"] == "11")
    oc63 = next(item for item in occupations if item["code"] == "63")
    assert "track_a_39" in oc11["tracks"]
    assert "track_a_39" not in oc63["tracks"]
    assert "track_b_40_filled" in oc63["tracks"]
    forecast = oc11["tracks"]["track_a_39"]["forecast"]
    assert [row["year"] for row in forecast] == list(range(2026, 2036))
    for row in forecast:
        assert row["low80"] <= row["mid"] <= row["high80"]
        assert (
            row["low_scenario_low80"]
            <= row["low_scenario"]
            <= row["low_scenario_high80"]
        )
        assert (
            row["high_scenario_low80"]
            <= row["high_scenario"]
            <= row["high_scenario_high80"]
        )
        assert row["scenario"] is True
    filled_years = [
        item
        for item in oc63["tracks"]["track_b_40_filled"]["history"]
        if item["filled"]
    ]
    assert filled_years
    assert all("filled_from_year" in item for item in filled_years)
    official_missing = [
        item
        for item in oc63["history"]
        if item["year"] in {2014, 2015, 2017, 2019, 2025}
    ]
    assert official_missing
    assert all(item["employed_thousands"] is None for item in official_missing)
    employment = load_employment(
        export_workspace / "data" / "processed" / "employment.parquet"
    )
    missing = employment[
        (employment["code"] == "OC63") & employment["employed_thousands"].isna()
    ]
    assert not missing.empty


def test_public_file_has_no_cedefop_raw_contents(export_workspace: Path) -> None:
    text = (export_workspace / "data" / "output" / "forecast_v1.json").read_text(
        encoding="utf-8"
    )
    assert "Job_openings_occupation.xlsx" not in text
    assert "data/raw/cedefop" not in text
    assert "Employment_occupation_detail.xlsx" not in text


def test_missing_forecast_or_index_stops(tmp_path: Path) -> None:
    write_phase3_workspace(tmp_path, track_a_chosen="average")
    with pytest.raises(PipelineError, match="Track A forecast"):
        run_export(load_config(tmp_path / "config.yaml"))


def test_repeat_export_keeps_the_same_figures(export_workspace: Path) -> None:
    first = _payload(export_workspace)
    run_export(load_config(export_workspace / "config.yaml"))
    second = _payload(export_workspace)
    first.pop("generated_at")
    second.pop("generated_at")
    assert first == second
