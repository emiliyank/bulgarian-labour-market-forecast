# Quickstart: Data Pipeline

Validation guide for feature `002-data-pipeline`. Field rules are in [data-model.md](./data-model.md). Command behaviour is in [contracts/cli.md](./contracts/cli.md). Configuration is in [contracts/config.md](./contracts/config.md). Processed outputs are in [contracts/processed-tables.md](./contracts/processed-tables.md).

## Prerequisites

- Feature `001-project-setup` completed
- `uv` available on PATH
- Network access to Eurostat and the public CLSSI file
- Local private Cedefop files already present in `data/raw/cedefop/`
- `data/reference/occupations.csv` completed with official Bulgarian names

A public clean checkout will not contain the private Cedefop files. Full `process` needs those local files.

## Setup

From the repository root:

```powershell
uv python install
uv sync --locked
```

## Download public sources

```powershell
uv run lmf download
```

Expected outcome:

- exit `0`
- `data/raw/eurostat/lfsa_egai2d.json` exists and is unchanged JSON from Eurostat
- a download sidecar records the Eurostat URL and time
- the CLSSI workbook is saved under `data/raw/clssi/`
- `git status` still shows no Cedefop raw files and no CLSSI raw workbook

## Process

```powershell
uv run lmf process
```

Expected outcome:

- exit `0`
- processed Eurostat, share, Cedefop, education, replacement, total, and CLSSI tables exist
- exploration notes and the series chart exist
- raw files are unchanged
- Eurostat and Cedefop employment levels are in separate files

## Check the Phase 1 data gates

Confirm:

- Eurostat processed table covers `TOTAL` and the 40 groups for 2011–2025, with no duplicate code-year pairs
- `TOTAL` is 2962.2 in 2011 and 2921.1 in 2025 on the current official extract
- published `b` and `u` flags are present
- `OC63` missing years are stored as null, logged by code and year, and not filled; process still exits `0`
- shares exist for years where all 40 groups have values, and those shares sum to 1; years with a missing kept value have no share rows
- Cedefop employment and replacement load for all 40 codes
- README records Cedefop file structure, the undocumented extra file, the occupation-code comparison, the yearly replacement timing, and CLSSI coverage
- occupation reference has 40 rows with official Bulgarian names and 3–6 example professions
- later commands `backtest`, `forecast`, `index`, and `export` still report that they are not yet available

## Failure checks

Confirm these stop with a readable error and invent no values:

- `process` before `download`
- `process` with the private Cedefop folder missing
- `process` with `occupations.csv` missing
- a required `sources` or `pipeline` configuration key missing

## Quality gates

```powershell
uv run ruff check
uv run pytest
```

Expected outcome: both commands pass. Unit tests use synthetic fixtures. Cedefop integration checks run only when the private files are present.

## Done when

- `uv run lmf download` and `uv run lmf process` succeed on a checkout that already holds the private Cedefop files
- Phase 1 data checks above pass
- no Cedefop raw file is in Git
- `uv run ruff check` and `uv run pytest` both pass
