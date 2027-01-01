# Implementation Plan: Models and Backtest

**Branch**: `003-models-backtest` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Choose one share model per public track. The maintainer builds Track A shares for the 39 groups other than `OC63` and Track B shares for all 40 groups after a labeled `OC63` carry-forward, fits `naive`, `linear_trend`, `damped_trend`, and `average`, and runs a rolling backtest on origins 2016–2024. Official Eurostat employment stays unchanged. Track B scores only official complete 40-group years. On the current extract, Track A can complete model choice and Track B choice stops because horizons 3 to 5 have no official scores. Forecast outlooks, shortage labels, and the public site remain out of scope.

## Technical Context

**Language/Version**: Python 3.12, pinned with `.python-version` and `requires-python = ">=3.12,<3.13"`, managed by `uv`.

**Primary Dependencies**: existing `typer`, `pandas`, `numpy`, and `pyarrow`; add `statsmodels` for linear trend and damped Holt forecasts.

**Storage**: Files only. Read official `data/processed/employment.parquet`. Write derived track tables, backtest outputs, README notes, and chosen-model settings in `config.yaml`. No database.

**Testing**: `uv run pytest` and `uv run ruff check`. Unit tests use synthetic fixtures and do not need Cedefop files or network access.

**Target Platform**: Local maintainer machine. Current development OS is Windows.

**Project Type**: CLI pipeline plus library modules under `src/lmf/`.

**Performance Goals**: `uv run lmf backtest` recreates both comparison tables in under 5 minutes on the current 15-year extract.

**Constraints**: No invented official values; only the labeled Track B `OC63` fill is allowed; official `employment.parquet` stays unchanged; no leakage past the origin; Track A and Track B shares stay separate; every parameter lives in `config.yaml`; seed stays `42`; code and comments in English; README model-choice notes may be English.

**Scale/Scope**: One local maintainer. Phase 2 only: two track histories, four share models, two-track rolling backtest, and one model choice per track. 39 Track A groups and 40 Track B groups, years 2011–2025.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|-----------|------|--------------|-------------|
| I. Open Data, No Invented Values | Official `OC63` gaps stay empty. Track B fill is labeled, traceable, and kept out of the official table and `data/raw/`. | PASS | PASS |
| II. Cedefop Data Stays Private | Backtest does not read or publish Cedefop raw files. | PASS | PASS |
| III. Sources Stay Separate | Share models use Eurostat-derived tracks only. No combined employment level is designed. | PASS | PASS |
| IV. No Forecast Leakage | Origins train only on years up to the origin. Track B fill at an origin uses only `OC63` history up to that origin. | PASS | PASS |
| V. Tested, Reproducible Calculations | Parameters live in `config.yaml`. Track, model, score, leakage, and choice calculations have tests. | PASS | PASS |
| VI. Honest Public Communication | Code and comments in English. No public forecast numbers are published in this feature. README records if `naive` is chosen. | PASS | PASS |
| VII. v1 Stays Small | Adds `statsmodels` and four simple share models. No machine learning, site, or database. | PASS | PASS |

The labeled Track B fill is the constitution's explicit exception, not a violation. No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/003-models-backtest/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md
│   ├── config.md
│   └── backtest-tables.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
bulgarian-labour-market-forecast/
├── config.yaml
├── README.md
├── data/
│   ├── raw/
│   ├── reference/
│   ├── processed/
│   │   ├── employment.parquet
│   │   ├── track_a_shares.parquet
│   │   ├── track_b_employment.parquet
│   │   ├── track_b_shares.parquet
│   │   ├── backtest_cases.parquet
│   │   ├── backtest_unavailable.parquet
│   │   ├── backtest_summary.parquet
│   │   └── model_choice.md
│   └── output/
├── src/lmf/
│   ├── cli.py
│   ├── config.py
│   ├── processing.py
│   ├── models.py
│   ├── backtest.py
│   └── sources/
└── tests/
    ├── test_cli.py
    ├── test_config.py
    ├── test_models.py
    ├── test_backtest.py
    └── fixtures/
```

**Structure Decision**: Follow the `IMPLEMENTATION_PLAN.md` layout. This feature implements `backtest`, adds `models.py` and `backtest.py`, extends the typed config loader, and writes derived track and comparison tables. `forecast.py`, `shortage.py`, and `export.py` stay absent.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
