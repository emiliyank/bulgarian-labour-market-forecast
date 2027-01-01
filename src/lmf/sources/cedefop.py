"""Cedefop private-file extract and public CLSSI extract."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
from openpyxl import load_workbook

from lmf.errors import PipelineError
from lmf.sources.download import DownloadSidecar, download_public_file

REQUIRED_CEDEFOP_FILES = (
    "Employment_occupation_detail.xlsx",
    "Replacement_demand_occupation_detail.xlsx",
    "Employment_total.xlsx",
    "Employment_occupation_detail_qualification.xlsx",
)
QUALIFICATION_MAP = {
    "1 Low": "low",
    "2 Medium_general": "medium_general",
    "3 Medium_vocational": "medium_vocational",
    "4 High": "high",
}
CLSSI_NAME_TO_CODE = {
    "Chief executives, senior officials and legislators": "11",
    "Administrative and commercial managers": "12",
    "Production and specialised services managers": "13",
    "Hospitality, retail and other services managers": "14",
    "Science and engineering professionals": "21",
    "Health professionals": "22",
    "Teaching professionals": "23",
    "Business and administration professionals": "24",
    "Information and communications technology professionals": "25",
    "Legal, social and cultural professionals": "26",
    "Science and engineering associate professionals": "31",
    "Health associate professionals": "32",
    "Business and administration associate professionals": "33",
    "Legal, social, cultural and related associate professionals": "34",
    "Information and communications technicians": "35",
    "General and keyboard clerks": "41",
    "Customer services clerks": "42",
    "Numerical and material recording clerks": "43",
    "Other clerical support workers": "44",
    "Personal service workers": "51",
    "Sales workers": "52",
    "Personal care workers": "53",
    "Protective services workers": "54",
    "Market-oriented skilled agricultural workers": "61",
    "Market-oriented skilled forestry, fishery and hunting workers": "62",
    "Subsistence farmers, fishers, hunters and gatherers": "63",
    "Building and related trades workers, excluding electricians": "71",
    "Metal, machinery and related trades workers": "72",
    "Handicraft and printing workers": "73",
    "Electrical and electronic trades workers": "74",
    "Food processing, wood working, garment and other craft and related trades": "75",
    "Stationary plant and machine operators": "81",
    "Assemblers": "82",
    "Drivers and mobile plant operators": "83",
    "Cleaners and helpers": "91",
    "Agricultural, forestry and fishery labourers": "92",
    "Labourers in mining, construction, manufacturing and transport": "93",
    "Food preparation assistants": "94",
    "Street and related sales and service workers": "95",
    "Refuse workers and other elementary workers": "96",
}
CLSSI_RAW_NAME = "2026_cedefop_labour_skills_shortage_index_clssi_dataset.xlsx"


@dataclass(frozen=True, slots=True)
class CedefopExtract:
    occupations: pd.DataFrame
    replacement: pd.DataFrame
    education: pd.DataFrame
    total: pd.DataFrame
    last_historical_year: int


def download_clssi(
    *,
    url: str,
    raw_dir: Path,
    timeout_seconds: float,
) -> DownloadSidecar:
    """Download the public CLSSI workbook and write its sidecar."""
    filename = Path(urlparse(url).path).name or CLSSI_RAW_NAME
    destination = raw_dir / "clssi" / filename
    try:
        return download_public_file(
            source="clssi",
            url=url,
            destination=destination,
            timeout_seconds=timeout_seconds,
        )
    except PipelineError:
        return download_public_file(
            source="clssi",
            url=url,
            destination=destination,
            timeout_seconds=timeout_seconds,
            user_agent="Mozilla/5.0",
        )


def extract_cedefop(
    *,
    cedefop_dir: Path,
    occupation_codes: tuple[str, ...],
    country: str,
    small_persons: int,
    sum_tolerance_thousands: float,
) -> CedefopExtract:
    """Extract Bulgaria Cedefop tables and convert persons to thousands."""
    if not cedefop_dir.exists():
        raise PipelineError(f"Cedefop folder is missing: {cedefop_dir}")
    for name in REQUIRED_CEDEFOP_FILES:
        path = cedefop_dir / name
        if not path.exists():
            raise PipelineError(f"Cedefop file is missing: {name}")

    employment_path = cedefop_dir / "Employment_occupation_detail.xlsx"
    replacement_path = cedefop_dir / "Replacement_demand_occupation_detail.xlsx"
    total_path = cedefop_dir / "Employment_total.xlsx"
    education_path = cedefop_dir / "Employment_occupation_detail_qualification.xlsx"

    last_historical = _read_last_historical(employment_path)
    occupations = _extract_occupation_table(
        employment_path,
        occupation_codes,
        country,
        last_historical,
        small_persons,
        value_name="employed_thousands",
    )
    replacement_raw = _extract_occupation_table(
        replacement_path,
        occupation_codes,
        country,
        _read_last_historical(replacement_path),
        small_persons,
        value_name="replacement_thousands",
    )
    replacement = replacement_raw.rename(columns={"year": "year"})
    replacement["period_start"] = replacement["year"]
    replacement["period_end"] = replacement["year"]
    replacement = replacement[
        [
            "code",
            "year",
            "period_start",
            "period_end",
            "replacement_thousands",
            "is_forecast",
            "flag_small",
        ]
    ]
    education = _extract_education_table(
        education_path,
        occupation_codes,
        country,
        _read_last_historical(education_path),
        small_persons,
    )
    total = _extract_total_table(
        total_path, country, _read_last_historical(total_path)
    )
    _check_sum_to_total(occupations, total, sum_tolerance_thousands)
    return CedefopExtract(
        occupations=occupations,
        replacement=replacement,
        education=education,
        total=total,
        last_historical_year=last_historical,
    )


def extract_clssi(
    path: Path, occupation_codes: tuple[str, ...]
) -> tuple[pd.DataFrame, tuple[str, ...]]:
    """Extract published Bulgaria CLSSI scores. Missing groups stay missing."""
    if not path.exists():
        raise PipelineError(f"CLSSI raw file is missing: {path}")
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
    except Exception as exc:
        raise PipelineError(f"CLSSI raw file is unreadable: {path}") from exc
    try:
        if "BG" not in workbook.sheetnames:
            raise PipelineError("CLSSI workbook is missing sheet BG")
        sheet = workbook["BG"]
        rows = list(sheet.iter_rows(values_only=True))
    finally:
        workbook.close()
    if not rows:
        raise PipelineError("CLSSI sheet BG is empty")
    header = [str(cell).strip() if cell is not None else "" for cell in rows[0]]
    required = {
        "Main Occupation Group": "skill_group",
        "Occupation Group (2 digit)": "name_en",
        "Labour Shortage Index": "lsi",
        "LSI (Comp.)": "lsi_components",
        "LSI1": "lsi1",
        "LSI2": "lsi2",
        "LSI3": "lsi3",
    }
    for column in required:
        if column not in header:
            raise PipelineError(f"CLSSI sheet BG is missing column {column}")
    index = {name: header.index(name) for name in required}
    records: list[dict[str, object]] = []
    seen: set[str] = set()
    for row in rows[1:]:
        if row is None or all(cell is None for cell in row):
            continue
        name = row[index["Occupation Group (2 digit)"]]
        if name is None:
            continue
        name_en = str(name).strip()
        code = CLSSI_NAME_TO_CODE.get(name_en)
        if code is None:
            raise PipelineError(f"CLSSI occupation name is unmapped: {name_en}")
        if code not in occupation_codes:
            continue
        seen.add(code)
        records.append(
            {
                "code": code,
                "name_en": name_en,
                "skill_group": row[index["Main Occupation Group"]],
                "lsi": float(row[index["Labour Shortage Index"]]),
                "lsi_components": str(row[index["LSI (Comp.)"]]),
                "lsi1": int(row[index["LSI1"]]),
                "lsi2": int(row[index["LSI2"]]),
                "lsi3": int(row[index["LSI3"]]),
            }
        )
    missing = tuple(code for code in occupation_codes if code not in seen)
    table = pd.DataFrame.from_records(records)
    if table.empty:
        raise PipelineError("CLSSI sheet BG contains no mapped occupation rows")
    return table.sort_values("code").reset_index(drop=True), missing


def find_clssi_raw(raw_dir: Path) -> Path:
    folder = raw_dir / "clssi"
    preferred = folder / CLSSI_RAW_NAME
    if preferred.exists():
        return preferred
    matches = sorted(folder.glob("*.xlsx")) if folder.exists() else []
    if not matches:
        raise PipelineError("CLSSI raw file is missing")
    return matches[0]


def _read_last_historical(path: Path) -> int:
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        if "Info_sheet" not in workbook.sheetnames:
            raise PipelineError(f"Cedefop file is missing Info_sheet: {path.name}")
        sheet = workbook["Info_sheet"]
        for row in sheet.iter_rows(values_only=True):
            label = str(row[0]).strip() if row and row[0] is not None else ""
            if label.lower().startswith("last historical"):
                return _parse_year_token(row[1] if len(row) > 1 else None, path.name)
    finally:
        workbook.close()
    raise PipelineError(f"Cedefop file is missing last historical year: {path.name}")


def _parse_year_token(value: object, filename: str) -> int:
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    match = re.search(r"(20\d{2})", str(value))
    if match is None:
        raise PipelineError(
            f"Cedefop file has unreadable last historical year: {filename}"
        )
    return int(match.group(1))


def _load_data_frame(path: Path) -> pd.DataFrame:
    try:
        frame = pd.read_excel(path, sheet_name="Data")
    except ValueError as exc:
        raise PipelineError(f"Cedefop file is missing sheet Data: {path.name}") from exc
    except Exception as exc:
        raise PipelineError(f"Cedefop file is unreadable: {path.name}") from exc
    if frame.empty:
        raise PipelineError(f"Cedefop sheet Data is empty: {path.name}")
    return frame


def _year_columns(frame: pd.DataFrame, filename: str) -> list[int]:
    years: list[int] = []
    for column in frame.columns:
        if isinstance(column, int) and not isinstance(column, bool):
            years.append(column)
        elif isinstance(column, str) and column.isdigit():
            years.append(int(column))
    if not years:
        raise PipelineError(f"Cedefop file has no year columns: {filename}")
    return years


def _normalize_code(value: object) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:02d}"
    text = str(value).strip()
    if text.lower() == "total":
        return "Total"
    if text.isdigit():
        return text.zfill(2)
    return text


def _extract_occupation_table(
    path: Path,
    occupation_codes: tuple[str, ...],
    country: str,
    last_historical: int,
    small_persons: int,
    value_name: str,
) -> pd.DataFrame:
    frame = _load_data_frame(path)
    for column in ("Country", "isco_2d_code"):
        if column not in frame.columns:
            raise PipelineError(f"Cedefop file is missing column {column}: {path.name}")
    years = _year_columns(frame, path.name)
    bulgaria = frame[frame["Country"] == country].copy()
    if bulgaria.empty:
        raise PipelineError(f"Cedefop file has no {country} rows: {path.name}")
    bulgaria["code"] = bulgaria["isco_2d_code"].map(_normalize_code)
    kept = bulgaria[bulgaria["code"].isin(occupation_codes)]
    missing = [code for code in occupation_codes if code not in set(kept["code"])]
    if missing:
        raise PipelineError(
            f"Cedefop file is missing occupation codes {missing}: {path.name}"
        )
    rows: list[dict[str, object]] = []
    for _, record in kept.iterrows():
        code = _normalize_code(record["isco_2d_code"])
        for year in years:
            persons = _frame_cell(record, year)
            if persons is None:
                raise PipelineError(
                    f"Cedefop file has a missing {country} value for {code} {year}"
                )
            rows.append(
                {
                    "code": code,
                    "year": year,
                    value_name: float(persons) / 1000.0,
                    "is_forecast": year > last_historical,
                    "flag_small": float(persons) < small_persons,
                }
            )
    table = pd.DataFrame(rows)
    if table.duplicated(["code", "year"]).any():
        raise PipelineError(f"Cedefop file produced duplicate rows: {path.name}")
    return table.sort_values(["code", "year"]).reset_index(drop=True)


def _frame_cell(record: pd.Series, year: int) -> float | None:
    column = year if year in record.index else str(year)
    value = record[column]
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    return float(value)


def _extract_education_table(
    path: Path,
    occupation_codes: tuple[str, ...],
    country: str,
    last_historical: int,
    small_persons: int,
) -> pd.DataFrame:
    frame = _load_data_frame(path)
    for column in ("Country", "isco_2d_code", "Qualification"):
        if column not in frame.columns:
            raise PipelineError(f"Cedefop file is missing column {column}: {path.name}")
    years = _year_columns(frame, path.name)
    bulgaria = frame[frame["Country"] == country].copy()
    bulgaria["code"] = bulgaria["isco_2d_code"].map(_normalize_code)
    kept = bulgaria[
        bulgaria["code"].isin(occupation_codes)
        & bulgaria["Qualification"].isin(QUALIFICATION_MAP)
    ]
    rows: list[dict[str, object]] = []
    for _, record in kept.iterrows():
        code = _normalize_code(record["isco_2d_code"])
        qualification = QUALIFICATION_MAP[str(record["Qualification"])]
        for year in years:
            persons = _frame_cell(record, year)
            if persons is None:
                raise PipelineError(
                    "Cedefop qualification file has a missing "
                    f"{country} value for {code} {year}"
                )
            rows.append(
                {
                    "code": code,
                    "year": year,
                    "qualification": qualification,
                    "employed_thousands": float(persons) / 1000.0,
                    "is_forecast": year > last_historical,
                    "flag_small": float(persons) < small_persons,
                }
            )
    table = pd.DataFrame(rows)
    expected = len(occupation_codes) * 4 * len(years)
    if len(table) != expected:
        raise PipelineError(
            "Cedefop qualification extract is incomplete: "
            f"expected {expected} rows, got {len(table)}"
        )
    return table.sort_values(["code", "year", "qualification"]).reset_index(drop=True)


def _extract_total_table(
    path: Path, country: str, last_historical: int
) -> pd.DataFrame:
    frame = _load_data_frame(path)
    if "Country" not in frame.columns:
        raise PipelineError(f"Cedefop file is missing column Country: {path.name}")
    years = _year_columns(frame, path.name)
    bulgaria = frame[frame["Country"] == country]
    if bulgaria.empty:
        raise PipelineError(f"Cedefop file has no {country} rows: {path.name}")
    record = bulgaria.iloc[0]
    rows = []
    for year in years:
        column = year if year in frame.columns else str(year)
        value = record[column]
        if pd.isna(value):
            raise PipelineError(
                f"Cedefop total file has a missing {country} value for {year}"
            )
        rows.append(
            {
                "year": year,
                "employed_thousands": float(value) / 1000.0,
                "is_forecast": year > last_historical,
            }
        )
    return pd.DataFrame(rows)


def _check_sum_to_total(
    occupations: pd.DataFrame,
    total: pd.DataFrame,
    tolerance: float,
) -> None:
    for year, group in occupations.groupby("year"):
        match = total[total["year"] == year]
        if match.empty:
            raise PipelineError(f"Cedefop total is missing year {year}")
        gap = abs(
            float(group["employed_thousands"].sum())
            - float(match.iloc[0]["employed_thousands"])
        )
        if gap > tolerance:
            raise PipelineError(
                "Cedefop occupation sum is outside the recorded tolerance "
                f"for {year}: gap {gap:.3f} thousand"
            )
