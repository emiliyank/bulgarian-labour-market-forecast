# Implementation Plan: Project Setup

**Branch**: `001-project-setup` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Prepare a reproducible Python project so later data work can start from a clean checkout. The maintainer gets the planned folder layout, a `uv`-managed Python 3.12 environment, ruff and pytest, a typed `config.yaml` loader, a Typer CLI skeleton named `lmf`, and Bulgarian README setup steps. Later-phase libraries, data ingest, models, and the public site stay out of this feature.

## Technical Context

**Language/Version**: Python 3.12, pinned with `.python-version` and `requires-python = ">=3.12,<3.13"`, managed by `uv`.

**Primary Dependencies**: `typer` for the CLI; `pyyaml` for `config.yaml`. Dev group: `pytest`, `ruff`. Later-phase libraries from the constitution stack are added when those features start.

**Storage**: Files only. Root `config.yaml`. No database.

**Testing**: `uv run pytest` and `uv run ruff check`.

**Target Platform**: Local maintainer machine. Current development OS is Windows. Clean-checkout install uses the README steps.

**Project Type**: CLI pipeline skeleton plus library modules under `src/lmf/`.

**Performance Goals**: Clean-checkout install and folder confirmation in under 15 minutes. Config load and CLI help complete locally without a separate service.

**Constraints**: No invented labour-market values; `data/raw/` stays read-only; Cedefop ignore rules stay in force; every parameter lives in `config.yaml`; seed is fixed at `42`; later-phase placeholders stay `null`; unimplemented CLI commands exit `1`; code and comments in English; README setup steps in Bulgarian.

**Scale/Scope**: One local maintainer. Phase 1.1 only: project, folders, quality tools, config loader, CLI skeleton, README setup steps.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|-----------|------|--------------|-------------|
| I. Open Data, No Invented Values | No labour-market values invented. Missing config stops and reports. Later-phase placeholders stay unset. `data/raw/` is not transformed. | PASS | PASS |
| II. Cedefop Data Stays Private | Existing ignore rules remain. No Cedefop files added, read, or published. | PASS | PASS |
| III. Sources Stay Separate | No employment data loaded or combined. | PASS | PASS |
| IV. No Forecast Leakage | No forecasts or backtests implemented. | PASS | PASS |
| V. Tested, Reproducible Calculations | `config.yaml`, fixed seed, type hints, pytest, and `ruff check` are in the design. | PASS | PASS |
| VI. Honest Public Communication | Code and comments in English. README setup steps in Bulgarian. No public forecast numbers. | PASS | PASS |
| VII. v1 Stays Small | Constitution stack plus PyYAML, which is required to read `config.yaml`. No pydantic, database, accounts, or site. Later-phase libraries wait. | PASS | PASS |

PyYAML is the only addition beyond the named stack. It is justified because the constitution requires `config.yaml` and Python 3.12 has no standard-library YAML parser. No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/001-project-setup/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md
│   └── config.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
bulgarian-labour-market-forecast/
├── .python-version
├── pyproject.toml
├── uv.lock
├── config.yaml
├── README.md
├── IMPLEMENTATION_PLAN.md
├── data/
│   ├── raw/
│   │   └── cedefop/          # local only; ignored by git
│   ├── reference/
│   ├── processed/
│   └── output/
├── notebooks/
├── src/lmf/
│   ├── __init__.py
│   ├── cli.py
│   ├── config.py
│   └── sources/
├── tests/
│   ├── test_config.py
│   └── test_cli.py
└── web/
```

**Structure Decision**: Follow the `IMPLEMENTATION_PLAN.md` layout. This feature creates the folders, `src/lmf/cli.py`, `src/lmf/config.py`, tests, `config.yaml`, and the uv project files. Later-phase modules such as `models.py`, `forecast.py`, and the exploration notebook are added by later features. Empty tracked folders use `.gitkeep`.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
