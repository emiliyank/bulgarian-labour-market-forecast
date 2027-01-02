"""Tests for shortage ranks, labels, confidence, and sanity checks."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lmf.config import load_config
from lmf.errors import PipelineError
from lmf.forecast import run_forecast
from lmf.models import TRACK_B
from lmf.shortage import (
    _reweight,
    assign_label_thirds,
    assign_ranks_and_labels,
    compare_openings,
    confidence_from_share,
    occupation_openings,
    replacement_rates,
    run_index,
)
from tests.fixtures.forecast import write_phase3_workspace


@pytest.fixture(scope="module")
def index_workspace(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("index")
    write_phase3_workspace(root, track_a_chosen="average")
    config = load_config(root / "config.yaml")
    run_forecast(
        config,
        config_path=root / "config.yaml",
        readme_path=root / "README.md",
    )
    run_index(load_config(root / "config.yaml"))
    return root


def test_growth_uses_percent_and_publishes_absolute_change(
    index_workspace: Path,
) -> None:
    processed = index_workspace / "data" / "processed"
    shortage = pd.read_parquet(processed / "shortage_track_a.parquet")
    outlook = pd.read_parquet(processed / "forecast_track_a.parquet")
    history = pd.read_parquet(processed / "track_a_shares.parquet")
    row = shortage[shortage["code"] == "OC11"].iloc[0]
    start = float(
        history[(history["code"] == "OC11") & (history["year"] == 2025)][
            "employed_thousands"
        ].iloc[0]
    )
    end = float(
        outlook[(outlook["code"] == "OC11") & (outlook["year"] == 2035)]["mid"].iloc[0]
    )
    assert float(row["growth_abs_thousands"]) == pytest.approx(end - start)
    assert float(row["growth_pct"]) == pytest.approx((end - start) / start)
    ranked = shortage.sort_values(["growth_pct", "code"])
    assert float(ranked.iloc[-1]["growth_rank"]) >= float(ranked.iloc[0]["growth_rank"])


def test_replacement_rate_does_not_divide_yearly_values_again(
    index_workspace: Path,
) -> None:
    config = load_config(index_workspace / "config.yaml")
    processed = index_workspace / "data" / "processed"
    occupations = pd.read_parquet(processed / "cedefop_occupations.parquet")
    replacement = pd.read_parquet(processed / "cedefop_replacement.parquet")
    rates = replacement_rates(occupations, replacement, ["OC11"], config)
    years = list(range(2025, 2036))
    emp = occupations[(occupations["code"] == "11") & (occupations["year"].isin(years))]
    rep = replacement[(replacement["code"] == "11") & (replacement["year"].isin(years))]
    expected = float(rep["replacement_thousands"].mean()) / float(
        emp["employed_thousands"].mean()
    )
    divided_again = expected / len(years)
    assert rates["OC11"] == pytest.approx(expected)
    assert rates["OC11"] != pytest.approx(divided_again)
    openings = occupation_openings(occupations, replacement, ["OC11"], config)
    start = float(emp[emp["year"] == 2025]["employed_thousands"].iloc[0])
    end = float(emp[emp["year"] == 2035]["employed_thousands"].iloc[0])
    assert openings["OC11"] == pytest.approx(
        (end - start) + float(rep["replacement_thousands"].sum())
    )


def test_ranks_stay_inside_each_track(index_workspace: Path) -> None:
    processed = index_workspace / "data" / "processed"
    track_a = pd.read_parquet(processed / "shortage_track_a.parquet")
    track_b = pd.read_parquet(processed / "shortage_track_b.parquet")
    assert "OC63" not in set(track_a["code"])
    assert "OC63" in set(track_b["code"])
    for table in (track_a, track_b):
        assert table["growth_rank"].between(0, 1).all()
        assert table["replacement_rank"].between(0, 1).all()
        available = table["imbalance_rank"].dropna()
        assert available.between(0, 1).all()


def test_two_component_minimum_and_label_thirds() -> None:
    rows = []
    for index, code in enumerate([f"OC{value}" for value in range(11, 50)][:39]):
        rows.append(
            {
                "code": code,
                "growth_pct": float(index),
                "replacement_rate": float(index),
                "imbalance": None if index == 0 else float(index),
            }
        )
    table = pd.DataFrame(rows)
    config = load_config(Path("config.yaml"))
    ranked = assign_ranks_and_labels(table, config)
    still_labeled = ranked[ranked["code"] == "OC11"]
    assert still_labeled.iloc[0]["label"] != "insufficient_data"
    only_one = table.copy()
    only_one.loc[only_one["code"] == "OC11", "replacement_rate"] = None
    only_one.loc[only_one["code"] == "OC11", "imbalance"] = None
    ranked_one = assign_ranks_and_labels(only_one, config)
    assert ranked_one[ranked_one["code"] == "OC11"].iloc[0]["label"] == (
        "insufficient_data"
    )
    labeled = assign_label_thirds(
        pd.DataFrame(
            {
                "code": [f"OC{value:02d}" for value in range(11, 50)],
                "index": list(range(39)),
                "label": [""] * 39,
            }
        )
    )
    counts = labeled["label"].value_counts()
    assert int(counts["low"]) == 13
    assert int(counts["medium"]) == 13
    assert int(counts["high"]) == 13
    track_b = assign_label_thirds(
        pd.DataFrame(
            {
                "code": [f"OC{value:02d}" for value in range(11, 51)],
                "index": list(range(40)),
                "label": [""] * 40,
            }
        )
    )
    counts_b = track_b["label"].value_counts()
    assert int(counts_b["low"]) == 13
    assert int(counts_b["medium"]) == 14
    assert int(counts_b["high"]) == 13


def test_forced_low_and_missing_clssi(index_workspace: Path) -> None:
    processed = index_workspace / "data" / "processed"
    track_a = pd.read_parquet(processed / "shortage_track_a.parquet")
    track_b = pd.read_parquet(processed / "shortage_track_b.parquet")
    oc63 = track_b[track_b["code"] == "OC63"].iloc[0]
    assert bool(oc63["forced_low"]) is True
    assert oc63["confidence"] == "low"
    assert pd.isna(oc63["imbalance"])
    oc62 = track_a[track_a["code"] == "OC62"].iloc[0]
    assert bool(oc62["forced_low"]) is True
    assert oc62["confidence"] == "low"


def test_missing_survey_list_is_recorded(index_workspace: Path) -> None:
    notes = (index_workspace / "data" / "processed" / "sanity_checks.md").read_text(
        encoding="utf-8"
    )
    assert "survey list is missing" in notes
    assert "not independent validation" in notes
    assert "five largest" in notes.lower()
    assert "Hand-review rule" in notes
    assert "Openings comparison" in notes


def test_missing_openings_workbook_stops(tmp_path: Path) -> None:
    write_phase3_workspace(tmp_path, track_a_chosen="average", include_openings=False)
    config = load_config(tmp_path / "config.yaml")
    run_forecast(
        config,
        config_path=tmp_path / "config.yaml",
        readme_path=tmp_path / "README.md",
    )
    with pytest.raises(PipelineError, match="Job_openings_occupation.xlsx"):
        run_index(load_config(tmp_path / "config.yaml"))


def test_repeat_index_is_identical(index_workspace: Path) -> None:
    processed = index_workspace / "data" / "processed"
    first_a = pd.read_parquet(processed / "shortage_track_a.parquet")
    first_b = pd.read_parquet(processed / "shortage_track_b.parquet")
    run_index(load_config(index_workspace / "config.yaml"))
    pd.testing.assert_frame_equal(
        first_a, pd.read_parquet(processed / "shortage_track_a.parquet")
    )
    pd.testing.assert_frame_equal(
        first_b, pd.read_parquet(processed / "shortage_track_b.parquet")
    )


def test_missing_forecast_stops(tmp_path: Path) -> None:
    write_phase3_workspace(tmp_path, track_a_chosen="average")
    with pytest.raises(PipelineError, match="Track A forecast"):
        run_index(load_config(tmp_path / "config.yaml"))


def test_confidence_thresholds() -> None:
    assert confidence_from_share(0.80, 0.80, 0.60) == "high"
    assert confidence_from_share(0.79, 0.80, 0.60) == "medium"
    assert confidence_from_share(0.60, 0.80, 0.60) == "medium"
    assert confidence_from_share(0.59, 0.80, 0.60) == "low"


def test_openings_comparison_flags_material_mismatch() -> None:
    rows = []
    for major in range(1, 10):
        rows.append(
            {
                "code": f"OC{major}1",
                "openings_thousands": 10.0,
            }
        )
    results = {TRACK_B: pd.DataFrame(rows)}
    published = {str(major): 10.0 for major in range(1, 10)}
    published["1"] = 5.0
    compared = compare_openings(results, published, 0.10)
    major_one = next(row for row in compared if row["major_group"] == "1")
    major_two = next(row for row in compared if row["major_group"] == "2")
    assert major_one["material"] is True
    assert float(major_one["relative_difference"]) == pytest.approx(1.0)
    assert major_two["material"] is False


def test_unreadable_survey_list_stops_only_the_comparison(tmp_path: Path) -> None:
    write_phase3_workspace(tmp_path, track_a_chosen="average")
    config = load_config(tmp_path / "config.yaml")
    run_forecast(
        config,
        config_path=tmp_path / "config.yaml",
        readme_path=tmp_path / "README.md",
    )
    survey_path = tmp_path / "data" / "reference" / "ea_employer_survey_2026.csv"
    survey_path.mkdir()
    run_index(load_config(tmp_path / "config.yaml"))
    notes = (tmp_path / "data" / "processed" / "sanity_checks.md").read_text(
        encoding="utf-8"
    )
    assert "unreadable" in notes.lower()
    assert (tmp_path / "data" / "processed" / "shortage_track_a.parquet").exists()
    assert "employment levels stay separate" in notes


def test_unpublished_imbalance_is_recorded_and_index_continues(
    tmp_path: Path,
) -> None:
    write_phase3_workspace(tmp_path, track_a_chosen="average")
    config = load_config(tmp_path / "config.yaml")
    run_forecast(
        config,
        config_path=tmp_path / "config.yaml",
        readme_path=tmp_path / "README.md",
    )
    clssi_path = tmp_path / "data" / "processed" / "cedefop_clssi.parquet"
    clssi = pd.read_parquet(clssi_path).drop(columns=["lsi3"])
    clssi.to_parquet(clssi_path, index=False)
    run_index(load_config(tmp_path / "config.yaml"))
    shortage = pd.read_parquet(
        tmp_path / "data" / "processed" / "shortage_track_a.parquet"
    )
    notes = (tmp_path / "data" / "processed" / "sanity_checks.md").read_text(
        encoding="utf-8"
    )
    assert shortage["imbalance"].isna().all()
    assert shortage["label"].isin(["low", "medium", "high"]).all()
    assert "imbalance was unavailable" in notes.lower()
    assert "not published separately" in notes.lower()


def test_missing_occupation_reference_stops_index(tmp_path: Path) -> None:
    write_phase3_workspace(tmp_path, track_a_chosen="average")
    config = load_config(tmp_path / "config.yaml")
    run_forecast(
        config,
        config_path=tmp_path / "config.yaml",
        readme_path=tmp_path / "README.md",
    )
    (tmp_path / "data" / "reference" / "occupations.csv").unlink()
    with pytest.raises(PipelineError, match="occupations.csv"):
        run_index(load_config(tmp_path / "config.yaml"))
    assert not (tmp_path / "data" / "processed" / "shortage_track_a.parquet").exists()


def test_unreadable_occupation_reference_stops_index(tmp_path: Path) -> None:
    write_phase3_workspace(tmp_path, track_a_chosen="average")
    config = load_config(tmp_path / "config.yaml")
    run_forecast(
        config,
        config_path=tmp_path / "config.yaml",
        readme_path=tmp_path / "README.md",
    )
    reference = tmp_path / "data" / "reference" / "occupations.csv"
    reference.unlink()
    reference.mkdir()
    with pytest.raises(PipelineError, match="occupations.csv"):
        run_index(load_config(tmp_path / "config.yaml"))
    assert not (tmp_path / "data" / "processed" / "shortage_track_a.parquet").exists()


def test_confidence_reweight_uses_configured_min_components(tmp_path: Path) -> None:
    write_phase3_workspace(tmp_path, track_a_chosen="average")
    config_path = tmp_path / "config.yaml"
    config_path.write_text(
        config_path.read_text(encoding="utf-8").replace(
            "min_components: 2", "min_components: 3"
        ),
        encoding="utf-8",
    )
    config = load_config(config_path)
    table = pd.DataFrame(
        {
            "code": ["OC11", "OC12"],
            "growth_rank": [0.0, 1.0],
            "replacement_rank": [0.2, 0.8],
            "imbalance_rank": [None, 0.5],
            "index": [0.1, 0.9],
            "label": ["low", "high"],
        }
    )
    reweighted = _reweight(table, np.random.default_rng(0), config)
    assert reweighted.loc[reweighted["code"] == "OC11", "label"].iloc[0] == (
        "insufficient_data"
    )
