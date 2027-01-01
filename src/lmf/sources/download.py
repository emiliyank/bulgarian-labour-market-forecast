"""Atomic public-file download and sidecar writing."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import httpx

from lmf.errors import PipelineError


@dataclass(frozen=True, slots=True)
class DownloadSidecar:
    source: str
    url: str
    downloaded_at: str
    http_status: int
    path: str


def download_public_file(
    *,
    source: str,
    url: str,
    destination: Path,
    timeout_seconds: float,
    user_agent: str = "lmf-data-pipeline/0.1",
) -> DownloadSidecar:
    """Download a public file atomically and write a sidecar beside it."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    part_path = destination.with_name(destination.name + ".part")
    sidecar_path = destination.with_name(destination.stem + ".download.json")

    try:
        with httpx.Client(follow_redirects=True, timeout=timeout_seconds) as client:
            response = client.get(url, headers={"User-Agent": user_agent})
    except httpx.HTTPError as exc:
        _cleanup_part(part_path)
        raise PipelineError(f"Download failed for {source}: {exc}") from exc

    if response.status_code != 200:
        _cleanup_part(part_path)
        raise PipelineError(
            f"Download failed for {source}: HTTP {response.status_code} from {url}"
        )
    if not response.content:
        _cleanup_part(part_path)
        raise PipelineError(f"Download failed for {source}: empty response from {url}")

    try:
        part_path.write_bytes(response.content)
        part_path.replace(destination)
    except OSError as exc:
        _cleanup_part(part_path)
        raise PipelineError(
            f"Download failed for {source}: could not save file"
        ) from exc

    sidecar = DownloadSidecar(
        source=source,
        url=url,
        downloaded_at=datetime.now(UTC).replace(microsecond=0).isoformat(),
        http_status=response.status_code,
        path=str(destination),
    )
    sidecar_path.write_text(
        json.dumps(
            {
                "source": sidecar.source,
                "url": sidecar.url,
                "downloaded_at": sidecar.downloaded_at,
                "http_status": sidecar.http_status,
                "path": sidecar.path,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return sidecar


def _cleanup_part(part_path: Path) -> None:
    if part_path.exists():
        part_path.unlink()
