# Quickstart: Project Setup

Validation guide for feature `001-project-setup`. Implementation details belong in later task and implement steps. Field rules are in [data-model.md](./data-model.md). Interface rules are in [contracts/cli.md](./contracts/cli.md) and [contracts/config.md](./contracts/config.md).

## Prerequisites

- Git checkout of this repository
- `uv` available on PATH
- Network access sufficient to install Python 3.12 and the locked dependencies

The Bulgarian setup steps in `README.md` are the maintainer-facing copy of this flow.

## Setup

From the repository root:

```powershell
uv python install
uv sync --locked
```

Expected outcome: a local environment using Python 3.12, with the `lmf` command available through `uv run`.

## Confirm layout and privacy rules

Confirm these folders exist:

- `data/raw/`
- `data/reference/`
- `data/processed/`
- `data/output/`
- `notebooks/`
- `src/lmf/`
- `tests/`
- `web/`

Then run:

```powershell
git status
```

Expected outcome: files under `data/raw/cedefop/` are untracked. This feature has not transformed files in `data/raw/`.

## Confirm the CLI skeleton

```powershell
uv run lmf --help
uv run lmf download
uv run lmf not-a-command
```

Expected outcomes:

- `--help` exits `0` and lists `download`, `process`, `backtest`, `forecast`, `index`, and `export`
- `download` reports that the command is not yet available and exits `1`
- `not-a-command` reports an unknown command, points to help, and exits `2`

Repeat the unimplemented-command check for the other five pipeline commands.

## Confirm configuration loading

A valid root `config.yaml` loads the seed, data-folder paths, and later-phase placeholder keys. See [contracts/config.md](./contracts/config.md).

Also confirm these failures stop with a readable error and do not invent values:

- `config.yaml` missing
- `config.yaml` unreadable or invalid YAML
- `seed` missing or not an integer
- a required data-folder key or later-phase placeholder key missing

## Quality gates

```powershell
uv run ruff check
uv run pytest
```

Expected outcome: both commands pass on the delivered project. The test suite covers successful config load, config failure cases, CLI help, and unimplemented-command behaviour.

## README check

Open `README.md` and confirm it contains Bulgarian steps to install the project, run the style check and tests, and invoke the command-line interface.

## Done when

- Clean-checkout setup completes from the README steps
- Planned folders are present
- CLI help and failure behaviour match the CLI contract
- Config load and failure behaviour match the configuration contract
- `uv run ruff check` and `uv run pytest` both pass
