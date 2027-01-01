"""Tests for Track A/B share histories and the four share models."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from lmf.errors import PipelineError
from lmf.models import (
    TRACK_A,
    TRACK_B,
    build_track_a_shares,
    build_track_b_employment,
    build_track_b_shares,
    fit_forecast,
    write_track_tables,
)
from tests.fixtures.employment import OCCUPATION_CODES, write_employment_parquet

TOLERANCE = 1.0e-9
DAMPED_PHI = 0.9
MODELS = ("naive", "linear_trend", "damped_trend", "average")


def _load_fixture(tmp_path: Path, **kwargs: object) -> tuple[Path, pd.DataFrame]:
    path = tmp_path / "employment.parquet"
    table = write_employment_parquet(path, **kwargs)
    return path, table


def test_track_a_excludes_oc63_and_shares_sum_to_one(tmp_path: Path) -> None:
    _path, employment = _load_fixture(tmp_path)
    shares = build_track_a_shares(employment, OCCUPATION_CODES, TOLERANCE)
    assert "OC63" not in set(shares["code"])
    assert set(shares["year"]) == set(range(2011, 2026))
    for year, group in shares.groupby("year"):
        assert len(group) == 39
        assert abs(float(group["share"].sum()) - 1.0) <= TOLERANCE
        published = employment[
            (employment["year"] == year) & (employment["code"] != "TOTAL")
        ]
        track_a = published[published["code"] != "OC63"]
        total = float(track_a["employed_thousands"].sum())
        for row in group.itertuples(index=False):
            expected = float(
                track_a.loc[track_a["code"] == row.code, "employed_thousands"].iloc[0]
            )
            assert row.employed_thousands == expected
            assert abs(row.share - expected / total) <= TOLERANCE


def test_track_b_labeled_fill_names_published_source_year(tmp_path: Path) -> None:
    _path, employment = _load_fixture(tmp_path)
    filled = build_track_b_employment(employment, OCCUPATION_CODES)
    shares = build_track_b_shares(filled, TOLERANCE)
    oc63 = filled[filled["code"] == "OC63"].set_index("year")
    assert bool(oc63.loc[2013, "filled"]) is False
    assert oc63.loc[2013, "employed_thousands"] == 3.8
    assert bool(oc63.loc[2014, "filled"]) is True
    assert oc63.loc[2014, "employed_thousands"] == 3.8
    assert int(oc63.loc[2014, "filled_from_year"]) == 2013
    assert bool(oc63.loc[2015, "filled"]) is True
    assert oc63.loc[2015, "employed_thousands"] == 3.8
    assert int(oc63.loc[2015, "filled_from_year"]) == 2013
    assert int(oc63.loc[2017, "filled_from_year"]) == 2016
    assert oc63.loc[2017, "employed_thousands"] == 3.3
    assert int(oc63.loc[2019, "filled_from_year"]) == 2018
    assert oc63.loc[2025, "employed_thousands"] == 2.7
    non_oc63 = filled[filled["code"] != "OC63"]
    assert not bool(non_oc63["filled"].any())
    for _year, group in shares.groupby("year"):
        assert len(group) == 40
        assert abs(float(group["share"].sum()) - 1.0) <= TOLERANCE


def test_official_table_keeps_missing_oc63_empty(tmp_path: Path) -> None:
    path, employment = _load_fixture(tmp_path)
    before = path.read_bytes()
    write_track_tables(
        employment_path=path,
        processed_dir=tmp_path,
        occupation_codes=OCCUPATION_CODES,
        share_sum_tolerance=TOLERANCE,
    )
    after = pd.read_parquet(path)
    assert path.read_bytes() == before
    missing = after[
        (after["code"] == "OC63") & (after["year"].isin([2014, 2015, 2017]))
    ]
    assert missing["employed_thousands"].isna().all()
    original_missing = employment[
        (employment["code"] == "OC63") & employment["employed_thousands"].isna()
    ]
    assert set(original_missing["year"]) == set(
        after.loc[
            (after["code"] == "OC63") & after["employed_thousands"].isna(), "year"
        ]
    )
    assert (tmp_path / "track_a_shares.parquet").exists()
    assert (tmp_path / "track_b_employment.parquet").exists()
    assert (tmp_path / "track_b_shares.parquet").exists()


def test_first_year_track_b_fill_failure_stops(tmp_path: Path) -> None:
    _path, employment = _load_fixture(tmp_path, first_year_missing_oc63=True)
    with pytest.raises(PipelineError, match="OC63") as exc:
        build_track_b_employment(employment, OCCUPATION_CODES)
    message = str(exc.value)
    assert "2011" in message
    assert "previous" in message.lower() or "copy" in message.lower()


def test_track_a_missing_group_stops(tmp_path: Path) -> None:
    _path, employment = _load_fixture(tmp_path)
    employment.loc[
        (employment["code"] == "OC11") & (employment["year"] == 2012),
        "employed_thousands",
    ] = pd.NA
    with pytest.raises(PipelineError, match="OC11") as exc:
        build_track_a_shares(employment, OCCUPATION_CODES, TOLERANCE)
    assert "2012" in str(exc.value)
    assert TRACK_A in str(exc.value) or "Track A" in str(exc.value)


@pytest.mark.parametrize("model_name", MODELS)
@pytest.mark.parametrize("track", (TRACK_A, TRACK_B))
def test_models_return_positive_shares_that_sum_to_one(
    tmp_path: Path, model_name: str, track: str
) -> None:
    _path, employment = _load_fixture(tmp_path)
    if track == TRACK_A:
        history = build_track_a_shares(employment, OCCUPATION_CODES, TOLERANCE)
        expected = 39
    else:
        filled = build_track_b_employment(employment, OCCUPATION_CODES)
        history = build_track_b_shares(filled, TOLERANCE)
        expected = 40
    forecast = fit_forecast(
        model_name,
        history,
        horizon=3,
        damped_phi=DAMPED_PHI,
        share_sum_tolerance=TOLERANCE,
        track=track,
    )
    assert len(forecast) == expected
    assert (forecast["share"] > 0).all()
    assert abs(float(forecast["share"].sum()) - 1.0) <= TOLERANCE


def test_naive_forecast_repeats_last_observed_share(tmp_path: Path) -> None:
    _path, employment = _load_fixture(tmp_path)
    history = build_track_a_shares(employment, OCCUPATION_CODES, TOLERANCE)
    last_year = int(history["year"].max())
    last = history[history["year"] == last_year].set_index("code")["share"]
    forecast = fit_forecast(
        "naive",
        history,
        horizon=2,
        damped_phi=DAMPED_PHI,
        share_sum_tolerance=TOLERANCE,
        track=TRACK_A,
    ).set_index("code")["share"]
    for code, share in last.items():
        assert abs(float(forecast.loc[code]) - float(share)) <= TOLERANCE


def test_repeated_forecasts_are_identical(tmp_path: Path) -> None:
    _path, employment = _load_fixture(tmp_path)
    history = build_track_a_shares(employment, OCCUPATION_CODES, TOLERANCE)
    first = fit_forecast(
        "damped_trend",
        history,
        horizon=4,
        damped_phi=DAMPED_PHI,
        share_sum_tolerance=TOLERANCE,
        track=TRACK_A,
    )
    second = fit_forecast(
        "damped_trend",
        history,
        horizon=4,
        damped_phi=DAMPED_PHI,
        share_sum_tolerance=TOLERANCE,
        track=TRACK_A,
    )
    pd.testing.assert_frame_equal(first, second)


def test_zero_share_stops_log_model(tmp_path: Path) -> None:
    _path, employment = _load_fixture(
        tmp_path, zero_share_code="11", zero_share_year=2014
    )
    history = build_track_a_shares(employment, OCCUPATION_CODES, TOLERANCE)
    with pytest.raises(PipelineError, match="OC11") as exc:
        fit_forecast(
            "linear_trend",
            history,
            horizon=1,
            damped_phi=DAMPED_PHI,
            share_sum_tolerance=TOLERANCE,
            track=TRACK_A,
        )
    message = str(exc.value)
    assert "2014" in message
    assert TRACK_A in message or "Track A" in message


def test_negative_share_stops_log_model(tmp_path: Path) -> None:
    _path, employment = _load_fixture(tmp_path)
    history = build_track_a_shares(employment, OCCUPATION_CODES, TOLERANCE)
    history.loc[
        (history["code"] == "OC12") & (history["year"] == 2013), "share"
    ] = -0.01
    with pytest.raises(PipelineError, match="OC12") as exc:
        fit_forecast(
            "damped_trend",
            history,
            horizon=1,
            damped_phi=DAMPED_PHI,
            share_sum_tolerance=TOLERANCE,
            track=TRACK_A,
        )
    assert "2013" in str(exc.value)


def test_average_is_mean_of_three_forecasts_then_rescaled(tmp_path: Path) -> None:
    _path, employment = _load_fixture(tmp_path)
    history = build_track_a_shares(employment, OCCUPATION_CODES, TOLERANCE)
    naive = fit_forecast(
        "naive",
        history,
        horizon=2,
        damped_phi=DAMPED_PHI,
        share_sum_tolerance=TOLERANCE,
        track=TRACK_A,
    ).set_index("code")["share"]
    linear = fit_forecast(
        "linear_trend",
        history,
        horizon=2,
        damped_phi=DAMPED_PHI,
        share_sum_tolerance=TOLERANCE,
        track=TRACK_A,
    ).set_index("code")["share"]
    damped = fit_forecast(
        "damped_trend",
        history,
        horizon=2,
        damped_phi=DAMPED_PHI,
        share_sum_tolerance=TOLERANCE,
        track=TRACK_A,
    ).set_index("code")["share"]
    average = fit_forecast(
        "average",
        history,
        horizon=2,
        damped_phi=DAMPED_PHI,
        share_sum_tolerance=TOLERANCE,
        track=TRACK_A,
    ).set_index("code")["share"]
    raw = (naive + linear + damped) / 3.0
    rescaled = raw / float(raw.sum())
    for code in average.index:
        assert abs(float(average.loc[code]) - float(rescaled.loc[code])) <= 1.0e-8
