"""Command-line interface for the labour market forecast pipeline."""

from __future__ import annotations

import logging
from pathlib import Path

import typer

from lmf.backtest import run_backtest
from lmf.config import ConfigError, load_config
from lmf.errors import PipelineError
from lmf.export import run_export
from lmf.forecast import run_forecast
from lmf.processing import (
    calculate_shares,
    load_occupation_reference,
    process_cedefop,
    process_clssi,
    process_eurostat,
    write_exploration,
)
from lmf.shortage import run_index
from lmf.sources.cedefop import download_clssi, find_clssi_raw
from lmf.sources.eurostat import EUROSTAT_RAW_NAME, download_eurostat

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

app = typer.Typer(
    help="Bulgarian labour market forecast pipeline.",
    no_args_is_help=True,
)

COMMANDS = (
    "download",
    "process",
    "backtest",
    "forecast",
    "index",
    "export",
)


def _fail(message: str) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(code=1)


@app.command(help="Download the public Eurostat and CLSSI source files.")
def download() -> None:
    try:
        config = load_config()
        download_eurostat(
            url=config.sources.eurostat_url,
            raw_dir=config.data.raw,
            timeout_seconds=config.pipeline.http_timeout_seconds,
        )
        download_clssi(
            url=config.sources.clssi_url,
            raw_dir=config.data.raw,
            timeout_seconds=config.pipeline.http_timeout_seconds,
        )
    except (ConfigError, PipelineError) as exc:
        _fail(str(exc))
    typer.echo("Download complete.")


@app.command(help="Process saved source files into analysis-ready tables.")
def process() -> None:
    try:
        config = load_config()
        raw_path = config.data.raw / "eurostat" / EUROSTAT_RAW_NAME
        load_occupation_reference(
            config.data.reference / "occupations.csv",
            config.pipeline.occupation_codes,
        )
        employment = process_eurostat(
            raw_path=raw_path,
            processed_dir=config.data.processed,
            occupation_codes=config.pipeline.occupation_codes,
            expected_total=config.pipeline.expected_total,
        )
        process_cedefop(
            cedefop_dir=config.sources.cedefop_dir,
            processed_dir=config.data.processed,
            occupation_codes=config.pipeline.occupation_codes,
            country=config.pipeline.cedefop_country,
            small_persons=config.pipeline.cedefop_small_persons,
            sum_tolerance_thousands=config.pipeline.cedefop_sum_tolerance_thousands,
        )
        process_clssi(
            raw_path=find_clssi_raw(config.data.raw),
            processed_dir=config.data.processed,
            occupation_codes=config.pipeline.occupation_codes,
        )
        shares = calculate_shares(employment, config.pipeline.occupation_codes)
        shares.to_parquet(
            config.data.processed / "employment_shares.parquet", index=False
        )
        write_exploration(
            employment=employment,
            shares=shares,
            processed_dir=config.data.processed,
            occupation_codes=config.pipeline.occupation_codes,
            small_thousands=config.pipeline.eurostat_small_thousands,
            jump_pct=config.pipeline.jump_pct,
        )
    except (ConfigError, PipelineError) as exc:
        _fail(str(exc))
    typer.echo("Process complete.")


@app.command(
    help=(
        "Run the two-track rolling backtest, write comparison tables, "
        "and record model choice or a stop."
    )
)
def backtest() -> None:
    try:
        config_path = Path("config.yaml")
        config = load_config(config_path)
        run_backtest(
            config,
            config_path=config_path,
            readme_path=Path("README.md"),
            choose_models=True,
        )
    except (ConfigError, PipelineError) as exc:
        _fail(str(exc))
    typer.echo("Backtest complete.")


@app.command(
    help=(
        "Build two-track employment outlooks, 80% ranges, and coverage results."
    )
)
def forecast() -> None:
    try:
        config_path = Path("config.yaml")
        config = load_config(config_path)
        run_forecast(
            config,
            config_path=config_path,
            readme_path=Path("README.md"),
        )
    except (ConfigError, PipelineError) as exc:
        _fail(str(exc))
    typer.echo("Forecast complete.")


@app.command(
    help=(
        "Calculate the relative shortage index, confidence, and sanity-check notes."
    )
)
def index() -> None:
    try:
        config = load_config()
        run_index(config)
    except (ConfigError, PipelineError) as exc:
        _fail(str(exc))
    typer.echo("Index complete.")


@app.command(help="Export the versioned public forecast JSON file.")
def export() -> None:
    try:
        config = load_config()
        run_export(config)
    except (ConfigError, PipelineError) as exc:
        _fail(str(exc))
    typer.echo("Export complete.")
