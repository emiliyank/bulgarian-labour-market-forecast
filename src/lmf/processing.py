"""Process raw source files into analysis-ready tables."""

from __future__ import annotations

import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from lmf.errors import PipelineError
from lmf.sources.cedefop import CedefopExtract, extract_cedefop, extract_clssi
from lmf.sources.eurostat import parse_eurostat_json

LOGGER = logging.getLogger("lmf")


def process_eurostat(
    *,
    raw_path: Path,
    processed_dir: Path,
    occupation_codes: tuple[str, ...],
    expected_total: dict[int, float],
) -> pd.DataFrame:
    """Parse Eurostat employment, keep missing cells null, and write parquet."""
    table = parse_eurostat_json(raw_path, occupation_codes)
    _log_missing_cells(table)
    _check_expected_totals(table, expected_total)
    processed_dir.mkdir(parents=True, exist_ok=True)
    output = processed_dir / "employment.parquet"
    table.to_parquet(output, index=False)
    return table


REFERENCE_FIELDS = (
    "code",
    "name_en",
    "name_bg_official",
    "name_bg_simple",
    "major_group",
    "example_professions",
)


def load_occupation_reference(
    path: Path, occupation_codes: tuple[str, ...]
) -> pd.DataFrame:
    """Load the bilingual occupation reference or stop if it is incomplete."""
    if not path.exists():
        raise PipelineError(f"Occupation reference is missing: {path.name}")
    try:
        table = pd.read_csv(path, dtype=str)
    except Exception as exc:
        raise PipelineError(
            f"Occupation reference is unreadable: {path.name}"
        ) from exc
    for field in REFERENCE_FIELDS:
        if field not in table.columns:
            raise PipelineError(
                f"Occupation reference is missing field {field}"
            )
        if table[field].isna().any() or (table[field].str.strip() == "").any():
            raise PipelineError(
                f"Occupation reference has an empty field {field}"
            )
    table["code"] = table["code"].str.zfill(2)
    if list(table["code"]) != list(occupation_codes):
        raise PipelineError(
            "Occupation reference does not match the configured 40 groups"
        )
    for examples in table["example_professions"]:
        parts = [part for part in str(examples).split("|") if part.strip()]
        if not 3 <= len(parts) <= 6:
            raise PipelineError(
                "Occupation reference example_professions must contain 3 to 6 items"
            )
    return table.reset_index(drop=True)


def process_cedefop(
    *,
    cedefop_dir: Path,
    processed_dir: Path,
    occupation_codes: tuple[str, ...],
    country: str,
    small_persons: int,
    sum_tolerance_thousands: float,
) -> CedefopExtract:
    """Extract Cedefop Bulgaria tables and write separate parquet files."""
    extract = extract_cedefop(
        cedefop_dir=cedefop_dir,
        occupation_codes=occupation_codes,
        country=country,
        small_persons=small_persons,
        sum_tolerance_thousands=sum_tolerance_thousands,
    )
    processed_dir.mkdir(parents=True, exist_ok=True)
    extract.occupations.to_parquet(
        processed_dir / "cedefop_occupations.parquet", index=False
    )
    extract.replacement.to_parquet(
        processed_dir / "cedefop_replacement.parquet", index=False
    )
    extract.education.to_parquet(
        processed_dir / "cedefop_education.parquet", index=False
    )
    extract.total.to_parquet(processed_dir / "cedefop_total.parquet", index=False)
    return extract


def process_clssi(
    *,
    raw_path: Path,
    processed_dir: Path,
    occupation_codes: tuple[str, ...],
) -> tuple[pd.DataFrame, tuple[str, ...]]:
    """Extract published CLSSI scores and write the Bulgaria table."""
    table, missing = extract_clssi(raw_path, occupation_codes)
    processed_dir.mkdir(parents=True, exist_ok=True)
    table.to_parquet(processed_dir / "cedefop_clssi.parquet", index=False)
    if missing:
        LOGGER.info(
            "CLSSI Bulgaria sheet is missing occupation groups: %s",
            ", ".join(missing),
        )
    return table, missing


def _log_missing_cells(table: pd.DataFrame) -> None:
    missing = table[table["employed_thousands"].isna()]
    for row in missing.itertuples(index=False):
        LOGGER.info(
            "Eurostat published no employment value for %s in %s; stored null",
            row.code,
            row.year,
        )


def _check_expected_totals(
    table: pd.DataFrame, expected_total: dict[int, float]
) -> None:
    totals = table[table["code"] == "TOTAL"]
    for year, expected in expected_total.items():
        match = totals[totals["year"] == year]
        if match.empty or pd.isna(match.iloc[0]["employed_thousands"]):
            raise PipelineError(
                f"Eurostat TOTAL is missing for {year}; cannot verify official total"
            )
        published = float(match.iloc[0]["employed_thousands"])
        if published != float(expected):
            raise PipelineError(
                "Eurostat TOTAL revision detected for "
                f"{year}: published {published}, configured {expected}. "
                "Update expected_total to the new official values."
            )


def calculate_shares(
    employment: pd.DataFrame, occupation_codes: tuple[str, ...]
) -> pd.DataFrame:
    """Return 40-group shares only for years with a complete published set."""
    rows: list[dict[str, object]] = []
    kept = employment[employment["code"] != "TOTAL"]
    for year, group in kept.groupby("year"):
        values = {
            str(row.code): row.employed_thousands
            for row in group.itertuples(index=False)
        }
        complete = True
        published: dict[str, float] = {}
        for code in occupation_codes:
            eurostat_code = f"OC{code}"
            value = values.get(eurostat_code)
            if value is None or pd.isna(value):
                complete = False
                break
            published[eurostat_code] = float(value)
        if not complete:
            continue
        total = sum(published.values())
        if total == 0:
            raise PipelineError(
                f"Eurostat 40-group sum is zero for {year}; shares cannot be calculated"
            )
        for code in occupation_codes:
            eurostat_code = f"OC{code}"
            rows.append(
                {
                    "code": eurostat_code,
                    "year": int(year),
                    "share": published[eurostat_code] / total,
                }
            )
    return pd.DataFrame(rows)


def write_exploration(
    *,
    employment: pd.DataFrame,
    shares: pd.DataFrame,
    processed_dir: Path,
    occupation_codes: tuple[str, ...],
    small_thousands: float,
    jump_pct: float,
) -> None:
    """Write gap, missing-cell, flag, and weak-series notes plus a chart."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    notes = _exploration_notes(
        employment,
        shares,
        occupation_codes,
        small_thousands,
        jump_pct,
    )
    (processed_dir / "exploration.md").write_text(notes, encoding="utf-8")
    _write_series_chart(employment, processed_dir / "eurostat_series.png")


def _exploration_notes(
    employment: pd.DataFrame,
    shares: pd.DataFrame,
    occupation_codes: tuple[str, ...],
    small_thousands: float,
    jump_pct: float,
) -> str:
    lines = [
        "# Eurostat exploration notes",
        "",
        "These notes describe the processed Eurostat extract.",
        "",
        "## TOTAL versus the 40-group sum",
        "",
    ]
    kept = employment[employment["code"] != "TOTAL"]
    totals = employment[employment["code"] == "TOTAL"]
    for year in sorted(employment["year"].unique()):
        year_groups = kept[kept["year"] == year]
        published = year_groups["employed_thousands"].dropna()
        total_row = totals[totals["year"] == year]
        if total_row.empty or pd.isna(total_row.iloc[0]["employed_thousands"]):
            continue
        total_value = float(total_row.iloc[0]["employed_thousands"])
        group_sum = float(published.sum())
        gap = total_value - group_sum
        complete = len(published) == len(occupation_codes)
        status = "complete" if complete else "incomplete"
        lines.append(
            f"- {year}: TOTAL {total_value:.1f}, 40-group sum {group_sum:.1f}, "
            f"gap {gap:.1f} ({status} year)"
        )
    lines.extend(
        [
            "",
            "The gap is expected. Armed forces are excluded from the 40 groups, "
            "and Eurostat also publishes a no-response remainder. Incomplete years "
            "omit unpublished occupation cells from the 40-group sum.",
            "",
            "## Missing kept cells",
            "",
        ]
    )
    missing = employment[employment["employed_thousands"].isna()]
    if missing.empty:
        lines.append("No kept Eurostat cells are missing.")
    else:
        for row in missing.itertuples(index=False):
            lines.append(
                f"- {row.code} {row.year}: published value absent, stored null"
            )
    lines.extend(["", "## Break flags", ""])
    total_breaks = sorted(
        totals.loc[totals["flag_break"], "year"].astype(int).tolist()
    )
    lines.append(
        "TOTAL break years: " + ", ".join(str(year) for year in total_breaks)
    )
    for code in occupation_codes:
        series = employment[employment["code"] == f"OC{code}"]
        breaks = sorted(series.loc[series["flag_break"], "year"].astype(int).tolist())
        same = breaks == total_breaks
        lines.append(
            f"- OC{code}: {', '.join(str(year) for year in breaks) or 'none'}; "
            f"{'same as TOTAL' if same else 'differs from TOTAL'}"
        )
    lines.extend(["", "## Small, unreliable, or jumpy series", ""])
    share_years = set(shares["year"]) if not shares.empty else set()
    lines.append(
        "Share years: "
        + (", ".join(str(year) for year in sorted(share_years)) or "none")
    )
    for code in occupation_codes:
        series = employment[employment["code"] == f"OC{code}"].sort_values("year")
        published = series.dropna(subset=["employed_thousands"])
        reasons: list[str] = []
        if (published["employed_thousands"] < small_thousands).any():
            reasons.append("small")
        if bool(series["flag_unreliable"].any()):
            reasons.append("unreliable")
        values = published["employed_thousands"].tolist()
        years = published["year"].tolist()
        for index in range(1, len(values)):
            previous = values[index - 1]
            if previous == 0:
                continue
            change = abs(values[index] - previous) / previous * 100
            if years[index] == years[index - 1] + 1 and change >= jump_pct:
                reasons.append("jumpy")
                break
        if reasons:
            lines.append(f"- OC{code}: {', '.join(reasons)}")
    lines.append("")
    return "\n".join(lines)


def _write_series_chart(employment: pd.DataFrame, path: Path) -> None:
    kept = employment[employment["code"] != "TOTAL"]
    figure, axis = plt.subplots(figsize=(12, 8))
    for code, series in kept.groupby("code"):
        ordered = series.sort_values("year")
        axis.plot(
            ordered["year"],
            ordered["employed_thousands"],
            label=code,
            linewidth=1,
        )
        breaks = ordered[ordered["flag_break"]]
        if not breaks.empty:
            axis.scatter(breaks["year"], breaks["employed_thousands"], s=12)
    axis.set_title("Eurostat employment by occupation group")
    axis.set_xlabel("Year")
    axis.set_ylabel("Thousand persons")
    axis.legend(ncol=4, fontsize=6)
    figure.tight_layout()
    figure.savefig(path)
    plt.close(figure)

