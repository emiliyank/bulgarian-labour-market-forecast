"""Tests for Eurostat download, JSON-stat parsing, flags, and totals."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from lmf.errors import PipelineError
from lmf.processing import process_eurostat
from lmf.sources.download import download_public_file
from lmf.sources.eurostat import parse_eurostat_json

FIXTURE = Path(__file__).parent / "fixtures" / "eurostat_sample.json"
OCCUPATION_CODES = ("11", "25", "63")


def test_parse_keeps_total_and_configured_groups() -> None:
    table = parse_eurostat_json(FIXTURE, OCCUPATION_CODES)
    assert set(table["code"]) == {"TOTAL", "OC11", "OC25", "OC63"}
    assert set(table["year"]) == {2011, 2012}
    assert len(table) == 8
    assert table.duplicated(["code", "year"]).sum() == 0


def test_parse_preserves_break_and_reliability_flags() -> None:
    table = parse_eurostat_json(FIXTURE, OCCUPATION_CODES)
    total_2011 = table[(table["code"] == "TOTAL") & (table["year"] == 2011)].iloc[0]
    oc11_2011 = table[(table["code"] == "OC11") & (table["year"] == 2011)].iloc[0]
    oc25_2012 = table[(table["code"] == "OC25") & (table["year"] == 2012)].iloc[0]
    oc63_2012 = table[(table["code"] == "OC63") & (table["year"] == 2012)].iloc[0]

    assert bool(total_2011["flag_break"]) is True
    assert bool(total_2011["flag_unreliable"]) is False
    assert bool(oc11_2011["flag_break"]) is True
    assert bool(oc25_2012["flag_break"]) is True
    assert bool(oc25_2012["flag_unreliable"]) is True
    assert bool(oc63_2012["flag_unreliable"]) is True
    assert pd.isna(oc63_2012["employed_thousands"])


def test_missing_kept_cell_is_null_logged_and_continues(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    raw_dir = tmp_path / "raw" / "eurostat"
    raw_dir.mkdir(parents=True)
    raw_path = raw_dir / "lfsa_egai2d.json"
    raw_path.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    processed = tmp_path / "processed"
    processed.mkdir()

    with caplog.at_level("INFO"):
        table = process_eurostat(
            raw_path=raw_path,
            processed_dir=processed,
            occupation_codes=OCCUPATION_CODES,
            expected_total={2011: 50.0, 2012: 51.0},
        )

    missing = table[(table["code"] == "OC63") & (table["year"] == 2012)].iloc[0]
    assert pd.isna(missing["employed_thousands"])
    assert "OC63" in caplog.text
    assert "2012" in caplog.text
    output = processed / "employment.parquet"
    assert output.exists()
    saved = pd.read_parquet(output)
    assert pd.isna(
        saved[(saved["code"] == "OC63") & (saved["year"] == 2012)].iloc[0][
            "employed_thousands"
        ]
    )


def test_total_check_uses_configured_official_values(tmp_path: Path) -> None:
    raw_path = tmp_path / "lfsa_egai2d.json"
    raw_path.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    processed = tmp_path / "processed"
    processed.mkdir()
    process_eurostat(
        raw_path=raw_path,
        processed_dir=processed,
        occupation_codes=OCCUPATION_CODES,
        expected_total={2011: 50.0, 2012: 51.0},
    )


def test_revised_total_stops_and_reports(tmp_path: Path) -> None:
    raw_path = tmp_path / "lfsa_egai2d.json"
    raw_path.write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    processed = tmp_path / "processed"
    processed.mkdir()
    with pytest.raises(PipelineError, match="revision"):
        process_eurostat(
            raw_path=raw_path,
            processed_dir=processed,
            occupation_codes=OCCUPATION_CODES,
            expected_total={2011: 49.0, 2012: 51.0},
        )


def test_missing_raw_file_stops(tmp_path: Path) -> None:
    with pytest.raises(PipelineError, match="Eurostat"):
        parse_eurostat_json(tmp_path / "missing.json", OCCUPATION_CODES)


def test_missing_occupation_group_stops(tmp_path: Path) -> None:
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    payload["dimension"]["isco08"]["category"]["index"].pop("OC25")
    path = tmp_path / "incomplete.json"
    path.write_text(json.dumps(payload), encoding="utf-8")
    with pytest.raises(PipelineError, match="OC25"):
        parse_eurostat_json(path, OCCUPATION_CODES)


class _FakeResponse:
    def __init__(self, status_code: int, content: bytes) -> None:
        self.status_code = status_code
        self.content = content


class _FakeClient:
    def __init__(self, response: _FakeResponse) -> None:
        self._response = response

    def __enter__(self) -> _FakeClient:
        return self

    def __exit__(self, *args: object) -> None:
        return None

    def get(self, url: str, headers: dict[str, str] | None = None) -> _FakeResponse:
        return self._response


def test_download_writes_raw_file_and_sidecar(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    payload = FIXTURE.read_bytes()
    monkeypatch.setattr(
        "lmf.sources.download.httpx.Client",
        lambda **kwargs: _FakeClient(_FakeResponse(200, payload)),
    )
    destination = tmp_path / "lfsa_egai2d.json"
    sidecar = download_public_file(
        source="eurostat",
        url="https://example.test/eurostat.json",
        destination=destination,
        timeout_seconds=5,
    )
    assert destination.read_bytes() == payload
    sidecar_path = tmp_path / "lfsa_egai2d.download.json"
    saved = json.loads(sidecar_path.read_text(encoding="utf-8"))
    assert saved["source"] == "eurostat"
    assert saved["url"] == "https://example.test/eurostat.json"
    assert saved["http_status"] == 200
    assert saved["downloaded_at"]
    assert sidecar.http_status == 200
    assert not destination.with_name(destination.name + ".part").exists()


def test_failed_download_does_not_leave_complete_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "lmf.sources.download.httpx.Client",
        lambda **kwargs: _FakeClient(_FakeResponse(503, b"error")),
    )
    destination = tmp_path / "lfsa_egai2d.json"
    with pytest.raises(PipelineError, match="HTTP 503"):
        download_public_file(
            source="eurostat",
            url="https://example.test/eurostat.json",
            destination=destination,
            timeout_seconds=5,
        )
    assert not destination.exists()
    assert not destination.with_name(destination.name + ".part").exists()
