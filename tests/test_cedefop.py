"""Tests for Cedefop extract, CLSSI extract, and privacy rules."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pandas as pd
import pytest
from openpyxl import Workbook

from lmf.config import load_config
from lmf.errors import PipelineError
from lmf.sources.cedefop import extract_cedefop, extract_clssi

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
YEARS = (2023, 2024)
REPO_ROOT = Path(__file__).resolve().parents[1]
PRIVATE_DIR = REPO_ROOT / "data" / "raw" / "cedefop"


def _persons(code: str, year: int) -> int:
    if code == "96" and year == 2023:
        return 5000
    return 20000 + int(code) + year


def _write_info(workbook: Workbook, last_historical: object) -> None:
    sheet = workbook.active
    sheet.title = "Info_sheet"
    sheet["A3"] = "Last historical:"
    sheet["B3"] = last_historical


def _write_occupation_workbook(path: Path, value_fn) -> None:
    workbook = Workbook()
    _write_info(workbook, "2023")
    data = workbook.create_sheet("Data")
    data.append(["Country", "Occupation", "isco_2d_code", *YEARS])
    total = {year: 0 for year in YEARS}
    for code in OCCUPATION_CODES:
        values = [value_fn(code, year) for year in YEARS]
        for year, value in zip(YEARS, values, strict=True):
            total[year] += value
        data.append(["Bulgaria", f"Group {code}", code, *values])
        data.append(["Austria", f"Group {code}", code, 1, 1])
    data.append(["Bulgaria", "Total", "Total", total[2023], total[2024]])
    workbook.save(path)


def _write_total_workbook(path: Path) -> None:
    workbook = Workbook()
    _write_info(workbook, 2023)
    data = workbook.create_sheet("Data")
    data.append(["Country", *YEARS])
    totals = [
        sum(_persons(code, year) for code in OCCUPATION_CODES) for year in YEARS
    ]
    data.append(["Bulgaria", *totals])
    workbook.save(path)


def _write_qualification_workbook(path: Path) -> None:
    workbook = Workbook()
    _write_info(workbook, "National accounts: 2023")
    data = workbook.create_sheet("Data")
    data.append(["Country", "Occupation", "isco_2d_code", "Qualification", *YEARS])
    labels = ("1 Low", "2 Medium_general", "3 Medium_vocational", "4 High", "Total")
    for code in OCCUPATION_CODES:
        for label in labels:
            values = []
            for year in YEARS:
                persons = _persons(code, year)
                values.append(persons if label == "Total" else persons // 4)
            data.append(["Bulgaria", f"Group {code}", code, label, *values])
    workbook.save(path)


def write_cedefop_fixtures(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    _write_occupation_workbook(
        directory / "Employment_occupation_detail.xlsx", _persons
    )
    _write_occupation_workbook(
        directory / "Replacement_demand_occupation_detail.xlsx",
        lambda code, year: 1000 + int(code) + year,
    )
    _write_total_workbook(directory / "Employment_total.xlsx")
    _write_qualification_workbook(
        directory / "Employment_occupation_detail_qualification.xlsx"
    )
    return directory


def write_clssi_fixture(path: Path) -> Path:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "BG"
    sheet.append(
        [
            "Main Occupation Group",
            "Occupation Group (2 digit)",
            "Labour Shortage Index",
            "LSI (Comp.)",
            "LSI1",
            "LSI2",
            "LSI3",
        ]
    )
    sheet.append(
        [
            "High-skilled non-manual occupations",
            "Chief executives, senior officials and legislators",
            3,
            "2-3-4",
            2,
            3,
            4,
        ]
    )
    sheet.append(
        [
            "High-skilled non-manual occupations",
            "Administrative and commercial managers",
            2,
            "2-2-2",
            2,
            2,
            2,
        ]
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(path)
    return path


def test_cedefop_converts_persons_to_thousands(tmp_path: Path) -> None:
    source = write_cedefop_fixtures(tmp_path / "cedefop")
    extract = extract_cedefop(
        cedefop_dir=source,
        occupation_codes=OCCUPATION_CODES,
        country="Bulgaria",
        small_persons=10000,
        sum_tolerance_thousands=1.0,
    )
    row = extract.occupations[
        (extract.occupations["code"] == "11") & (extract.occupations["year"] == 2023)
    ].iloc[0]
    assert row["employed_thousands"] == pytest.approx(_persons("11", 2023) / 1000)
    assert bool(row["is_forecast"]) is False
    forecast = extract.occupations[
        (extract.occupations["code"] == "11") & (extract.occupations["year"] == 2024)
    ].iloc[0]
    assert bool(forecast["is_forecast"]) is True


def test_cedefop_small_cell_flag(tmp_path: Path) -> None:
    source = write_cedefop_fixtures(tmp_path / "cedefop")
    extract = extract_cedefop(
        cedefop_dir=source,
        occupation_codes=OCCUPATION_CODES,
        country="Bulgaria",
        small_persons=10000,
        sum_tolerance_thousands=1.0,
    )
    small = extract.occupations[
        (extract.occupations["code"] == "96") & (extract.occupations["year"] == 2023)
    ].iloc[0]
    assert bool(small["flag_small"]) is True
    large = extract.occupations[
        (extract.occupations["code"] == "11") & (extract.occupations["year"] == 2023)
    ].iloc[0]
    assert bool(large["flag_small"]) is False


def test_replacement_is_yearly(tmp_path: Path) -> None:
    source = write_cedefop_fixtures(tmp_path / "cedefop")
    extract = extract_cedefop(
        cedefop_dir=source,
        occupation_codes=OCCUPATION_CODES,
        country="Bulgaria",
        small_persons=10000,
        sum_tolerance_thousands=1.0,
    )
    row = extract.replacement.iloc[0]
    assert int(row["period_start"]) == int(row["year"])
    assert int(row["period_end"]) == int(row["year"])
    assert set(extract.occupations["code"]) == set(OCCUPATION_CODES)
    assert "Total" not in set(extract.occupations["code"])


def test_sum_to_total_within_tolerance(tmp_path: Path) -> None:
    source = write_cedefop_fixtures(tmp_path / "cedefop")
    extract = extract_cedefop(
        cedefop_dir=source,
        occupation_codes=OCCUPATION_CODES,
        country="Bulgaria",
        small_persons=10000,
        sum_tolerance_thousands=1.0,
    )
    for year, group in extract.occupations.groupby("year"):
        total = extract.total[extract.total["year"] == year].iloc[0][
            "employed_thousands"
        ]
        assert group["employed_thousands"].sum() == pytest.approx(total, abs=1.0)


def test_sum_outside_tolerance_stops(tmp_path: Path) -> None:
    source = write_cedefop_fixtures(tmp_path / "cedefop")
    total_path = source / "Employment_total.xlsx"
    workbook_total = 1.0
    from openpyxl import load_workbook

    workbook = load_workbook(total_path)
    sheet = workbook["Data"]
    sheet["B2"] = workbook_total
    workbook.save(total_path)
    with pytest.raises(PipelineError, match="tolerance"):
        extract_cedefop(
            cedefop_dir=source,
            occupation_codes=OCCUPATION_CODES,
            country="Bulgaria",
            small_persons=10000,
            sum_tolerance_thousands=1.0,
        )


def test_missing_cedefop_file_stops(tmp_path: Path) -> None:
    source = write_cedefop_fixtures(tmp_path / "cedefop")
    (source / "Employment_total.xlsx").unlink()
    with pytest.raises(PipelineError, match="Employment_total.xlsx"):
        extract_cedefop(
            cedefop_dir=source,
            occupation_codes=OCCUPATION_CODES,
            country="Bulgaria",
            small_persons=10000,
            sum_tolerance_thousands=1.0,
        )


def test_education_keeps_four_levels(tmp_path: Path) -> None:
    source = write_cedefop_fixtures(tmp_path / "cedefop")
    extract = extract_cedefop(
        cedefop_dir=source,
        occupation_codes=OCCUPATION_CODES,
        country="Bulgaria",
        small_persons=10000,
        sum_tolerance_thousands=1.0,
    )
    assert set(extract.education["qualification"]) == {
        "low",
        "medium_general",
        "medium_vocational",
        "high",
    }


def test_clssi_extract_maps_published_groups(tmp_path: Path) -> None:
    path = write_clssi_fixture(tmp_path / "clssi.xlsx")
    table, missing = extract_clssi(path, OCCUPATION_CODES)
    assert set(table["code"]) == {"11", "12"}
    assert "63" not in set(table["code"])
    assert "95" not in set(table["code"])
    assert "63" in missing
    assert "95" in missing
    first = table[table["code"] == "11"].iloc[0]
    assert first["lsi"] == 3
    assert first["lsi1"] == 2
    assert first["lsi3"] == 4
    assert first["lsi_components"] == "2-3-4"


def test_clssi_missing_sheet_stops(tmp_path: Path) -> None:
    workbook = Workbook()
    workbook.active.title = "AT"
    path = tmp_path / "clssi.xlsx"
    workbook.save(path)
    with pytest.raises(PipelineError, match="BG"):
        extract_clssi(path, OCCUPATION_CODES)


@pytest.mark.parametrize(
    "relative",
    [
        "data/raw/cedefop/Employment_occupation_detail.xlsx",
        "data/raw/clssi/2026_cedefop_labour_skills_shortage_index_clssi_dataset.xlsx",
    ],
)
def test_raw_private_files_are_ignored(relative: str) -> None:
    result = subprocess.run(
        ["git", "check-ignore", "-q", relative],
        cwd=REPO_ROOT,
        check=False,
    )
    assert result.returncode == 0


@pytest.mark.skipif(
    not (PRIVATE_DIR / "Employment_occupation_detail.xlsx").exists(),
    reason="Private Cedefop files are not present",
)
def test_private_cedefop_integration() -> None:
    config = load_config(REPO_ROOT / "config.yaml")
    extract = extract_cedefop(
        cedefop_dir=PRIVATE_DIR,
        occupation_codes=OCCUPATION_CODES,
        country="Bulgaria",
        small_persons=config.pipeline.cedefop_small_persons,
        sum_tolerance_thousands=config.pipeline.cedefop_sum_tolerance_thousands,
    )
    assert set(extract.occupations["code"]) == set(OCCUPATION_CODES)
    assert set(extract.replacement["code"]) == set(OCCUPATION_CODES)
    for year, group in extract.occupations.groupby("year"):
        total = extract.total[extract.total["year"] == year].iloc[0][
            "employed_thousands"
        ]
        assert (
            abs(group["employed_thousands"].sum() - total)
            <= config.pipeline.cedefop_sum_tolerance_thousands
        )
    assert extract.occupations["employed_thousands"].notna().all()
    # Derived tables only; this assertion does not print source values.
    assert isinstance(extract.occupations, pd.DataFrame)
