"""Command-line interface for the labour market forecast pipeline."""

from __future__ import annotations

import typer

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


def _not_yet_available(command: str) -> None:
    typer.echo(f"The '{command}' command is not yet available.", err=True)
    raise typer.Exit(code=1)


@app.command(help="Download source data. Not yet available.")
def download() -> None:
    _not_yet_available("download")


@app.command(help="Process downloaded data. Not yet available.")
def process() -> None:
    _not_yet_available("process")


@app.command(help="Run the rolling backtest. Not yet available.")
def backtest() -> None:
    _not_yet_available("backtest")


@app.command(help="Build the employment forecast. Not yet available.")
def forecast() -> None:
    _not_yet_available("forecast")


@app.command(help="Calculate the shortage index. Not yet available.")
def index() -> None:
    _not_yet_available("index")


@app.command(help="Export forecast JSON. Not yet available.")
def export() -> None:
    _not_yet_available("export")
