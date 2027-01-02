"""Synthetic Phase 3 tables for forecast, index, and export tests."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import Workbook

from lmf.backtest import run_backtest
from lmf.config import load_config
from lmf.models import write_track_tables
from tests.fixtures.employment import OCCUPATION_CODES, write_employment_parquet
from tests.test_config import VALID_CONFIG

YEARS = tuple(range(2015, 2036))
QUALIFICATIONS = ("low", "medium_general", "medium_vocational", "high")


def two_digit(code: str) -> str:
    return code[2:] if code.startswith("OC") else code


def write_occupation_reference(path: Path) -> None:
    source = (
        Path(__file__).resolve().parents[2]
        / "data"
        / "reference"
        / "occupations.csv"
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source.read_text(encoding="utf-8"), encoding="utf-8")


def write_cedefop_tables(processed: Path) -> None:
    processed.mkdir(parents=True, exist_ok=True)
    occupations: list[dict[str, object]] = []
    replacement: list[dict[str, object]] = []
    education: list[dict[str, object]] = []
    totals: list[dict[str, object]] = []
    for year in YEARS:
        totals.append(
            {
                "year": year,
                "employed_thousands": 3400.0 - (year - 2015) * 2.0,
                "is_forecast": year > 2023,
            }
        )
        for index, code in enumerate(OCCUPATION_CODES):
            employed = 20.0 + index * 0.5 + (year - 2015) * 0.1
            small = code in {"62", "63", "94", "95"}
            occupations.append(
                {
                    "code": code,
                    "year": year,
                    "employed_thousands": employed,
                    "is_forecast": year > 2023,
                    "flag_small": small,
                }
            )
            replacement.append(
                {
                    "code": code,
                    "year": year,
                    "period_start": year,
                    "period_end": year,
                    "replacement_thousands": 0.4 + index * 0.01,
                    "is_forecast": year > 2023,
                    "flag_small": small,
                }
            )
            for qual_index, qualification in enumerate(QUALIFICATIONS):
                education.append(
                    {
                        "code": code,
                        "year": year,
                        "qualification": qualification,
                        "employed_thousands": employed * (0.1 + 0.2 * qual_index),
                        "is_forecast": year > 2023,
                        "flag_small": small,
                    }
                )
    pd.DataFrame(totals).to_parquet(processed / "cedefop_total.parquet", index=False)
    pd.DataFrame(occupations).to_parquet(
        processed / "cedefop_occupations.parquet", index=False
    )
    pd.DataFrame(replacement).to_parquet(
        processed / "cedefop_replacement.parquet", index=False
    )
    pd.DataFrame(education).to_parquet(
        processed / "cedefop_education.parquet", index=False
    )
    clssi_rows = []
    for code in OCCUPATION_CODES:
        if code in {"63", "95"}:
            continue
        clssi_rows.append(
            {
                "code": code,
                "name_en": f"Group {code}",
                "skill_group": "synthetic",
                "lsi": 2.0,
                "lsi_components": "2-2-2",
                "lsi1": 2,
                "lsi2": 2,
                "lsi3": 2 + (int(code) % 3),
            }
        )
    pd.DataFrame(clssi_rows).to_parquet(
        processed / "cedefop_clssi.parquet", index=False
    )


def write_openings_workbook(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    workbook = Workbook()
    info = workbook.active
    info.title = "Info_sheet"
    data = workbook.create_sheet("Data")
    years = list(range(2015, 2036))
    data.append(["Country", "Occupation", "isco_1d_code", "Breakdown", *years])
    labels = {
        "1": "Managers",
        "2": "Professionals",
        "3": "Technicians",
        "4": "Clerks",
        "5": "Service workers",
        "6": "Agricultural workers",
        "7": "Craft workers",
        "8": "Plant operators",
        "9": "Elementary occupations",
    }
    for major, label in labels.items():
        data.append(
            ["Bulgaria", label, major, "Job openings", *[1000 + year for year in years]]
        )
    workbook.save(path)


def write_phase3_workspace(
    root: Path,
    *,
    track_a_chosen: str | None = "average",
    include_openings: bool = True,
) -> Path:
    """Write a synthetic maintainer workspace with processed Phase 3 inputs."""
    processed = root / "data" / "processed"
    raw = root / "data" / "raw"
    reference = root / "data" / "reference"
    output = root / "data" / "output"
    for folder in (processed, raw, reference, output, raw / "cedefop"):
        folder.mkdir(parents=True, exist_ok=True)
    write_employment_parquet(processed / "employment.parquet")
    write_occupation_reference(reference / "occupations.csv")
    write_cedefop_tables(processed)
    if include_openings:
        write_openings_workbook(raw / "cedefop" / "Job_openings_occupation.xlsx")
    config_text = VALID_CONFIG.replace(
        "  track_a_chosen: null",
        f"  track_a_chosen: {track_a_chosen if track_a_chosen else 'null'}",
    )
    (root / "config.yaml").write_text(config_text, encoding="utf-8")
    (root / "README.md").write_text("# Notes\n", encoding="utf-8")
    config = load_config(root / "config.yaml")
    write_track_tables(
        employment_path=processed / "employment.parquet",
        processed_dir=processed,
        occupation_codes=config.pipeline.occupation_codes,
        share_sum_tolerance=config.models.share_sum_tolerance,
    )
    run_backtest(
        config,
        config_path=root / "config.yaml",
        readme_path=root / "README.md",
        choose_models=False,
    )
    if track_a_chosen:
        text = (root / "config.yaml").read_text(encoding="utf-8")
        text = text.replace(
            "  track_a_chosen: null",
            f"  track_a_chosen: {track_a_chosen}",
        )
        (root / "config.yaml").write_text(text, encoding="utf-8")
    return root
