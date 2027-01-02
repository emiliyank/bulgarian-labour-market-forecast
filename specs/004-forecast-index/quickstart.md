# Quickstart: Forecast and Shortage Index

Validation guide for feature `004-forecast-index`. Field rules are in [data-model.md](./data-model.md). Command behaviour is in [contracts/cli.md](./contracts/cli.md). Configuration is in [contracts/config.md](./contracts/config.md). Output tables are in [contracts/outputs.md](./contracts/outputs.md). The public file is in [contracts/forecast-json.md](./contracts/forecast-json.md).

## Prerequisites

- Features `001-project-setup`, `002-data-pipeline`, and `003-models-backtest` completed
- `uv` available on PATH
- Official employment, track histories, and backtest cases already written
- Private Cedefop files present under `data/raw/cedefop/`
- `forecast_scenarios` and `shortage_index` settings present in `config.yaml`

## Setup

From the repository root:

```powershell
uv python install
uv sync --locked
```

## Run forecast, index, and export

```powershell
uv run lmf forecast
uv run lmf index
uv run lmf export
```

Expected outcome:

- each command exits `0`
- Track A shares sum to 1 in every forecast year
- Track B shares sum to 1 in every forecast year
- Track B uses `average`, and the notes record that Track B had no scored horizons 3 to 5
- official `employment.parquet` still stores missing `OC63` as empty
- every baseline outlook has `low80` and `high80`
- low and high scenario mids are labeled as scenarios and have their own 80% low and high values
- 2035 is labeled as a scenario
- shortage labels and confidence exist for both tracks
- `data/output/forecast_v1.json` exists
- a second run with the same seed reproduces the same figures

## Check the Phase 3 gates

Confirm:

- Track A outlooks start from the 2025 Track A 39-group sum
- Track B outlooks start from the 2025 Track B 40-group sum
- occupation outlooks are not multiplied by the Eurostat national total
- Track B ranges for horizons above 2 record the short-horizon substitution
- coverage is recorded for scored horizons and marked unavailable otherwise
- growth ranking uses percent change, and absolute change is also stored
- occupations with fewer than two components are `insufficient_data`
- forced-low confidence applies to unreliable or small series and to Track B `OC63`
- sanity notes explain the 5 largest growth-rate differences, state that the CLSSI comparison is not independent validation, and either compare each track's top 10 with the survey list or record that the list was missing
- the JSON omits `63` from Track A, includes `63` on Track B, and contains no Cedefop raw content

## Failure checks

Confirm these stop with a readable error and invent no official values, outlooks, or labels:

- `forecast` before track histories or backtest cases exist
- `forecast` when `models.track_a_chosen` is missing
- `index` before forecast outputs exist
- `index` when the private job-openings workbook is missing
- `export` before forecast or index outputs exist
- a required `forecast_scenarios` or `shortage_index` key missing

## Quality gates

```powershell
uv run ruff check
uv run pytest
```

Expected outcome: both commands pass. Unit tests use synthetic fixtures and do not need network access.

## Done when

- `uv run lmf forecast && uv run lmf index && uv run lmf export` works
- Track A shares sum to 1 in every year, and Track B shares sum to 1 in every year
- official history still leaves missing `OC63` empty
- two runs with the same seed give identical output
- `uv run ruff check` and `uv run pytest` both pass
