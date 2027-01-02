# Implementation Plan: Forecast and Shortage Index

**Branch**: `004-forecast-index` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Publish two-track employment outlooks for 2026–2035, 80% ranges, a relative shortage index, confidence, sanity notes, and `data/output/forecast_v1.json`. Track A uses its chosen `average` model. Track B also uses `average`, with a recorded statement that Track B had no scored horizons 3 to 5. Each track multiplies its shares by its own 2025 employment sum grown with the Cedefop national growth ratio. Low and high scenarios keep baseline shares and shift only the total path. Shortage ranking uses percent employment change; absolute change is also published. The public site remains out of scope.

Research decisions are in [research.md](./research.md).

## Technical Context

**Language/Version**: Python 3.12, pinned with `.python-version` and `requires-python = ">=3.12,<3.13"`, managed by `uv`.

**Primary Dependencies**: existing `typer`, `pandas`, `numpy`, `pyarrow`, `openpyxl`, and `statsmodels`. No new runtime library.

**Storage**: Files only. Read official and derived processed tables, the occupation reference, and the private job-openings workbook. Write outlook tables, shortage tables, sanity notes, configuration updates, and `data/output/forecast_v1.json`. No database.

**Testing**: `uv run pytest` and `uv run ruff check`. Unit tests use synthetic fixtures. Live forecast, index, and export need the private Cedefop files.

**Target Platform**: Local maintainer machine. Current development OS is Windows.

**Project Type**: CLI pipeline plus library modules under `src/lmf/`.

**Performance Goals**: `uv run lmf forecast`, `index`, and `export` each finish in under 5 minutes on the current extract, including 1,000 range draws and 1,000 confidence runs.

**Constraints**: No invented official values; only the labeled Track B `OC63` fill is allowed; official `employment.parquet` stays unchanged; Cedefop and Eurostat levels stay separate; no leakage past 2025; every parameter lives in `config.yaml`; seed stays `42`; code and comments in English; every published forecast number, including labeled scenario mids, carries an 80% range.

**Scale/Scope**: One local maintainer. Phase 3 only: two-track outlooks, ranges, shortage index, confidence, sanity checks, and JSON export. 39 Track A groups and 40 Track B groups, outlook years 2026–2035.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|-----------|------|--------------|-------------|
| I. Open Data, No Invented Values | Official `OC63` gaps stay empty. Track B fill stays labeled. Scenario gaps are documented assumptions, not official observations. Missing CLSSI or survey values are not invented. | PASS | PASS |
| II. Cedefop Data Stays Private | JSON and notes publish derived Bulgaria results only. Raw Cedefop files stay untracked. | PASS | PASS |
| III. Sources Stay Separate | Cedefop totals contribute a growth ratio only. Replacement and openings stay inside Cedefop. No combined employment level is designed. | PASS | PASS |
| IV. No Forecast Leakage | Outlooks use history through 2025. Track B fill uses `OC63` history through 2025 only. Coverage holds out the tested origin. | PASS | PASS |
| V. Tested, Reproducible Calculations | Parameters live in `config.yaml`. Seed `42` fixes draws. Forecast, rank, confidence, and export calculations have tests. | PASS | PASS |
| VI. Honest Public Communication | Every published forecast number carries an 80% range, including labeled low and high scenario mids. Shortage is relative. 2035 and low/high mids are labeled scenarios. Track B assignment is recorded, not presented as a backtest win. | PASS | PASS |
| VII. v1 Stays Small | Two tracks, simple models, JSON export. No site, machine learning, or database. | PASS | PASS |

The labeled Track B fill is the constitution's explicit exception, not a violation. Scenario mids remain labeled scenarios and carry their own 80% ranges. No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/004-forecast-index/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md
│   ├── config.md
│   ├── outputs.md
│   └── forecast-json.md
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
│   │   ├── occupations.csv
│   │   └── ea_employer_survey_2026.csv   # optional maintainer list
│   ├── processed/
│   │   ├── employment.parquet
│   │   ├── track_a_shares.parquet
│   │   ├── track_b_shares.parquet
│   │   ├── backtest_cases.parquet
│   │   ├── total_paths.parquet
│   │   ├── forecast_track_a.parquet
│   │   ├── forecast_track_b.parquet
│   │   ├── range_coverage.parquet
│   │   ├── shortage_track_a.parquet
│   │   ├── shortage_track_b.parquet
│   │   └── sanity_checks.md
│   └── output/
│       └── forecast_v1.json
├── src/lmf/
│   ├── cli.py
│   ├── config.py
│   ├── models.py
│   ├── backtest.py
│   ├── forecast.py
│   ├── shortage.py
│   ├── export.py
│   └── sources/
└── tests/
    ├── test_cli.py
    ├── test_config.py
    ├── test_forecast.py
    ├── test_shortage.py
    ├── test_export.py
    └── fixtures/
```

**Structure Decision**: Follow the `IMPLEMENTATION_PLAN.md` layout. This feature implements `forecast`, `index`, and `export`, adds `forecast.py`, `shortage.py`, and `export.py`, extends the typed config loader, and writes the public JSON. The public site stays absent.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
