"""Tests for the two-track rolling backtest and later model choice."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from lmf.backtest import (
    choose_track_model,
    forecast_origin,
    jump_check,
    naive_mae,
    run_backtest,
    score_case,
    sensitivity_choice,
)
from lmf.config import load_config
from lmf.errors import PipelineError
from lmf.models import (
    TRACK_A,
    TRACK_B,
    build_track_a_shares,
    build_track_b_employment,
    build_track_b_shares,
    origin_track_history,
)
from tests.fixtures.employment import OCCUPATION_CODES, write_employment_parquet
from tests.test_config import VALID_CONFIG

MODELS = ("naive", "linear_trend", "damped_trend", "average")


def _write_workspace(tmp_path: Path, **fixture_kwargs: object) -> Path:
    processed = tmp_path / "data" / "processed"
    processed.mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "raw").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "reference").mkdir(parents=True, exist_ok=True)
    (tmp_path / "data" / "output").mkdir(parents=True, exist_ok=True)
    write_employment_parquet(processed / "employment.parquet", **fixture_kwargs)
    (tmp_path / "config.yaml").write_text(VALID_CONFIG, encoding="utf-8")
    (tmp_path / "README.md").write_text("# Notes\n", encoding="utf-8")
    return tmp_path


def test_origin_history_uses_only_years_up_to_origin(tmp_path: Path) -> None:
    workspace = _write_workspace(tmp_path)
    employment = pd.read_parquet(
        workspace / "data" / "processed" / "employment.parquet"
    )
    history = origin_track_history(
        employment, OCCUPATION_CODES, 2016, TRACK_A, 1.0e-9
    )
    assert int(history["year"].max()) == 2016
    assert 2017 not in set(history["year"])


def test_origin_limited_track_b_fill_ignores_later_oc63(tmp_path: Path) -> None:
    workspace = _write_workspace(tmp_path)
    employment = pd.read_parquet(
        workspace / "data" / "processed" / "employment.parquet"
    )
    origin_fill = build_track_b_employment(
        employment[employment["year"] <= 2017],
        OCCUPATION_CODES,
        max_year=2017,
    )
    oc63_2017 = origin_fill[
        (origin_fill["code"] == "OC63") & (origin_fill["year"] == 2017)
    ].iloc[0]
    assert bool(oc63_2017["filled"]) is True
    assert float(oc63_2017["employed_thousands"]) == 3.3
    assert int(oc63_2017["filled_from_year"]) == 2016

    changed = employment.copy()
    changed.loc[
        (changed["code"] == "OC63") & (changed["year"] == 2018),
        "employed_thousands",
    ] = 9.9
    later_fill = build_track_b_employment(
        changed[changed["year"] <= 2017],
        OCCUPATION_CODES,
        max_year=2017,
    )
    later_2017 = later_fill[
        (later_fill["code"] == "OC63") & (later_fill["year"] == 2017)
    ].iloc[0]
    assert float(later_2017["employed_thousands"]) == 3.3


def test_track_a_and_track_b_scoring_rules(tmp_path: Path) -> None:
    workspace = _write_workspace(tmp_path)
    config = load_config(workspace / "config.yaml")
    run_backtest(config, config_path=workspace / "config.yaml", choose_models=False)
    processed = workspace / "data" / "processed"
    cases = pd.read_parquet(processed / "backtest_cases.parquet")
    unavailable = pd.read_parquet(processed / "backtest_unavailable.parquet")

    track_a = cases[cases["track"] == TRACK_A]
    assert set(track_a["origin"]) == set(config.models.origins)
    assert set(track_a["model"]) == set(MODELS)
    scored_a_2020 = track_a[
        (track_a["origin"] == 2019) & (track_a["horizon"] == 1)
    ]
    assert not scored_a_2020.empty

    track_b = cases[cases["track"] == TRACK_B]
    assert set(track_b["target_year"]) == {2018}
    scored_pairs = set(
        zip(track_b["origin"], track_b["horizon"], strict=False)
    )
    assert scored_pairs == {(2016, 2), (2017, 1)}

    unavailable_b = unavailable[unavailable["track"] == TRACK_B]
    filled_targets = unavailable_b[unavailable_b["target_year"] == 2019]
    assert not filled_targets.empty
    assert filled_targets["reason"].str.contains("official").any()
    assert 2019 not in set(track_b["target_year"])


def test_mae_and_mase_use_percentage_points(tmp_path: Path) -> None:
    workspace = _write_workspace(tmp_path)
    config = load_config(workspace / "config.yaml")
    run_backtest(config, config_path=workspace / "config.yaml", choose_models=False)
    cases = pd.read_parquet(
        workspace / "data" / "processed" / "backtest_cases.parquet"
    )
    row = cases.iloc[0]
    expected = abs(float(row["forecast_share"]) - float(row["actual_share"])) * 100
    assert abs(float(row["abs_error_pp"]) - expected) <= 1.0e-9
    if not bool(row["mase_guarded"]):
        assert row["mase"] is not None
        assert float(row["mase"]) >= 0

    summary = pd.read_parquet(
        workspace / "data" / "processed" / "backtest_summary.parquet"
    )
    horizon_rows = summary[summary["horizon"].notna() & summary["code"].isna()]
    occupation_rows = summary[summary["code"].notna() & summary["horizon"].isna()]
    assert not horizon_rows.empty
    assert not occupation_rows.empty
    assert set(summary["track"]) == {TRACK_A, TRACK_B}
    assert set(summary["model"]) == set(MODELS)


def test_zero_naive_mae_is_guarded() -> None:
    history = pd.DataFrame(
        {
            "code": ["OC11", "OC11", "OC11"],
            "year": [2014, 2015, 2016],
            "share": [0.2, 0.2, 0.2],
        }
    )
    assert naive_mae(history, "OC11") == 0.0
    scored = score_case(
        forecast_share=0.25,
        actual_share=0.2,
        naive_error=0.0,
        mase_guard="unavailable",
    )
    assert scored["mase"] is None
    assert scored["mase_guarded"] is True
    assert abs(float(scored["abs_error_pp"]) - 5.0) <= 1.0e-9


def test_leakage_post_origin_change_does_not_alter_forecast(
    tmp_path: Path,
) -> None:
    workspace = _write_workspace(tmp_path)
    employment = pd.read_parquet(
        workspace / "data" / "processed" / "employment.parquet"
    )
    first = forecast_origin(
        employment,
        OCCUPATION_CODES,
        origin=2017,
        horizon=2,
        track=TRACK_B,
        model_name="linear_trend",
        damped_phi=0.9,
        share_sum_tolerance=1.0e-9,
    )
    changed = employment.copy()
    changed.loc[
        (changed["code"] == "OC11") & (changed["year"] == 2019),
        "employed_thousands",
    ] = 99.0
    changed.loc[
        (changed["code"] == "OC63") & (changed["year"] == 2018),
        "employed_thousands",
    ] = 9.9
    second = forecast_origin(
        changed,
        OCCUPATION_CODES,
        origin=2017,
        horizon=2,
        track=TRACK_B,
        model_name="linear_trend",
        damped_phi=0.9,
        share_sum_tolerance=1.0e-9,
    )
    pd.testing.assert_frame_equal(first["history"], second["history"])
    pd.testing.assert_frame_equal(first["forecast"], second["forecast"])
    pd.testing.assert_series_equal(
        first["filled_oc63"], second["filled_oc63"], check_names=False
    )


def test_missing_employment_stops(tmp_path: Path) -> None:
    workspace = _write_workspace(tmp_path)
    (workspace / "data" / "processed" / "employment.parquet").unlink()
    config = load_config(workspace / "config.yaml")
    with pytest.raises(PipelineError, match="employment.parquet"):
        run_backtest(
            config, config_path=workspace / "config.yaml", choose_models=False
        )


def _choice_cases(rows: list[dict[str, object]]) -> pd.DataFrame:
    return pd.DataFrame(rows)


def test_choice_picks_strictly_better_model() -> None:
    rows = []
    scores = {
        "naive": 1.2,
        "linear_trend": 0.8,
        "damped_trend": 0.9,
        "average": 1.0,
    }
    for model, mase in scores.items():
        for horizon in (3, 4, 5):
            rows.append(
                {
                    "track": TRACK_A,
                    "model": model,
                    "horizon": horizon,
                    "mase": mase,
                    "mase_guarded": False,
                    "crosses_break": False,
                }
            )
    decision = choose_track_model(
        _choice_cases(rows),
        TRACK_A,
        MODELS,
        (3, 4, 5),
    )
    assert decision["stopped"] is False
    assert decision["chosen"] == "linear_trend"


def test_choice_keeps_naive_unless_strictly_beaten() -> None:
    rows = []
    scores = {
        "naive": 0.8,
        "linear_trend": 0.8,
        "damped_trend": 0.9,
        "average": 1.1,
    }
    for model, mase in scores.items():
        rows.append(
            {
                "track": TRACK_A,
                "model": model,
                "horizon": 3,
                "mase": mase,
                "mase_guarded": False,
                "crosses_break": False,
            }
        )
    decision = choose_track_model(
        _choice_cases(rows),
        TRACK_A,
        MODELS,
        (3, 4, 5),
    )
    assert decision["chosen"] == "naive"
    assert "nothing clearly beat" in str(decision["reason"]).lower()


def test_choice_tie_break_prefers_simpler_non_naive_model() -> None:
    rows = []
    scores = {
        "naive": 1.5,
        "linear_trend": 0.7,
        "damped_trend": 0.7,
        "average": 0.9,
    }
    for model, mase in scores.items():
        rows.append(
            {
                "track": TRACK_A,
                "model": model,
                "horizon": 4,
                "mase": mase,
                "mase_guarded": False,
                "crosses_break": False,
            }
        )
    decision = choose_track_model(
        _choice_cases(rows),
        TRACK_A,
        MODELS,
        (3, 4, 5),
    )
    assert decision["chosen"] == "linear_trend"


def test_track_b_choice_stops_without_selection_scores() -> None:
    rows = [
        {
            "track": TRACK_B,
            "model": "naive",
            "horizon": 1,
            "mase": 0.5,
            "mase_guarded": False,
            "crosses_break": False,
        }
    ]
    decision = choose_track_model(
        _choice_cases(rows),
        TRACK_B,
        MODELS,
        (3, 4, 5),
    )
    assert decision["stopped"] is True
    assert decision["chosen"] is None
    assert "horizons 3" in str(decision["reason"]).lower() or "3 to 5" in str(
        decision["reason"]
    )


def test_sensitivity_stops_when_too_few_cases_remain() -> None:
    rows = [
        {
            "track": TRACK_A,
            "model": "naive",
            "horizon": 3,
            "mase": 1.0,
            "mase_guarded": False,
            "crosses_break": True,
        }
    ]
    result = sensitivity_choice(
        _choice_cases(rows),
        TRACK_A,
        MODELS,
        (3, 4, 5),
    )
    assert result["stopped"] is True
    assert "too few" in str(result["reason"]).lower()


def test_jump_check_compares_totals_and_shares(tmp_path: Path) -> None:
    workspace = _write_workspace(tmp_path)
    employment = pd.read_parquet(
        workspace / "data" / "processed" / "employment.parquet"
    )
    track_a = build_track_a_shares(employment, OCCUPATION_CODES, 1.0e-9)
    track_b = build_track_b_shares(
        build_track_b_employment(employment, OCCUPATION_CODES), 1.0e-9
    )
    result = jump_check(
        employment,
        track_a,
        track_b,
        (2011, 2019, 2021, 2024),
    )
    years = {row["year"] for row in result["years"]}
    assert 2011 not in years
    assert years == {2019, 2021, 2024}
    assert "track_a_total_larger" in result
    assert "track_b_total_larger" in result


def test_choice_write_back_and_track_b_stop(tmp_path: Path) -> None:
    workspace = _write_workspace(tmp_path)
    config = load_config(workspace / "config.yaml")
    run_backtest(
        config,
        config_path=workspace / "config.yaml",
        readme_path=workspace / "README.md",
        choose_models=True,
    )
    updated = load_config(workspace / "config.yaml")
    assert updated.models.track_a_chosen in MODELS
    assert updated.models.track_b_chosen is None
    notes = (workspace / "data" / "processed" / "model_choice.md").read_text(
        encoding="utf-8"
    )
    readme = (workspace / "README.md").read_text(encoding="utf-8")
    assert "Track A" in notes
    assert "Track B" in notes
    assert "stop" in notes.lower()
    assert "Track A" in readme
    assert "Track B" in readme
    employment = pd.read_parquet(
        workspace / "data" / "processed" / "employment.parquet"
    )
    missing = employment[
        (employment["code"] == "OC63") & employment["employed_thousands"].isna()
    ]
    assert not missing.empty


def test_repeated_backtest_reproduces_scores(tmp_path: Path) -> None:
    workspace = _write_workspace(tmp_path)
    config = load_config(workspace / "config.yaml")
    run_backtest(config, config_path=workspace / "config.yaml", choose_models=False)
    first = pd.read_parquet(
        workspace / "data" / "processed" / "backtest_cases.parquet"
    )
    run_backtest(config, config_path=workspace / "config.yaml", choose_models=False)
    second = pd.read_parquet(
        workspace / "data" / "processed" / "backtest_cases.parquet"
    )
    pd.testing.assert_frame_equal(first, second)
