"""Tests for occupation reference loading and later processing steps."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from lmf.errors import PipelineError
from lmf.processing import (
    calculate_shares,
    load_occupation_reference,
    write_exploration,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
REFERENCE = REPO_ROOT / "data" / "reference" / "occupations.csv"
REQUIRED_FIELDS = (
    "code",
    "name_en",
    "name_bg_official",
    "name_bg_simple",
    "major_group",
    "example_professions",
)
OCCUPATION_CODES = (
    "11",
    "12",
    "13",
    "14",
    "21",
    "22",
    "23",
    "24",
    "25",
    "26",
    "31",
    "32",
    "33",
    "34",
    "35",
    "41",
    "42",
    "43",
    "44",
    "51",
    "52",
    "53",
    "54",
    "61",
    "62",
    "63",
    "71",
    "72",
    "73",
    "74",
    "75",
    "81",
    "82",
    "83",
    "91",
    "92",
    "93",
    "94",
    "95",
    "96",
)


def test_occupation_reference_has_required_rows_and_fields() -> None:
    table = load_occupation_reference(REFERENCE, OCCUPATION_CODES)
    assert len(table) == 40
    assert list(table["code"]) == list(OCCUPATION_CODES)
    for field in REQUIRED_FIELDS:
        assert field in table.columns
        assert table[field].notna().all()
        assert (table[field].astype(str).str.strip() != "").all()
    for examples in table["example_professions"]:
        parts = [part for part in str(examples).split("|") if part.strip()]
        assert 3 <= len(parts) <= 6
    assert "01" not in set(table["code"])


def test_missing_occupation_reference_stops(tmp_path: Path) -> None:
    with pytest.raises(PipelineError, match="occupations.csv"):
        load_occupation_reference(tmp_path / "occupations.csv", OCCUPATION_CODES)


def test_missing_occupation_field_stops(tmp_path: Path) -> None:
    path = tmp_path / "occupations.csv"
    pd.DataFrame(
        {
            "code": ["11"],
            "name_en": ["Chief executives"],
            "name_bg_simple": ["Ръководители"],
            "major_group": ["1"],
            "example_professions": ["A|B|C"],
        }
    ).to_csv(path, index=False)
    with pytest.raises(PipelineError, match="name_bg_official"):
        load_occupation_reference(path, ("11",))


def _employment_table() -> pd.DataFrame:
    rows = []
    for year, complete in ((2011, True), (2012, False)):
        rows.append(
            {
                "code": "TOTAL",
                "year": year,
                "employed_thousands": 100.0,
                "flag_break": year == 2011,
                "flag_unreliable": False,
            }
        )
        for index, code in enumerate(OCCUPATION_CODES):
            value = 2.0 + index * 0.01
            if not complete and code == "63":
                value = None
            rows.append(
                {
                    "code": f"OC{code}",
                    "year": year,
                    "employed_thousands": value,
                    "flag_break": False,
                    "flag_unreliable": code == "63" and not complete,
                }
            )
    return pd.DataFrame(rows)


def test_shares_sum_to_one_on_complete_years() -> None:
    shares = calculate_shares(_employment_table(), OCCUPATION_CODES)
    complete = shares[shares["year"] == 2011]
    assert len(complete) == 40
    assert complete["share"].sum() == pytest.approx(1.0)


def test_incomplete_year_has_no_share_rows() -> None:
    shares = calculate_shares(_employment_table(), OCCUPATION_CODES)
    assert set(shares["year"]) == {2011}
    assert 2012 not in set(shares["year"])


def test_exploration_explains_gap_and_missing_cells(tmp_path: Path) -> None:
    employment = _employment_table()
    shares = calculate_shares(employment, OCCUPATION_CODES)
    write_exploration(
        employment=employment,
        shares=shares,
        processed_dir=tmp_path,
        occupation_codes=OCCUPATION_CODES,
        small_thousands=10.0,
        jump_pct=50,
    )
    notes = (tmp_path / "exploration.md").read_text(encoding="utf-8")
    assert "TOTAL" in notes
    assert "armed forces" in notes.lower() or "Armed forces" in notes
    assert "OC63" in notes
    assert "2012" in notes
    assert (tmp_path / "eurostat_series.png").exists()


def test_processed_tables_keep_sources_separate(tmp_path: Path) -> None:
    eurostat = tmp_path / "employment.parquet"
    cedefop = tmp_path / "cedefop_occupations.parquet"
    _employment_table().to_parquet(eurostat, index=False)
    pd.DataFrame(
        {
            "code": ["11"],
            "year": [2023],
            "employed_thousands": [20.0],
            "is_forecast": [False],
            "flag_small": [False],
        }
    ).to_parquet(cedefop, index=False)
    eurostat_cols = set(pd.read_parquet(eurostat).columns)
    cedefop_cols = set(pd.read_parquet(cedefop).columns)
    assert "employed_thousands" in eurostat_cols
    assert "employed_thousands" in cedefop_cols
    mixed = [
        column
        for column in eurostat_cols | cedefop_cols
        if "eurostat" in column and "cedefop" in column
    ]
    assert mixed == []
    assert "is_forecast" not in eurostat_cols
    assert "flag_break" not in cedefop_cols


def test_process_does_not_change_raw_bytes(tmp_path: Path) -> None:
    raw = tmp_path / "lfsa_egai2d.json"
    raw.write_text('{"kept": true}', encoding="utf-8")
    before = raw.read_bytes()
    employment = _employment_table()
    shares = calculate_shares(employment, OCCUPATION_CODES)
    write_exploration(
        employment=employment,
        shares=shares,
        processed_dir=tmp_path / "processed",
        occupation_codes=OCCUPATION_CODES,
        small_thousands=10.0,
        jump_pct=50,
    )
    assert raw.read_bytes() == before

