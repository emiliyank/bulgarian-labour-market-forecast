"""Public JSON export for the later site."""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from lmf.config import Config
from lmf.errors import PipelineError
from lmf.forecast import TRACK_B_ASSIGNMENT
from lmf.models import TRACK_A, TRACK_B, load_employment
from lmf.processing import load_occupation_reference

JSON_NAME = "forecast_v1.json"
VERSION = "1.0.0"


def run_export(config: Config) -> None:
    """Write the versioned public results file from processed outputs."""
    processed = config.data.processed
    reference = load_occupation_reference(
        config.data.reference / "occupations.csv",
        config.pipeline.occupation_codes,
    )
    employment = load_employment(processed / "employment.parquet")
    track_b_history = _load_table(
        processed / "track_b_employment.parquet", "Track B employment"
    )
    outlooks = {
        TRACK_A: _load_table(
            processed / "forecast_track_a.parquet", "Track A forecast"
        ),
        TRACK_B: _load_table(
            processed / "forecast_track_b.parquet", "Track B forecast"
        ),
    }
    shortages = {
        TRACK_A: _load_table(
            processed / "shortage_track_a.parquet", "Track A shortage"
        ),
        TRACK_B: _load_table(
            processed / "shortage_track_b.parquet", "Track B shortage"
        ),
    }
    replacement = _load_table(
        processed / "cedefop_replacement.parquet", "Cedefop replacement"
    )
    occupations = _load_table(
        processed / "cedefop_occupations.parquet", "Cedefop occupations"
    )
    education = _load_table(
        processed / "cedefop_education.parquet", "Cedefop education"
    )
    if config.models.track_a_chosen is None:
        raise PipelineError(
            "Track A has no chosen model. Export stopped. "
            "No public values were invented."
        )
    payload = {
        "version": VERSION,
        "generated_at": datetime.now(UTC).replace(microsecond=0).isoformat(),
        "data_updated": config.pipeline.eurostat_updated,
        "tracks": {
            TRACK_A: {
                "model": config.models.track_a_chosen,
                "excludes": ["63"],
            },
            TRACK_B: {
                "model": "average",
                "oc63_fill": "previous_year",
                "model_assignment": TRACK_B_ASSIGNMENT,
            },
        },
        "occupations": [
            _occupation_payload(
                row=row,
                employment=employment,
                track_b_history=track_b_history,
                outlooks=outlooks,
                shortages=shortages,
                replacement=replacement,
                occupations=occupations,
                education=education,
                config=config,
            )
            for row in reference.itertuples(index=False)
        ],
    }
    _assert_public_privacy(payload)
    config.data.output.mkdir(parents=True, exist_ok=True)
    output_path = config.data.output / JSON_NAME
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def _occupation_payload(
    *,
    row: object,
    employment: pd.DataFrame,
    track_b_history: pd.DataFrame,
    outlooks: dict[str, pd.DataFrame],
    shortages: dict[str, pd.DataFrame],
    replacement: pd.DataFrame,
    occupations: pd.DataFrame,
    education: pd.DataFrame,
    config: Config,
) -> dict[str, object]:
    code = str(row.code)
    eurostat = f"OC{code}"
    payload: dict[str, object] = {
        "code": code,
        "slug": _slug(str(row.name_en)),
        "name_bg": str(row.name_bg_simple),
        "name_bg_official": str(row.name_bg_official),
        "example_professions": str(row.example_professions).split("|"),
        "history": _official_history(employment, eurostat),
        "replacement_rate": _replacement_rate(replacement, occupations, code, config),
        "education_mix": _education_mix(
            education, code, config.shortage_index.education_year
        ),
        "tracks": {},
    }
    tracks: dict[str, object] = {}
    if code != "63":
        tracks[TRACK_A] = _track_payload(
            track=TRACK_A,
            code=eurostat,
            outlook=outlooks[TRACK_A],
            shortage=shortages[TRACK_A],
            history=None,
        )
    tracks[TRACK_B] = _track_payload(
        track=TRACK_B,
        code=eurostat,
        outlook=outlooks[TRACK_B],
        shortage=shortages[TRACK_B],
        history=_track_b_history(track_b_history, eurostat),
    )
    payload["tracks"] = tracks
    return payload


def _track_payload(
    *,
    track: str,
    code: str,
    outlook: pd.DataFrame,
    shortage: pd.DataFrame,
    history: list[dict[str, object]] | None,
) -> dict[str, object]:
    rows = outlook[outlook["code"] == code].sort_values("year")
    if rows.empty:
        raise PipelineError(f"{track} outlook is missing {code}")
    shortage_row = shortage[shortage["code"] == code]
    if shortage_row.empty:
        raise PipelineError(f"{track} shortage result is missing {code}")
    item = shortage_row.iloc[0]
    forecast = []
    for row in rows.itertuples(index=False):
        forecast.append(
            {
                "year": int(row.year),
                "mid": float(row.mid),
                "low80": float(row.low80),
                "high80": float(row.high80),
                "low_scenario": float(row.low_scenario),
                "low_scenario_low80": float(row.low_scenario_low80),
                "low_scenario_high80": float(row.low_scenario_high80),
                "high_scenario": float(row.high_scenario),
                "high_scenario_low80": float(row.high_scenario_low80),
                "high_scenario_high80": float(row.high_scenario_high80),
                "scenario": True,
            }
        )
    payload: dict[str, object] = {
        "forecast": forecast,
        "growth_pct": float(item.growth_pct),
        "growth_abs_thousands": float(item.growth_abs_thousands),
        "shortage": {
            "index": None if pd.isna(item["index"]) else float(item["index"]),
            "label": str(item["label"]),
            "confidence": str(item["confidence"]),
            "components": _components(item),
        },
    }
    if history is not None:
        payload["history"] = history
    return payload


def _components(item: pd.Series) -> dict[str, float]:
    components: dict[str, float] = {}
    if pd.notna(item["growth_rank"]):
        components["growth"] = float(item["growth_rank"])
    if pd.notna(item["replacement_rank"]):
        components["replacement"] = float(item["replacement_rank"])
    if pd.notna(item["imbalance_rank"]):
        components["imbalance"] = float(item["imbalance_rank"])
    return components


def _official_history(
    employment: pd.DataFrame, code: str
) -> list[dict[str, object]]:
    rows = employment[employment["code"] == code].sort_values("year")
    history: list[dict[str, object]] = []
    for row in rows.itertuples(index=False):
        value = row.employed_thousands
        history.append(
            {
                "year": int(row.year),
                "employed_thousands": None if pd.isna(value) else float(value),
            }
        )
    return history


def _track_b_history(
    history: pd.DataFrame, code: str
) -> list[dict[str, object]]:
    rows = history[history["code"] == code].sort_values("year")
    payload: list[dict[str, object]] = []
    for row in rows.itertuples(index=False):
        filled = bool(row.filled)
        item: dict[str, object] = {
            "year": int(row.year),
            "employed_thousands": float(row.employed_thousands),
            "filled": filled,
        }
        if filled:
            item["filled_from_year"] = int(row.filled_from_year)
        payload.append(item)
    return payload


def _replacement_rate(
    replacement: pd.DataFrame,
    occupations: pd.DataFrame,
    code: str,
    config: Config,
) -> float:
    years = list(
        range(
            config.shortage_index.replacement_start_year,
            config.shortage_index.replacement_end_year + 1,
        )
    )
    emp = occupations[
        (occupations["code"].astype(str) == code) & (occupations["year"].isin(years))
    ]
    rep = replacement[
        (replacement["code"].astype(str) == code) & (replacement["year"].isin(years))
    ]
    if emp.empty or rep.empty:
        raise PipelineError(f"Cedefop replacement inputs are missing for {code}")
    mean_employment = float(emp["employed_thousands"].mean())
    if mean_employment <= 0:
        raise PipelineError(f"Cedefop employment is not positive for {code}")
    return float(rep["replacement_thousands"].mean()) / mean_employment


def _education_mix(
    education: pd.DataFrame, code: str, year: int
) -> dict[str, float]:
    rows = education[
        (education["code"].astype(str) == code) & (education["year"] == year)
    ]
    if rows.empty:
        raise PipelineError(f"Cedefop education mix is missing for {code} {year}")
    total = float(rows["employed_thousands"].sum())
    if total <= 0:
        raise PipelineError(f"Cedefop education mix is not positive for {code}")
    mix = {
        str(row.qualification): float(row.employed_thousands) / total
        for row in rows.itertuples(index=False)
    }
    required = ("low", "medium_general", "medium_vocational", "high")
    missing = [name for name in required if name not in mix]
    if missing:
        raise PipelineError(
            f"Cedefop education mix is missing {missing[0]} for {code}"
        )
    return {name: mix[name] for name in required}


def _slug(name: str) -> str:
    ascii_name = name.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_name).strip("-")
    if not slug:
        raise PipelineError(f"Occupation name cannot form a slug: {name}")
    return slug


def _assert_public_privacy(payload: dict[str, object]) -> None:
    text = json.dumps(payload)
    forbidden = (
        "Job_openings_occupation.xlsx",
        "Employment_occupation_detail.xlsx",
        "data/raw/cedefop",
    )
    for name in forbidden:
        if name in text:
            raise PipelineError("Public results file contains a Cedefop raw file name")
    occupations = payload["occupations"]
    if not isinstance(occupations, list):
        raise PipelineError("Public results file is missing occupations")
    for occupation in occupations:
        if not isinstance(occupation, dict):
            continue
        if occupation.get("code") == "63":
            tracks = occupation.get("tracks")
            if isinstance(tracks, dict) and TRACK_A in tracks:
                raise PipelineError("Track A public results must omit code 63")
            history = occupation.get("history")
            if isinstance(history, list):
                for item in history:
                    if (
                        isinstance(item, dict)
                        and item.get("year") in {2014, 2015, 2017, 2019, 2025}
                        and item.get("employed_thousands") is not None
                    ):
                        raise PipelineError(
                            "Official OC63 history must stay empty when unpublished"
                        )


def _load_table(path: Path, label: str) -> pd.DataFrame:
    if not path.exists():
        raise PipelineError(f"{label} table is missing: {path.name}")
    try:
        return pd.read_parquet(path)
    except Exception as exc:
        raise PipelineError(f"{label} table is unreadable: {path.name}") from exc
