"""Synthetic official-employment tables for track and backtest tests."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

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
DEFAULT_YEARS = tuple(range(2011, 2026))
DEFAULT_MISSING_OC63_YEARS = (
    2014,
    2015,
    2017,
    2019,
    2020,
    2021,
    2022,
    2023,
    2024,
    2025,
)
PUBLISHED_OC63 = {
    2011: 8.1,
    2012: 7.3,
    2013: 3.8,
    2016: 3.3,
    2018: 2.7,
}


def eurostat_code(code: str) -> str:
    """Return the Eurostat occupation code used in processed tables."""
    return code if code.startswith("OC") or code == "TOTAL" else f"OC{code}"


def occupation_employment(code: str, year: int) -> float:
    """Return a deterministic positive employment value for one group-year."""
    index = OCCUPATION_CODES.index(code)
    return 12.0 + index * 0.4 + (year - 2011) * (0.15 + index * 0.01)


def build_employment_table(
    *,
    years: tuple[int, ...] = DEFAULT_YEARS,
    missing_oc63_years: tuple[int, ...] = DEFAULT_MISSING_OC63_YEARS,
    first_year_missing_oc63: bool = False,
    zero_share_code: str | None = None,
    zero_share_year: int | None = None,
) -> pd.DataFrame:
    """Build a synthetic official employment table with nullable OC63 cells."""
    rows: list[dict[str, object]] = []
    missing = set(missing_oc63_years)
    if first_year_missing_oc63:
        missing.add(years[0])
    for year in years:
        published_total = 0.0
        year_rows: list[dict[str, object]] = []
        for code in OCCUPATION_CODES:
            eurostat = eurostat_code(code)
            if code == "63":
                if year in missing:
                    employed: float | None = None
                else:
                    employed = float(PUBLISHED_OC63.get(year, 3.0))
            else:
                employed = occupation_employment(code, year)
            if (
                zero_share_code is not None
                and zero_share_year == year
                and code == zero_share_code
            ):
                employed = 0.0
            if employed is not None:
                published_total += employed
            year_rows.append(
                {
                    "code": eurostat,
                    "year": year,
                    "employed_thousands": employed,
                    "flag_break": year in {2011, 2019, 2021, 2024},
                    "flag_unreliable": False,
                }
            )
        rows.append(
            {
                "code": "TOTAL",
                "year": year,
                "employed_thousands": published_total + 5.0,
                "flag_break": year in {2011, 2019, 2021, 2024},
                "flag_unreliable": False,
            }
        )
        rows.extend(year_rows)
    table = pd.DataFrame(rows)
    return table.sort_values(["code", "year"]).reset_index(drop=True)


def write_employment_parquet(
    path: Path,
    *,
    years: tuple[int, ...] = DEFAULT_YEARS,
    missing_oc63_years: tuple[int, ...] = DEFAULT_MISSING_OC63_YEARS,
    first_year_missing_oc63: bool = False,
    zero_share_code: str | None = None,
    zero_share_year: int | None = None,
) -> pd.DataFrame:
    """Write a synthetic employment.parquet and return the table."""
    table = build_employment_table(
        years=years,
        missing_oc63_years=missing_oc63_years,
        first_year_missing_oc63=first_year_missing_oc63,
        zero_share_code=zero_share_code,
        zero_share_year=zero_share_year,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    table.to_parquet(path, index=False)
    return table
