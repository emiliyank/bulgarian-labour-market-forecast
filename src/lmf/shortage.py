"""Relative shortage index, confidence, and sanity-check notes."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from openpyxl import load_workbook

from lmf.config import Config
from lmf.errors import PipelineError
from lmf.forecast import simulate_baseline_draws
from lmf.models import (
    OC63,
    TRACK_A,
    TRACK_B,
    load_employment,
    track_label,
)
from lmf.processing import load_occupation_reference

TRACKS = (TRACK_A, TRACK_B)
OPENINGS_NAME = "Job_openings_occupation.xlsx"


def run_index(config: Config) -> None:
    """Calculate shortage labels, confidence, and sanity-check notes."""
    np.random.seed(config.seed)
    load_occupation_reference(
        config.data.reference / "occupations.csv",
        config.pipeline.occupation_codes,
    )
    processed = config.data.processed
    outlooks = {
        TRACK_A: _load_table(
            processed / "forecast_track_a.parquet", "Track A forecast"
        ),
        TRACK_B: _load_table(
            processed / "forecast_track_b.parquet", "Track B forecast"
        ),
    }
    employment = load_employment(processed / "employment.parquet")
    track_a_history = _load_table(
        processed / "track_a_shares.parquet", "Track A shares"
    )
    track_b_history = _load_table(
        processed / "track_b_employment.parquet", "Track B employment"
    )
    cedefop_occupations = _load_table(
        processed / "cedefop_occupations.parquet", "Cedefop occupations"
    )
    cedefop_replacement = _load_table(
        processed / "cedefop_replacement.parquet", "Cedefop replacement"
    )
    clssi = _load_table(processed / "cedefop_clssi.parquet", "CLSSI scores")
    openings_path = config.sources.cedefop_dir / OPENINGS_NAME
    if not openings_path.exists():
        raise PipelineError(
            "Private job-openings workbook is missing: Job_openings_occupation.xlsx"
        )
    published_openings = _read_published_openings(openings_path, config)
    draws = simulate_baseline_draws(config)
    histories = {TRACK_A: track_a_history, TRACK_B: track_b_history}
    results: dict[str, pd.DataFrame] = {}
    rng = np.random.default_rng(config.seed)
    for track in TRACKS:
        results[track] = build_shortage_table(
            track=track,
            outlook=outlooks[track],
            history=histories[track],
            employment=employment,
            cedefop_occupations=cedefop_occupations,
            cedefop_replacement=cedefop_replacement,
            clssi=clssi,
            draws=draws[track],
            config=config,
            rng=rng,
        )
    openings_rows = compare_openings(
        results, published_openings, config.shortage_index.openings_rel_tolerance
    )
    processed.mkdir(parents=True, exist_ok=True)
    results[TRACK_A].to_parquet(processed / "shortage_track_a.parquet", index=False)
    results[TRACK_B].to_parquet(processed / "shortage_track_b.parquet", index=False)
    write_sanity_checks(
        processed / "sanity_checks.md",
        results=results,
        outlooks=outlooks,
        histories=histories,
        cedefop_occupations=cedefop_occupations,
        clssi=clssi,
        openings_rows=openings_rows,
        survey_path=config.shortage_index.survey_path,
        config=config,
        employment=employment,
    )


def build_shortage_table(
    *,
    track: str,
    outlook: pd.DataFrame,
    history: pd.DataFrame,
    employment: pd.DataFrame,
    cedefop_occupations: pd.DataFrame,
    cedefop_replacement: pd.DataFrame,
    clssi: pd.DataFrame,
    draws: dict[int, pd.DataFrame],
    config: Config,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Build one track's shortage components, labels, and confidence."""
    start = config.shortage_index.growth_start_year
    end = config.shortage_index.growth_end_year
    codes = [str(code) for code in outlook["code"].drop_duplicates()]
    start_employment = _history_employment(history, start, codes, track)
    end_rows = outlook[outlook["year"] == end]
    if end_rows.empty:
        raise PipelineError(f"{track_label(track)} outlook is missing year {end}")
    end_employment = {
        str(row.code): float(row.mid) for row in end_rows.itertuples(index=False)
    }
    replacement = replacement_rates(
        cedefop_occupations, cedefop_replacement, codes, config
    )
    openings = occupation_openings(
        cedefop_occupations, cedefop_replacement, codes, config
    )
    imbalance = imbalance_scores(clssi, codes)
    rows: list[dict[str, object]] = []
    for code in codes:
        employed_start = start_employment[code]
        if employed_start <= 0:
            raise PipelineError(
                f"{track_label(track)} {code} {start}: employment is not positive"
            )
        growth_abs = end_employment[code] - employed_start
        rows.append(
            {
                "track": track,
                "code": code,
                "growth_pct": growth_abs / employed_start,
                "growth_abs_thousands": growth_abs,
                "replacement_rate": replacement[code],
                "imbalance": imbalance[code],
                "openings_thousands": openings[code],
            }
        )
    table = pd.DataFrame(rows)
    table = assign_ranks_and_labels(table, config)
    table = assign_confidence(
        table,
        track=track,
        history=history,
        employment=employment,
        cedefop_occupations=cedefop_occupations,
        draws=draws,
        config=config,
        rng=rng,
    )
    return table.sort_values("code").reset_index(drop=True)


def replacement_rates(
    occupations: pd.DataFrame,
    replacement: pd.DataFrame,
    codes: list[str],
    config: Config,
) -> dict[str, float]:
    """Return Cedefop replacement rates without dividing yearly values again."""
    years = range(
        config.shortage_index.replacement_start_year,
        config.shortage_index.replacement_end_year + 1,
    )
    rates: dict[str, float] = {}
    for code in codes:
        two = _two_digit(code)
        emp = occupations[
            (occupations["code"].astype(str) == two)
            & (occupations["year"].isin(list(years)))
        ]
        rep = replacement[
            (replacement["code"].astype(str) == two)
            & (replacement["year"].isin(list(years)))
        ]
        if emp.empty or rep.empty:
            raise PipelineError(f"Cedefop replacement inputs are missing for {code}")
        mean_employment = float(emp["employed_thousands"].mean())
        if mean_employment <= 0:
            raise PipelineError(f"Cedefop employment is not positive for {code}")
        rates[code] = float(rep["replacement_thousands"].mean()) / mean_employment
    return rates


def occupation_openings(
    occupations: pd.DataFrame,
    replacement: pd.DataFrame,
    codes: list[str],
    config: Config,
) -> dict[str, float]:
    """Return Cedefop openings as employment change plus summed yearly replacement."""
    start = config.shortage_index.replacement_start_year
    end = config.shortage_index.replacement_end_year
    years = list(range(start, end + 1))
    openings: dict[str, float] = {}
    for code in codes:
        two = _two_digit(code)
        start_emp = _cedefop_value(occupations, two, start)
        end_emp = _cedefop_value(occupations, two, end)
        rep = replacement[
            (replacement["code"].astype(str) == two)
            & (replacement["year"].isin(years))
        ]
        if len(rep) != len(years):
            raise PipelineError(f"Cedefop yearly replacement is incomplete for {code}")
        openings[code] = (end_emp - start_emp) + float(
            rep["replacement_thousands"].sum()
        )
    return openings


def imbalance_published(clssi: pd.DataFrame) -> bool:
    """Return True when Cedefop publishes the imbalance component separately."""
    return "lsi3" in clssi.columns


def imbalance_scores(clssi: pd.DataFrame, codes: list[str]) -> dict[str, float | None]:
    """Return published lsi3 scores and leave unpublished scores empty."""
    if not imbalance_published(clssi):
        return {code: None for code in codes}
    lookup = {
        _eurostat_code(str(row.code)): float(row.lsi3)
        for row in clssi.itertuples(index=False)
        if pd.notna(row.lsi3)
    }
    return {code: lookup.get(code) for code in codes}


def assign_ranks_and_labels(table: pd.DataFrame, config: Config) -> pd.DataFrame:
    """Rank available components inside the track and assign relative labels."""
    ranked = table.copy()
    ranked["growth_rank"] = _component_rank(ranked["growth_pct"])
    ranked["replacement_rank"] = _component_rank(ranked["replacement_rate"])
    ranked["imbalance_rank"] = _component_rank(ranked["imbalance"])
    indexes: list[float | None] = []
    labels: list[str] = []
    for row in ranked.itertuples(index=False):
        ranks = [
            value
            for value in (row.growth_rank, row.replacement_rank, row.imbalance_rank)
            if value is not None and not pd.isna(value)
        ]
        if len(ranks) < config.shortage_index.min_components:
            indexes.append(None)
            labels.append("insufficient_data")
        else:
            indexes.append(float(sum(ranks) / len(ranks)))
            labels.append("")
    ranked["index"] = indexes
    ranked["label"] = labels
    return assign_label_thirds(ranked)


def assign_label_thirds(table: pd.DataFrame) -> pd.DataFrame:
    """Split remaining occupations into low, medium, and high thirds."""
    labeled = table.copy()
    remaining = labeled[labeled["label"] != "insufficient_data"].copy()
    remaining = remaining.sort_values(["index", "code"], kind="mergesort")
    count = len(remaining)
    if count == 0:
        return labeled
    if count == 39:
        cuts = (13, 26)
    elif count == 40:
        cuts = (13, 27)
    else:
        low_n = count // 3
        high_n = count // 3
        cuts = (low_n, count - high_n)
    labels = []
    for position in range(count):
        if position < cuts[0]:
            labels.append("low")
        elif position < cuts[1]:
            labels.append("medium")
        else:
            labels.append("high")
    remaining = remaining.copy()
    remaining["label"] = labels
    labeled.loc[remaining.index, "label"] = remaining["label"]
    return labeled


def assign_confidence(
    table: pd.DataFrame,
    *,
    track: str,
    history: pd.DataFrame,
    employment: pd.DataFrame,
    cedefop_occupations: pd.DataFrame,
    draws: dict[int, pd.DataFrame],
    config: Config,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """Recalculate labels with random weights and draws, then apply forced-low."""
    end = config.shortage_index.growth_end_year
    start = config.shortage_index.growth_start_year
    if end not in draws:
        raise PipelineError(f"{track_label(track)} baseline draws are missing {end}")
    draw_table = draws[end]
    n_draws = len(draw_table)
    if n_draws == 0:
        raise PipelineError(f"{track_label(track)} has no baseline draws")
    start_employment = _history_employment(
        history, start, [str(code) for code in table["code"]], track
    )
    original = {
        str(row.code): str(row.label) for row in table.itertuples(index=False)
    }
    matches = {code: 0 for code in original}
    n_runs = config.shortage_index.n_confidence_runs
    for _run in range(n_runs):
        draw_index = int(rng.integers(0, n_draws))
        drawn = table.copy()
        growth_values = []
        for row in drawn.itertuples(index=False):
            code = str(row.code)
            employed_end = float(draw_table.iloc[draw_index][code])
            growth_values.append(
                (employed_end - start_employment[code]) / start_employment[code]
            )
        drawn["growth_pct"] = growth_values
        drawn = assign_ranks_and_labels(drawn, config)
        drawn = _reweight(drawn, rng, config)
        for row in drawn.itertuples(index=False):
            if str(row.label) == original[str(row.code)]:
                matches[str(row.code)] += 1
    shares = []
    confidences = []
    forced_flags = []
    for row in table.itertuples(index=False):
        code = str(row.code)
        share = matches[code] / n_runs
        forced = _forced_low(
            track=track,
            code=code,
            employment=employment,
            cedefop_occupations=cedefop_occupations,
            config=config,
        )
        confidence = confidence_from_share(
            share,
            config.shortage_index.confidence_high,
            config.shortage_index.confidence_medium,
        )
        if forced:
            confidence = "low"
        shares.append(share)
        confidences.append(confidence)
        forced_flags.append(forced)
    result = table.copy()
    result["confidence_share"] = shares
    result["confidence"] = confidences
    result["forced_low"] = forced_flags
    return result


def confidence_from_share(share: float, high: float, medium: float) -> str:
    """Map a confidence share onto high, medium, or low."""
    if share >= high:
        return "high"
    if share >= medium:
        return "medium"
    return "low"


def compare_openings(
    results: dict[str, pd.DataFrame],
    published: dict[str, float],
    tolerance: float,
) -> list[dict[str, object]]:
    """Compare Track A 2-digit openings summed to 1-digit published openings."""
    openings = results[TRACK_B]
    rows: list[dict[str, object]] = []
    for major in [str(value) for value in range(1, 10)]:
        calculated = float(
            openings[openings["code"].str[2] == major]["openings_thousands"].sum()
        )
        if major not in published:
            raise PipelineError(
                f"Published 1-digit openings are missing major group {major}"
            )
        published_value = published[major]
        if published_value == 0:
            relative = None if calculated == 0 else float("inf")
        else:
            relative = abs(calculated - published_value) / abs(published_value)
        material = relative is None or relative > tolerance
        rows.append(
            {
                "major_group": major,
                "calculated_thousands": calculated,
                "published_thousands": published_value,
                "relative_difference": relative,
                "material": material,
            }
        )
    return rows


def write_sanity_checks(
    path: Path,
    *,
    results: dict[str, pd.DataFrame],
    outlooks: dict[str, pd.DataFrame],
    histories: dict[str, pd.DataFrame],
    cedefop_occupations: pd.DataFrame,
    clssi: pd.DataFrame,
    openings_rows: list[dict[str, object]],
    survey_path: Path,
    config: Config,
    employment: pd.DataFrame,
) -> None:
    """Write English sanity-check notes for the maintainer."""
    start = config.shortage_index.growth_start_year
    end = config.shortage_index.growth_end_year
    lines = [
        "# Sanity checks",
        "",
        "These notes compare derived Bulgaria results. "
        "They do not copy Cedefop raw files.",
        "",
        "## Growth-rate comparison",
        "",
        "The five largest absolute differences between track percent growth and "
        "Cedefop occupation percent growth from 2025 to 2035 are listed below. "
        "Eurostat and Cedefop levels stay separate; only growth rates are compared.",
        "",
    ]
    differences: list[tuple[float, str, str, float, float]] = []
    for track in TRACKS:
        history = histories[track]
        outlook = outlooks[track]
        codes = [str(code) for code in results[track]["code"]]
        start_emp = _history_employment(history, start, codes, track)
        for code in codes:
            track_growth = float(
                results[track].loc[results[track]["code"] == code, "growth_pct"].iloc[0]
            )
            two = _two_digit(code)
            cedefop_start = _cedefop_value(cedefop_occupations, two, start)
            cedefop_end = _cedefop_value(cedefop_occupations, two, end)
            cedefop_growth = (cedefop_end - cedefop_start) / cedefop_start
            differences.append(
                (
                    abs(track_growth - cedefop_growth),
                    track,
                    code,
                    track_growth,
                    cedefop_growth,
                )
            )
            _ = start_emp
            _ = outlook
    differences.sort(reverse=True)
    names = _occupation_names(
        config.data.reference / "occupations.csv",
        config.pipeline.occupation_codes,
    )
    for gap, track, code, track_growth, cedefop_growth in differences[:5]:
        lines.append(
            "- "
            + _growth_difference_explanation(
                track=track,
                code=code,
                name=names.get(_two_digit(code), code),
                track_growth=track_growth,
                cedefop_growth=cedefop_growth,
                gap=gap,
                employment=employment,
            )
        )
    lines.extend(
        [
            "",
            "## CLSSI comparison",
            "",
            "This comparison is not independent validation, because the shortage "
            "index and the Cedefop shortage score share replacement "
            "and imbalance inputs.",
            "",
        ]
    )
    if not imbalance_published(clssi):
        lines.extend(
            [
                "The Cedefop imbalance component is not published separately. "
                "Imbalance was unavailable. The index used the remaining "
                "components.",
                "",
            ]
        )
    clssi_lookup = {
        _eurostat_code(str(row.code)): float(row.lsi)
        for row in clssi.itertuples(index=False)
        if pd.notna(row.lsi)
    }
    for track in TRACKS:
        paired = []
        for row in results[track].itertuples(index=False):
            score = clssi_lookup.get(str(row.code))
            if score is None or row.index is None or pd.isna(row.index):
                continue
            paired.append((float(row.index), score))
        if len(paired) >= 2:
            index_values = np.array([item[0] for item in paired], dtype=float)
            score_values = np.array([item[1] for item in paired], dtype=float)
            if float(np.std(index_values)) == 0 or float(np.std(score_values)) == 0:
                lines.append(
                    f"- {track_label(track)}: compared {len(paired)} occupations; "
                    "correlation unavailable because one series is constant."
                )
            else:
                correlation = float(np.corrcoef(index_values, score_values)[0, 1])
                lines.append(
                    f"- {track_label(track)}: compared {len(paired)} occupations; "
                    f"correlation {correlation:.3f}."
                )
        else:
            lines.append(
                f"- {track_label(track)}: too few published CLSSI scores to compare."
            )
    lines.extend(["", "## Employer-survey comparison", ""])
    survey_status, survey = _survey_status(survey_path)
    if survey_status == "missing":
        lines.append(
            "The Employment Agency 2026 employer survey list is missing. "
            "The top-10 comparison stopped and no survey ranks were invented."
        )
    elif survey_status == "unreadable":
        lines.append(
            "The Employment Agency 2026 employer survey list is unreadable. "
            "The top-10 comparison stopped and no survey ranks were invented."
        )
    else:
        for track in TRACKS:
            top = (
                results[track]
                .dropna(subset=["index"])
                .sort_values(["index", "code"], ascending=[False, True])
                .head(10)
            )
            overlap = [
                str(code) for code in top["code"] if _two_digit(str(code)) in survey
            ]
            lines.append(
                f"- {track_label(track)} top 10 by shortage index: "
                + ", ".join(str(code) for code in top["code"])
                + f". Overlap with the survey list: {len(overlap)}."
            )
    lines.extend(["", "## Openings comparison", ""])
    material = [row for row in openings_rows if row["material"]]
    for row in openings_rows:
        relative = row["relative_difference"]
        relative_text = "unavailable" if relative is None else f"{float(relative):.3f}"
        flag = "material" if row["material"] else "within tolerance"
        lines.append(
            f"- Major group {row['major_group']}: calculated "
            f"{float(row['calculated_thousands']):.3f} thousand, published "
            f"{float(row['published_thousands']):.3f} thousand, relative difference "
            f"{relative_text} ({flag})."
        )
    if material:
        lines.append(
            "At least one 1-digit openings difference is above the configured "
            "0.10 material threshold. Openings figures were not rewritten."
        )
    else:
        lines.append(
            "No 1-digit openings difference is above the configured material threshold."
        )
    lines.extend(
        [
            "",
            "## Hand-review rule",
            "",
            "The maintainer reviews every Track A and Track B label. Corrections "
            "may fix data or method errors only. Individual labels are not edited "
            "to obtain a preferred ranking. Labels are relative to other occupations "
            "on the same track, not an absolute shortage.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def _reweight(
    table: pd.DataFrame, rng: np.random.Generator, config: Config
) -> pd.DataFrame:
    weighted = table.copy()
    indexes: list[float | None] = []
    labels: list[str] = []
    for row in weighted.itertuples(index=False):
        ranks = []
        if row.growth_rank is not None and not pd.isna(row.growth_rank):
            ranks.append(float(row.growth_rank))
        if row.replacement_rank is not None and not pd.isna(row.replacement_rank):
            ranks.append(float(row.replacement_rank))
        if row.imbalance_rank is not None and not pd.isna(row.imbalance_rank):
            ranks.append(float(row.imbalance_rank))
        if len(ranks) < config.shortage_index.min_components:
            indexes.append(None)
            labels.append("insufficient_data")
            continue
        weights = rng.dirichlet(np.ones(len(ranks)))
        indexes.append(float(np.dot(weights, np.array(ranks, dtype=float))))
        labels.append("")
    weighted["index"] = indexes
    weighted["label"] = labels
    return assign_label_thirds(weighted)


def _component_rank(values: pd.Series) -> list[float | None]:
    available = values.dropna()
    ranks: list[float | None] = [None] * len(values)
    if available.empty:
        return ranks
    if len(available) == 1:
        ranks[available.index[0]] = 0.5
        return ranks
    ranked = available.rank(method="average", ascending=True)
    n_available = len(available)
    for index, rank in ranked.items():
        ranks[index] = float((rank - 1) / (n_available - 1))
    return ranks


def _forced_low(
    *,
    track: str,
    code: str,
    employment: pd.DataFrame,
    cedefop_occupations: pd.DataFrame,
    config: Config,
) -> bool:
    series = employment[employment["code"] == code]
    if bool(series["flag_unreliable"].any()):
        return True
    start = config.shortage_index.growth_start_year
    published = series[series["year"] == start]
    if published.empty or pd.isna(published.iloc[0]["employed_thousands"]):
        if not (track == TRACK_B and code == OC63):
            return True
    elif float(published.iloc[0]["employed_thousands"]) < (
        config.pipeline.eurostat_small_thousands
    ):
        return True
    two = _two_digit(code)
    years = range(
        config.shortage_index.replacement_start_year,
        config.shortage_index.replacement_end_year + 1,
    )
    cedefop_rows = cedefop_occupations[
        (cedefop_occupations["code"].astype(str) == two)
        & (cedefop_occupations["year"].isin(list(years)))
    ]
    if cedefop_rows.empty:
        raise PipelineError(f"Cedefop employment is missing for {code}")
    if bool(cedefop_rows["flag_small"].any()):
        return True
    start_cedefop = float(
        cedefop_rows[cedefop_rows["year"] == start]["employed_thousands"].iloc[0]
    )
    if start_cedefop < config.pipeline.eurostat_small_thousands:
        return True
    if track == TRACK_B and code == OC63:
        return True
    return False


def _history_employment(
    history: pd.DataFrame, year: int, codes: list[str], track: str
) -> dict[str, float]:
    year_rows = history[history["year"] == year]
    lookup = {
        str(row.code): float(row.employed_thousands)
        for row in year_rows.itertuples(index=False)
    }
    missing = [code for code in codes if code not in lookup]
    if missing:
        raise PipelineError(
            f"{track_label(track)} history is missing {missing[0]} for {year}"
        )
    return lookup


def _cedefop_value(table: pd.DataFrame, code: str, year: int) -> float:
    match = table[(table["code"].astype(str) == code) & (table["year"] == year)]
    if match.empty or pd.isna(match.iloc[0]["employed_thousands"]):
        raise PipelineError(f"Cedefop employment is missing for {code} {year}")
    return float(match.iloc[0]["employed_thousands"])


def _read_published_openings(path: Path, config: Config) -> dict[str, float]:
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
    except Exception as exc:
        raise PipelineError(
            "Private job-openings workbook is unreadable: Job_openings_occupation.xlsx"
        ) from exc
    if "Data" not in workbook.sheetnames:
        raise PipelineError("Job openings workbook is missing the Data sheet")
    sheet = workbook["Data"]
    rows = sheet.iter_rows(values_only=True)
    header = next(rows, None)
    if header is None:
        raise PipelineError("Job openings workbook has no header")
    year_index = {
        int(value): position
        for position, value in enumerate(header)
        if isinstance(value, int)
    }
    start = config.shortage_index.replacement_start_year
    end = config.shortage_index.replacement_end_year
    if start not in year_index or end not in year_index:
        raise PipelineError("Job openings workbook is missing 2025 or 2035")
    published: dict[str, float] = {}
    for row in rows:
        if not row or row[0] != "Bulgaria" or row[3] != "Job openings":
            continue
        major = str(row[2])
        if major not in {str(value) for value in range(1, 10)}:
            continue
        total_persons = 0.0
        for year in range(start, end + 1):
            value = row[year_index[year]]
            if value is None:
                raise PipelineError(
                    f"Published openings are missing major group {major} {year}"
                )
            total_persons += float(value)
        published[major] = total_persons / 1000.0
    workbook.close()
    if len(published) != 9:
        raise PipelineError("Published 1-digit openings are incomplete")
    return published


def _survey_status(path: Path) -> tuple[str, set[str]]:
    if not path.exists():
        return "missing", set()
    try:
        table = pd.read_csv(path)
    except Exception:
        return "unreadable", set()
    if "code" not in table.columns:
        return "unreadable", set()
    return "ok", {_two_digit(str(code)) for code in table["code"]}


def _occupation_names(
    path: Path, occupation_codes: tuple[str, ...]
) -> dict[str, str]:
    table = load_occupation_reference(path, occupation_codes)
    return {
        str(row.code).zfill(2): str(row.name_en)
        for row in table.itertuples(index=False)
    }


def _growth_difference_explanation(
    *,
    track: str,
    code: str,
    name: str,
    track_growth: float,
    cedefop_growth: float,
    gap: float,
    employment: pd.DataFrame,
) -> str:
    reasons: list[str] = [
        f"{track_label(track)} {code} ({name}): track growth {track_growth:.4f}, "
        f"Cedefop growth {cedefop_growth:.4f}, absolute difference {gap:.4f}."
    ]
    if track_growth == 0 or cedefop_growth == 0 or (
        (track_growth > 0) != (cedefop_growth > 0)
    ):
        reasons.append(
            "The track outlook and the Cedefop occupation series move in "
            "different directions."
        )
    else:
        reasons.append(
            "Both series move in the same direction, but the size of the "
            "2025-2035 change differs."
        )
    if track == TRACK_B and code == OC63:
        reasons.append(
            "Track B OC63 starts from the labeled previous-year fill, while "
            "the Cedefop series is a separate occupation history."
        )
    series = employment[employment["code"] == code]
    if not series.empty and bool(series["flag_unreliable"].any()):
        reasons.append(
            "Eurostat marks this occupation series as unreliable, so the "
            "track growth rate is a weaker comparison."
        )
    reasons.append(
        "The comparison uses growth rates only; Eurostat and Cedefop "
        "employment levels stay separate."
    )
    return " ".join(reasons)


def _load_table(path: Path, label: str) -> pd.DataFrame:
    if not path.exists():
        raise PipelineError(f"{label} table is missing: {path.name}")
    try:
        return pd.read_parquet(path)
    except Exception as exc:
        raise PipelineError(f"{label} table is unreadable: {path.name}") from exc


def _two_digit(code: str) -> str:
    text = str(code)
    return text[2:] if text.startswith("OC") else text


def _eurostat_code(code: str) -> str:
    text = str(code)
    return text if text.startswith("OC") else f"OC{text}"
