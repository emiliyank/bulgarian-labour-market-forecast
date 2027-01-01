# Quickstart: Models and Backtest

Validation guide for feature `003-models-backtest`. Field rules are in [data-model.md](./data-model.md). Command behaviour is in [contracts/cli.md](./contracts/cli.md). Configuration is in [contracts/config.md](./contracts/config.md). Output tables are in [contracts/backtest-tables.md](./contracts/backtest-tables.md).

## Prerequisites

- Features `001-project-setup` and `002-data-pipeline` completed
- `uv` available on PATH
- Official `data/processed/employment.parquet` already written by `process`
- `models` settings present in `config.yaml`

`backtest` does not need the private Cedefop files.

## Setup

From the repository root:

```powershell
uv python install
uv sync --locked
```

## Run the backtest

```powershell
uv run lmf backtest
```

Expected outcome:

- exit `0`
- Track A and Track B history tables exist
- scored cases, unavailable cases, and summary tables exist
- official `employment.parquet` still stores missing `OC63` as empty
- every filled Track B `OC63` cell is flagged and names the copied published year
- Track A shares sum to 1 for all 39 groups in every year
- Track B shares sum to 1 for all 40 groups in every year
- a second run reproduces the same comparison figures

## Check the Phase 2 gates

Confirm:

- origins 2016–2024 and horizons 1–5 appear in the comparison
- Track B unscored years are listed as unavailable and are not scored against filled `OC63` actuals
- on the current extract, Track B scored cases are only those whose target year is 2018
- Track A receives one chosen model in `config.yaml` if horizons 3–5 have scored cases
- Track B model choice stops on the current extract, `models.track_b_chosen` stays null, and the stop is recorded
- README notes record both track decisions, whether they chose the same model, the break-year sensitivity result, and the totals-versus-shares jump check
- later commands `forecast`, `index`, and `export` still report that they are not yet available

On the current extract, Track B has no scored cases in horizons 3 to 5. Record that stop and leave `models.track_b_chosen` null. Do not invent a Track B model.

## Failure checks

Confirm these stop with a readable error and invent no official values or scores:

- `backtest` before `process` has written official employment
- a required `models` configuration key missing
- a share that is missing, zero, or negative when a log-share model is fitted

## Quality gates

```powershell
uv run ruff check
uv run pytest
```

Expected outcome: both commands pass. Unit tests use synthetic fixtures and do not need Cedefop files or network access.

## Done when

- `uv run lmf backtest` recreates both comparison tables
- `uv run lmf backtest` finishes in under 5 minutes on the current extract
- official `employment.parquet` still stores missing `OC63` as empty
- every filled Track B `OC63` cell is flagged and traceable to the copied year
- Track A has a chosen model, or a recorded stop if horizons 3–5 cannot be scored
- Track B has a chosen model, or a recorded stop if horizons 3–5 cannot be scored
- the maintainer can explain in two sentences why each completed track choice was made
- `uv run ruff check` and `uv run pytest` both pass
