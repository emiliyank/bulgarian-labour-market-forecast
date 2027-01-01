# Implementation Plan: Data Pipeline

**Branch**: `002-data-pipeline` | **Date**: 2027-01-01 | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

Prepare trusted Bulgaria labour-market inputs for later forecast work. The maintainer downloads the public Eurostat employment extract and the public CLSSI workbook, reads the private local Cedefop files, writes a bilingual occupation reference, and runs `process` to produce separate Eurostat and Cedefop tables, shares, and exploration notes. Missing official values stay missing. Cedefop raw files stay out of Git. Modelling, shortage scoring, and the public site remain out of scope.

## Technical Context

**Language/Version**: Python 3.12, pinned with `.python-version` and `requires-python = ">=3.12,<3.13"`, managed by `uv`.

**Primary Dependencies**: existing `typer` and `pyyaml`; add `pandas`, `numpy`, `httpx`, `openpyxl`, `pyarrow`, and `matplotlib`. Dev group adds `jupyter` beside `pytest` and `ruff`. `statsmodels` waits for the models feature.

**Storage**: Files only. Raw downloads in `data/raw/`, occupation reference in `data/reference/occupations.csv`, processed parquet and exploration outputs in `data/processed/`. No database.

**Testing**: `uv run pytest` and `uv run ruff check`. Unit tests use synthetic fixtures. Cedefop integration checks run only when the private files are present.

**Target Platform**: Local maintainer machine. Current development OS is Windows. Public downloads need network access.

**Project Type**: CLI pipeline plus library modules under `src/lmf/`.

**Performance Goals**: Download and process complete in under 15 minutes on a normal network connection when the private Cedefop files are already present.

**Constraints**: No invented labour-market values; `data/raw/` stays read-only after save; Cedefop and CLSSI raw files stay untracked; Eurostat and Cedefop levels stay separate; every parameter lives in `config.yaml`; seed stays `42`; code and comments in English; official Bulgarian names copied from НСИ.

**Scale/Scope**: One local maintainer. Phase 1.2–1.5 only: Eurostat, Cedefop extract, CLSSI extract, occupation reference, processing, and exploration. 40 occupation groups, current Eurostat span 2011–2025.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Gate | Pre-research | Post-design |
|-----------|------|--------------|-------------|
| I. Open Data, No Invented Values | Missing files or columns stop and report. Missing Eurostat `OC63` values stay null. Raw files stay read-only. | PASS | PASS |
| II. Cedefop Data Stays Private | Private Cedefop files and the raw CLSSI workbook stay ignored. Only derived Bulgaria tables may be kept. | PASS | PASS |
| III. Sources Stay Separate | Eurostat and Cedefop employment levels are written to different tables. No combined level is designed. | PASS | PASS |
| IV. No Forecast Leakage | This feature stores source history and published Cedefop forecast years. It does not fit a forecast model. | PASS | PASS |
| V. Tested, Reproducible Calculations | Parameters live in `config.yaml`. Parser, conversion, share, and failure cases have tests. | PASS | PASS |
| VI. Honest Public Communication | Code and comments in English. No public forecast numbers are published in this feature. | PASS | PASS |
| VII. v1 Stays Small | Adds only the libraries needed for download, parse, parquet, and exploration. No database, site, or model stack. | PASS | PASS |

`jupyter` is a dev tool for the exploration notebook named in `IMPLEMENTATION_PLAN.md`. No unjustified violations.

## Project Structure

### Documentation (this feature)

```text
specs/002-data-pipeline/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md
│   ├── config.md
│   └── processed-tables.md
└── tasks.md             # created later by /speckit-tasks
```

### Source Code (repository root)

```text
bulgarian-labour-market-forecast/
├── config.yaml
├── README.md
├── data/
│   ├── raw/
│   │   ├── eurostat/
│   │   ├── clssi/                 # raw CLSSI workbook; gitignored
│   │   └── cedefop/               # local only; ignored by git
│   ├── reference/
│   │   └── occupations.csv
│   ├── processed/
│   └── output/
├── notebooks/
│   └── 01_explore.ipynb
├── src/lmf/
│   ├── cli.py
│   ├── config.py
│   ├── processing.py
│   └── sources/
│       ├── eurostat.py
│       └── cedefop.py
└── tests/
    ├── test_cli.py
    ├── test_config.py
    ├── test_eurostat.py
    ├── test_cedefop.py
    ├── test_processing.py
    └── fixtures/
```

**Structure Decision**: Follow the `IMPLEMENTATION_PLAN.md` layout. This feature implements `download` and `process`, adds source modules, processing, the occupation reference, the exploration notebook, and tests. Later-phase modules such as `models.py` stay absent.

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

No violations.
