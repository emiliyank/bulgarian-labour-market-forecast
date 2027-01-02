"""Tests for two-track outlooks, ranges, coverage, and official-table protection."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lmf.config import load_config
from lmf.errors import PipelineError
from lmf.forecast import (
    TRACK_B_ASSIGNMENT,
    _coverage_note,
    _share_draws,
    build_total_paths,
    run_forecast,
)
from lmf.models import TRACK_A, TRACK_B, load_employment
from tests.fixtures.forecast import write_phase3_workspace


@pytest.fixture(scope="module")
def forecast_workspace(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("forecast")
    write_phase3_workspace(root, track_a_chosen="average")
    config = load_config(root / "config.yaml")
    run_forecast(
        config,
        config_path=root / "config.yaml",
        readme_path=root / "README.md",
    )
    return root


def test_track_totals_use_own_2025_sums_and_cedefop_growth(
    forecast_workspace: Path,
) -> None:
    config = load_config(forecast_workspace / "config.yaml")
    processed = forecast_workspace / "data" / "processed"
    employment = load_employment(processed / "employment.parquet")
    track_a = pd.read_parquet(processed / "track_a_shares.parquet")
    track_b = pd.read_parquet(processed / "track_b_shares.parquet")
    cedefop_total = pd.read_parquet(processed / "cedefop_total.parquet")
    paths = pd.read_parquet(processed / "total_paths.parquet")
    rebuilt = build_total_paths(
        employment=employment[employment["year"] <= 2025],
        track_a=track_a[track_a["year"] <= 2025],
        track_b=track_b[track_b["year"] <= 2025],
        cedefop_total=cedefop_total,
        config=config,
    )
    pd.testing.assert_frame_equal(
        paths.sort_values(["path", "scenario", "year"]).reset_index(drop=True),
        rebuilt.sort_values(["path", "scenario", "year"]).reset_index(drop=True),
    )
    track_a_2025 = float(
        track_a[track_a["year"] == 2025]["employed_thousands"].sum()
    )
    track_b_2025 = float(
        track_b[track_b["year"] == 2025]["employed_thousands"].sum()
    )
    national_2025 = float(
        employment[(employment["code"] == "TOTAL") & (employment["year"] == 2025)][
            "employed_thousands"
        ].iloc[0]
    )
    cedefop_2025 = float(
        cedefop_total[cedefop_total["year"] == 2025]["employed_thousands"].iloc[0]
    )
    cedefop_2035 = float(
        cedefop_total[cedefop_total["year"] == 2035]["employed_thousands"].iloc[0]
    )
    multiplier = cedefop_2035 / cedefop_2025
    baseline = paths[paths["scenario"] == "baseline"]
    assert (
        float(
            baseline[(baseline["path"] == TRACK_A) & (baseline["year"] == 2025)][
                "employed_thousands"
            ].iloc[0]
        )
        == pytest.approx(track_a_2025)
    )
    assert (
        float(
            baseline[(baseline["path"] == TRACK_B) & (baseline["year"] == 2025)][
                "employed_thousands"
            ].iloc[0]
        )
        == pytest.approx(track_b_2025)
    )
    assert (
        float(
            baseline[
                (baseline["path"] == "national_reference") & (baseline["year"] == 2025)
            ]["employed_thousands"].iloc[0]
        )
        == pytest.approx(national_2025)
    )
    assert (
        float(
            baseline[(baseline["path"] == TRACK_A) & (baseline["year"] == 2035)][
                "employed_thousands"
            ].iloc[0]
        )
        == pytest.approx(track_a_2025 * multiplier)
    )
    assert cedefop_2025 != pytest.approx(track_a_2025)
    outlook = pd.read_parquet(processed / "forecast_track_a.parquet")
    year_2035 = outlook[outlook["year"] == 2035]
    track_total = float(
        baseline[(baseline["path"] == TRACK_A) & (baseline["year"] == 2035)][
            "employed_thousands"
        ].iloc[0]
    )
    national_total = float(
        baseline[
            (baseline["path"] == "national_reference") & (baseline["year"] == 2035)
        ]["employed_thousands"].iloc[0]
    )
    assert float(year_2035["mid"].sum()) == pytest.approx(track_total)
    assert float(year_2035["mid"].sum()) != pytest.approx(national_total)


def test_scenario_paths_keep_baseline_shares(forecast_workspace: Path) -> None:
    processed = forecast_workspace / "data" / "processed"
    outlook = pd.read_parquet(processed / "forecast_track_a.parquet")
    paths = pd.read_parquet(processed / "total_paths.parquet")
    row = outlook[(outlook["code"] == "OC11") & (outlook["year"] == 2035)].iloc[0]
    low_total = float(
        paths[
            (paths["path"] == TRACK_A)
            & (paths["scenario"] == "low")
            & (paths["year"] == 2035)
        ]["employed_thousands"].iloc[0]
    )
    high_total = float(
        paths[
            (paths["path"] == TRACK_A)
            & (paths["scenario"] == "high")
            & (paths["year"] == 2035)
        ]["employed_thousands"].iloc[0]
    )
    baseline_total = float(
        paths[
            (paths["path"] == TRACK_A)
            & (paths["scenario"] == "baseline")
            & (paths["year"] == 2035)
        ]["employed_thousands"].iloc[0]
    )
    assert float(row["low_scenario"]) == pytest.approx(float(row["share"]) * low_total)
    assert float(row["high_scenario"]) == pytest.approx(
        float(row["share"]) * high_total
    )
    assert float(row["mid"]) == pytest.approx(float(row["share"]) * baseline_total)
    assert low_total < baseline_total < high_total
    config_text = (forecast_workspace / "config.yaml").read_text(encoding="utf-8")
    assert "low_annual_gap: 0.005" in config_text
    assert "high_annual_gap: 0.005" in config_text


def test_official_table_stays_unchanged(forecast_workspace: Path) -> None:
    employment = load_employment(
        forecast_workspace / "data" / "processed" / "employment.parquet"
    )
    missing = employment[
        (employment["code"] == "OC63") & employment["employed_thousands"].isna()
    ]
    assert set(missing["year"]) >= {2014, 2015, 2017, 2019, 2025}
    raw_files = list((forecast_workspace / "data" / "raw").rglob("*"))
    assert all("track_b" not in path.name for path in raw_files)


def test_track_b_average_assignment_is_recorded(forecast_workspace: Path) -> None:
    loaded = load_config(forecast_workspace / "config.yaml")
    assert loaded.models.track_a_chosen == "average"
    assert loaded.models.track_b_chosen == "average"
    readme = (forecast_workspace / "README.md").read_text(encoding="utf-8")
    assert "Track B had no scored horizons 3 to 5" in readme
    assert "assigned because it is the model Track A chose" in readme
    assert TRACK_B_ASSIGNMENT.split(".")[0] in readme


def test_share_forecasts_sum_to_one_and_include_ranges(
    forecast_workspace: Path,
) -> None:
    processed = forecast_workspace / "data" / "processed"
    track_a = pd.read_parquet(processed / "forecast_track_a.parquet")
    track_b = pd.read_parquet(processed / "forecast_track_b.parquet")
    assert set(track_a["code"]) and "OC63" not in set(track_a["code"])
    assert "OC63" in set(track_b["code"])
    assert track_a["code"].nunique() == 39
    assert track_b["code"].nunique() == 40
    for table in (track_a, track_b):
        assert set(table["year"]) == set(range(2026, 2036))
        for _year, group in table.groupby("year"):
            assert float(group["share"].sum()) == pytest.approx(1.0, abs=1e-9)
            assert (group["low80"] <= group["mid"]).all()
            assert (group["mid"] <= group["high80"]).all()
            assert (group["low_scenario_low80"] <= group["low_scenario"]).all()
            assert (group["low_scenario"] <= group["low_scenario_high80"]).all()
            assert (group["high_scenario_low80"] <= group["high_scenario"]).all()
            assert (group["high_scenario"] <= group["high_scenario_high80"]).all()
            assert (group["scenario_label"] == "scenario").all()


def test_horizon_scaling_and_track_b_substitution(forecast_workspace: Path) -> None:
    processed = forecast_workspace / "data" / "processed"
    track_a = pd.read_parquet(processed / "forecast_track_a.parquet")
    track_b = pd.read_parquet(processed / "forecast_track_b.parquet")
    year_2031_a = track_a[track_a["year"] == 2031]
    assert (year_2031_a["range_source_horizon"] == 5).all()
    assert year_2031_a["range_scaled"].all()
    assert not year_2031_a["range_substituted"].any()
    cases = pd.read_parquet(processed / "backtest_cases.parquet")
    track_b_horizons = set(
        cases[(cases["track"] == TRACK_B) & (cases["model"] == "average")][
            "horizon"
        ].unique()
    )
    year_2028_b = track_b[track_b["year"] == 2028]
    if 3 not in track_b_horizons:
        assert year_2028_b["range_substituted"].all()
        assert (year_2028_b["range_source_horizon"] <= 2).all()
        assert year_2028_b["range_scaled"].all()
    year_2026_a = track_a[track_a["year"] == 2026]
    assert (year_2026_a["range_source_horizon"] == 1).all()
    assert not year_2026_a["range_scaled"].any()


def test_coverage_holds_out_origin_and_checks_actual_shares(
    forecast_workspace: Path,
) -> None:
    coverage = pd.read_parquet(
        forecast_workspace / "data" / "processed" / "range_coverage.parquet"
    )
    assert set(coverage["horizon"]) == {1, 2, 3, 4, 5}
    scored = coverage[coverage["status"] == "scored"]
    assert not scored.empty
    assert (scored["n_scored"] > 0).all()
    assert (scored["coverage"] == scored["n_inside"] / scored["n_scored"]).all()
    unavailable = coverage[coverage["status"] == "unavailable"]
    if not unavailable.empty:
        assert unavailable["coverage"].isna().all()
        assert (unavailable["n_scored"] == 0).all()
    readme = (forecast_workspace / "README.md").read_text(encoding="utf-8")
    track_b_cases = pd.read_parquet(
        forecast_workspace / "data" / "processed" / "backtest_cases.parquet"
    )
    track_b_scored = track_b_cases[
        (track_b_cases["track"] == TRACK_B) & (track_b_cases["model"] == "average")
    ]
    for horizon in (1, 2, 3, 4, 5):
        horizon_cases = track_b_scored[track_b_scored["horizon"] == horizon]
        if horizon_cases.empty:
            continue
        if horizon_cases["origin"].nunique() == 1:
            assert "hold-out left no remaining origin errors" in readme
            assert "Track A errors were not borrowed" in readme


def test_non_positive_draw_stops() -> None:
    with pytest.raises(PipelineError, match="not positive"):
        _share_draws(
            point_shares={"OC11": 0.5, "OC12": -0.1},
            codes=["OC11", "OC12"],
            errors=np.array([0.0]),
            n_draws=1,
            scale=False,
            source_horizon=1,
            requested_horizon=1,
            track=TRACK_A,
            year=2026,
            rng=np.random.default_rng(0),
            share_sum_tolerance=1e-9,
        )


def test_missing_track_a_model_stops(tmp_path: Path) -> None:
    write_phase3_workspace(tmp_path, track_a_chosen=None)
    config = load_config(tmp_path / "config.yaml")
    with pytest.raises(PipelineError, match="Track A has no chosen model"):
        run_forecast(
            config,
            config_path=tmp_path / "config.yaml",
            readme_path=tmp_path / "README.md",
        )
    assert not (tmp_path / "data" / "processed" / "forecast_track_a.parquet").exists()


def test_track_b_holdout_block_is_recorded() -> None:
    coverage = pd.DataFrame(
        [
            {
                "track": TRACK_B,
                "horizon": 1,
                "n_scored": 0,
                "n_inside": 0,
                "coverage": None,
                "status": "unavailable",
                "holdout_blocked": True,
            }
        ]
    )
    cases = pd.DataFrame([{"track": TRACK_B, "horizon": 1, "origin": 2016}])
    note = _coverage_note(coverage, cases)
    assert "hold-out left no remaining origin errors" in note
    assert "Track A errors were not borrowed" in note


def test_repeat_forecast_is_identical(forecast_workspace: Path) -> None:
    processed = forecast_workspace / "data" / "processed"
    first_a = pd.read_parquet(processed / "forecast_track_a.parquet")
    first_b = pd.read_parquet(processed / "forecast_track_b.parquet")
    first_paths = pd.read_parquet(processed / "total_paths.parquet")
    config = load_config(forecast_workspace / "config.yaml")
    run_forecast(
        config,
        config_path=forecast_workspace / "config.yaml",
        readme_path=forecast_workspace / "README.md",
    )
    pd.testing.assert_frame_equal(
        first_a, pd.read_parquet(processed / "forecast_track_a.parquet")
    )
    pd.testing.assert_frame_equal(
        first_b, pd.read_parquet(processed / "forecast_track_b.parquet")
    )
    pd.testing.assert_frame_equal(
        first_paths, pd.read_parquet(processed / "total_paths.parquet")
    )
