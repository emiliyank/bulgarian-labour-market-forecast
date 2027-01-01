"""Eurostat JSON-stat download and employment table builder."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from lmf.errors import PipelineError
from lmf.sources.download import DownloadSidecar, download_public_file

EUROSTAT_RAW_NAME = "lfsa_egai2d.json"


def download_eurostat(
    *,
    url: str,
    raw_dir: Path,
    timeout_seconds: float,
) -> DownloadSidecar:
    """Download the official Eurostat extract and write its sidecar."""
    destination = raw_dir / "eurostat" / EUROSTAT_RAW_NAME
    return download_public_file(
        source="eurostat",
        url=url,
        destination=destination,
        timeout_seconds=timeout_seconds,
    )


def parse_eurostat_json(path: Path, occupation_codes: tuple[str, ...]) -> pd.DataFrame:
    """Parse a JSON-stat 2.0 extract into kept employment observations."""
    if not path.exists():
        raise PipelineError(f"Eurostat raw file is missing: {path}")
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PipelineError(f"Eurostat raw file is unreadable: {path}") from exc

    dataset = _require_dataset(payload, path)
    ids = dataset["id"]
    sizes = dataset["size"]
    dimensions = dataset["dimension"]
    values = _as_index_map(dataset.get("value", {}), "value")
    statuses = _as_index_map(dataset.get("status", {}), "status")

    try:
        isco_pos = ids.index("isco08")
        time_pos = ids.index("time")
    except ValueError as exc:
        raise PipelineError("Eurostat extract is missing isco08 or time") from exc

    isco_index = _category_index(dimensions, "isco08")
    time_index = _category_index(dimensions, "time")
    kept_codes = ("TOTAL", *[f"OC{code}" for code in occupation_codes])
    for code in kept_codes:
        if code not in isco_index:
            raise PipelineError(f"Eurostat extract is missing occupation group {code}")

    strides = _row_major_strides(sizes)
    rows: list[dict[str, object]] = []
    for code in kept_codes:
        for year_label, year_position in time_index.items():
            year = _parse_year(year_label)
            flat_index = (
                isco_index[code] * strides[isco_pos]
                + year_position * strides[time_pos]
            )
            status = statuses.get(flat_index, "")
            employed = values.get(flat_index)
            rows.append(
                {
                    "code": code,
                    "year": year,
                    "employed_thousands": (
                        None if employed is None else float(employed)
                    ),
                    "flag_break": "b" in status,
                    "flag_unreliable": "u" in status,
                }
            )
    table = pd.DataFrame(rows)
    if table.duplicated(["code", "year"]).any():
        raise PipelineError("Eurostat extract produced duplicate code-year pairs")
    return table.sort_values(["code", "year"]).reset_index(drop=True)


def _require_dataset(payload: object, path: Path) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise PipelineError(f"Eurostat raw file is not a JSON object: {path}")
    for key in ("id", "size", "dimension"):
        if key not in payload:
            raise PipelineError(f"Eurostat extract is missing {key}")
    if not isinstance(payload["id"], list) or not isinstance(payload["size"], list):
        raise PipelineError("Eurostat extract has invalid id or size")
    if len(payload["id"]) != len(payload["size"]):
        raise PipelineError("Eurostat extract id and size lengths differ")
    if not isinstance(payload["dimension"], dict):
        raise PipelineError("Eurostat extract has invalid dimension mapping")
    return payload


def _category_index(dimensions: dict[str, Any], name: str) -> dict[str, int]:
    try:
        index = dimensions[name]["category"]["index"]
    except (KeyError, TypeError) as exc:
        raise PipelineError(f"Eurostat extract is missing {name} categories") from exc
    if isinstance(index, dict):
        return {str(label): int(position) for label, position in index.items()}
    if isinstance(index, list):
        return {str(label): position for position, label in enumerate(index)}
    raise PipelineError(f"Eurostat extract has invalid {name} category index")


def _as_index_map(raw: object, name: str) -> dict[int, Any]:
    if raw is None:
        return {}
    if isinstance(raw, dict):
        mapped: dict[int, Any] = {}
        for key, value in raw.items():
            mapped[int(key)] = value
        return mapped
    if isinstance(raw, list):
        return {index: value for index, value in enumerate(raw) if value is not None}
    raise PipelineError(f"Eurostat extract has invalid {name} mapping")


def _row_major_strides(sizes: list[Any]) -> list[int]:
    strides = [1] * len(sizes)
    for index in range(len(sizes) - 2, -1, -1):
        strides[index] = strides[index + 1] * int(sizes[index + 1])
    return strides


def _parse_year(label: str) -> int:
    try:
        return int(label)
    except ValueError as exc:
        raise PipelineError(
            f"Eurostat extract has invalid year label: {label}"
        ) from exc
