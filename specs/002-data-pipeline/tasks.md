---

description: "Task list for data pipeline implementation"
---

# Tasks: Data Pipeline

**Input**: Design documents from `/specs/002-data-pipeline/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included because spec.md FR-029 and the constitution require automated tests for parsing, conversion, source separation, missing-input failures, and Cedefop privacy.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single project: `src/`, `tests/` at repository root
- Paths follow `specs/002-data-pipeline/plan.md`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add the data-pipeline libraries and folders without touching private Cedefop files

- [x] T001 Add runtime dependencies `pandas`, `numpy`, `httpx`, `openpyxl`, `pyarrow`, and `matplotlib`, add `jupyter` to the uv dev group, and write `uv.lock` from `pyproject.toml`
- [x] T002 [P] Create `data/raw/eurostat/`, `data/raw/clssi/`, and `tests/fixtures/` with `.gitkeep` files
- [x] T003 [P] Confirm `.gitignore` still excludes `data/raw/cedefop/` and the raw CLSSI workbook patterns, and do not add, read, or paste Cedefop raw files
- [x] T004 Run `uv sync --locked` so the updated dependencies from `pyproject.toml` are installed into `.venv/`

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Configuration, download helpers, and shared errors that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Extend `config.yaml` with `sources` and `pipeline` keys from `specs/002-data-pipeline/contracts/config.md`, implementing `data-model.md` `Configuration additions.sources.eurostat.url`, `Configuration additions.sources.clssi.url`, `Configuration additions.sources.cedefop_dir`, `Configuration additions.pipeline.occupation_codes`, `Configuration additions.pipeline.cedefop_country`, `Configuration additions.pipeline.cedefop_small_persons`, `Configuration additions.pipeline.cedefop_sum_tolerance_thousands`, `Configuration additions.pipeline.eurostat_small_thousands`, `Configuration additions.pipeline.jump_pct`, `Configuration additions.pipeline.http_timeout_seconds`, `Configuration additions.pipeline.expected_total.2011`, `Configuration additions.pipeline.expected_total.2025`, and `Configuration additions.pipeline.eurostat_updated`
- [x] T006 Extend the typed loader in `src/lmf/config.py` to require the new `sources` and `pipeline` keys, keep `models`, `forecast_scenarios`, and `shortage_index` as `null`, and reject unknown keys
- [x] T007 Update `tests/test_config.py` for successful load of the new keys and for missing `sources` or `pipeline` failures
- [x] T008 [P] Implement atomic public-file download and sidecar writing in `src/lmf/sources/download.py`, implementing `data-model.md` `Download sidecar.source`, `Download sidecar.url`, `Download sidecar.downloaded_at`, `Download sidecar.http_status`, and `Download sidecar.path`
- [x] T009 [P] Add a stop-and-report pipeline error type in `src/lmf/errors.py` for missing files, columns, and configuration

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Obtain and read Eurostat employment (Priority: P1) 🎯 MVP

**Goal**: Download the official Eurostat Bulgaria employment extract, save it unchanged with a download time, and process it into a flagged employment table

**Independent Test**: Run download, confirm the raw Eurostat file and its download time exist, then process only the Eurostat extract and confirm the 40 groups, the national total, the years, and the quality flags are present with no invented values

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [x] T010 [P] [US1] Add JSON-stat parse, flag, missing-cell, and total-check tests in `tests/test_eurostat.py` using a synthetic fixture under `tests/fixtures/`; missing kept cells must store null, emit a log entry, and allow processing to continue
- [x] T011 [P] [US1] Add download sidecar and failed-download tests in `tests/test_eurostat.py`
- [x] T012 [P] [US1] Update `tests/test_cli.py` so `download` and Eurostat `process` are covered, while `backtest`, `forecast`, `index`, and `export` still fail as unimplemented

### Implementation for User Story 1

- [x] T013 [US1] Implement the JSON-stat 2.0 decoder and Eurostat table builder in `src/lmf/sources/eurostat.py`, implementing `data-model.md` `Eurostat employment observation.code`, `Eurostat employment observation.year`, `Eurostat employment observation.employed_thousands`, `Eurostat employment observation.flag_break`, and `Eurostat employment observation.flag_unreliable`
- [x] T014 [US1] Implement Eurostat download, unchanged raw save to `data/raw/eurostat/lfsa_egai2d.json`, and sidecar write to `data/raw/eurostat/lfsa_egai2d.download.json` in `src/lmf/sources/eurostat.py`
- [x] T015 [US1] Write `data/processed/employment.parquet` from the parsed Eurostat table in `src/lmf/processing.py`, keeping null `employed_thousands` when Eurostat published no value, logging each missing kept code-year, and continuing
- [x] T016 [US1] Wire Eurostat download and Eurostat processing into `src/lmf/cli.py` so `uv run lmf download` and the Eurostat path of `uv run lmf process` load `config.yaml` and exit `0` or `1`
- [x] T017 [US1] Add the synthetic JSON-stat fixture `tests/fixtures/eurostat_sample.json` with no live download requirement
- [x] T018 [US1] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_eurostat.py` and `tests/test_cli.py`

**Checkpoint**: User Story 1 should be independently testable as Eurostat download plus flagged employment processing

---

## Phase 4: User Story 2 - Extract Cedefop figures for Bulgaria without publishing the raw files (Priority: P2)

**Goal**: Inspect the local Cedefop files, extract Bulgaria employment, replacement, education mix, totals, and CLSSI scores, and keep raw Cedefop and CLSSI files out of Git

**Independent Test**: With the local Cedefop files present, run the Cedefop extract and confirm Bulgaria rows for all 40 groups, the unit conversion, the small-cell flag, the documented replacement period, and that version control still ignores the raw Cedefop files

### Tests for User Story 2

- [x] T019 [P] [US2] Add Cedefop unit-conversion, small-cell, forecast-flag, missing-file, and sum-to-total tests in `tests/test_cedefop.py` using synthetic workbooks under `tests/fixtures/`
- [x] T020 [P] [US2] Add CLSSI extract and missing-group tests in `tests/test_cedefop.py` using a synthetic workbook under `tests/fixtures/`
- [x] T021 [P] [US2] Add `git check-ignore` tests in `tests/test_cedefop.py` for `data/raw/cedefop/` and the raw CLSSI workbook path

### Implementation for User Story 2

- [x] T022 [US2] Inspect local files in `data/raw/cedefop/` and record tables, columns, years, country labels, the undocumented extra file, the occupation-code comparison, and replacement timing in `README.md`, without pasting raw values
- [x] T023 [US2] Implement the Cedefop Bulgaria extract in `src/lmf/sources/cedefop.py`, implementing `data-model.md` `Cedefop occupation employment.code`, `Cedefop occupation employment.year`, `Cedefop occupation employment.employed_thousands`, `Cedefop occupation employment.is_forecast`, `Cedefop occupation employment.flag_small`, `Cedefop replacement demand.code`, `Cedefop replacement demand.year`, `Cedefop replacement demand.period_start`, `Cedefop replacement demand.period_end`, `Cedefop replacement demand.replacement_thousands`, `Cedefop replacement demand.is_forecast`, `Cedefop replacement demand.flag_small`, `Cedefop education mix.code`, `Cedefop education mix.year`, `Cedefop education mix.qualification`, `Cedefop education mix.employed_thousands`, `Cedefop education mix.is_forecast`, `Cedefop education mix.flag_small`, `Cedefop total employment.year`, `Cedefop total employment.employed_thousands`, and `Cedefop total employment.is_forecast`
- [x] T024 [US2] Write `data/processed/cedefop_occupations.parquet`, `data/processed/cedefop_replacement.parquet`, `data/processed/cedefop_education.parquet`, and `data/processed/cedefop_total.parquet` from `src/lmf/processing.py`
- [x] T025 [US2] Implement CLSSI download to `data/raw/clssi/` and Bulgaria extract in `src/lmf/sources/cedefop.py`, implementing `data-model.md` `CLSSI score.code`, `CLSSI score.name_en`, `CLSSI score.skill_group`, `CLSSI score.lsi`, `CLSSI score.lsi_components`, `CLSSI score.lsi1`, `CLSSI score.lsi2`, and `CLSSI score.lsi3`
- [x] T026 [US2] Write `data/processed/cedefop_clssi.parquet` from `src/lmf/processing.py` and record CLSSI coverage, including any missing groups, in `README.md`
- [x] T027 [US2] Wire CLSSI into `download` and Cedefop plus CLSSI extract into `process` in `src/lmf/cli.py`
- [x] T028 [US2] Add synthetic Cedefop and CLSSI fixtures under `tests/fixtures/` that do not contain real private source values
- [x] T029 [US2] Add an integration check in `tests/test_cedefop.py` that runs only when `data/raw/cedefop/` is present and otherwise skips
- [x] T030 [US2] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_cedefop.py`

**Checkpoint**: User Story 2 should be independently testable as a private Cedefop extract plus CLSSI extract, with raw files still untracked

---

## Phase 5: User Story 3 - Keep a bilingual occupation reference (Priority: P3)

**Goal**: Create the 40-row occupation reference with official Bulgarian names copied from НСИ, everyday names, and example professions

**Independent Test**: Open the occupation reference and confirm it has exactly 40 rows, the required fields, official Bulgarian names, everyday names, and 3 to 6 example professions per group

### Tests for User Story 3

- [x] T031 [P] [US3] Add occupation-reference validation tests in `tests/test_processing.py` for row count, required fields, and missing-file failure

### Implementation for User Story 3

- [x] T032 [US3] Create `data/reference/occupations.csv` by copying official Bulgarian names from the НСИ НКПД-2011 publication and writing everyday names and example professions by hand, implementing `data-model.md` `Occupation reference.code`, `Occupation reference.name_en`, `Occupation reference.name_bg_official`, `Occupation reference.name_bg_simple`, `Occupation reference.major_group`, and `Occupation reference.example_professions`
- [x] T033 [US3] Implement the occupation-reference loader in `src/lmf/processing.py` that stops if `data/reference/occupations.csv` or a required field is missing
- [x] T034 [US3] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_processing.py`

**Checkpoint**: User Story 3 should be independently testable by reading `data/reference/occupations.csv`

---

## Phase 6: User Story 4 - Process employment into analysis-ready tables (Priority: P4)

**Goal**: Run full `process` to write shares, explain the Eurostat total gap, keep sources separate, and produce exploration notes and a series chart

**Independent Test**: Run download and process on a checkout that already holds the private Cedefop files, then confirm the processed Eurostat table, the 40-group shares, the documented total-versus-sum gap, the separate Cedefop tables, and the exploration notes

### Tests for User Story 4

- [x] T035 [P] [US4] Add share-sum, incomplete-year, gap, source-separation, and raw-file-unchanged tests in `tests/test_processing.py`

### Implementation for User Story 4

- [x] T036 [US4] Implement 40-group share calculation in `src/lmf/processing.py` and write `data/processed/employment_shares.parquet`, implementing `data-model.md` `Occupation share.code`, `Occupation share.year`, and `Occupation share.share`. Do not write share rows for years with a null kept employment value.
- [x] T037 [US4] Compare the 40-group Eurostat sum with `TOTAL` and write the gap explanation to `data/processed/exploration.md` from `src/lmf/processing.py`
- [x] T038 [US4] Write small, unreliable, jumpy, missing-cell, and break-flag notes to `data/processed/exploration.md` and the marked series chart to `data/processed/eurostat_series.png` from `src/lmf/processing.py`
- [x] T039 [US4] Complete `uv run lmf process` in `src/lmf/cli.py` so it requires the Eurostat raw file, CLSSI raw file, local Cedefop files, and `data/reference/occupations.csv`, writes only separate source tables, and leaves raw files unchanged
- [x] T040 [US4] Add `notebooks/01_explore.ipynb` as a maintainer view over the processed tables in `data/processed/`
- [x] T041 [US4] Run `uv run lmf download` and `uv run lmf process` on a checkout that already holds `data/raw/cedefop/`, then confirm the Phase 1 data gates in `specs/002-data-pipeline/quickstart.md`
- [x] T042 [US4] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_processing.py`

**Checkpoint**: User Stories 1–4 should now support the full download and process workflow

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, remaining CLI behaviour, privacy, and the feature quality gates

- [x] T043 Update `README.md` with English maintainer notes for `uv run lmf download` and `uv run lmf process`, keeping the existing Bulgarian setup steps
- [x] T044 Update `tests/test_cli.py` so help text describes implemented `download` and `process`, and `backtest`, `forecast`, `index`, and `export` still exit `1` as unimplemented
- [x] T045 Confirm `git status` shows no tracked files under `data/raw/cedefop/` and no tracked raw CLSSI workbook
- [x] T046 Run the validation scenarios in `specs/002-data-pipeline/quickstart.md`
- [x] T047 Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/`
- [x] T048 Tick the completed Phase 1.2–1.5 boxes in `IMPLEMENTATION_PLAN.md` only after the quickstart gates and quality checks pass

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - User Story 1 can start after Foundational
  - User Story 2 can start after Foundational; full `download` of CLSSI lands here
  - User Story 3 can start after Foundational and does not need forecast results
  - User Story 4 needs US1, US2, and US3 outputs before full `process` can succeed
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Independently testable with local Cedefop files; extends `download` and `process`
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Independently testable by reading `data/reference/occupations.csv`
- **User Story 4 (P4)**: Depends on US1, US2, and US3 because full `process` needs Eurostat tables, Cedefop extracts, and the occupation reference

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Source modules before CLI wiring
- Core implementation before end-to-end process
- Story complete before moving to the next priority, except US3 which may proceed in parallel with US1 or US2

### Parallel Opportunities

- T002 and T003 can run in parallel
- T008 and T009 can run in parallel after T005–T007
- T010, T011, and T012 can run in parallel
- T019, T020, and T021 can run in parallel
- After Foundational, US3 can proceed in parallel with US1 or US2 because it only writes `data/reference/occupations.csv`
- T031 can run in parallel with US1 or US2 tests

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Add JSON-stat parse, flag, missing-cell, and total-check tests in tests/test_eurostat.py"
Task: "Add download sidecar and failed-download tests in tests/test_eurostat.py"
Task: "Update tests/test_cli.py so download and Eurostat process are covered"
```

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together:
Task: "Add Cedefop unit-conversion, small-cell, forecast-flag, missing-file, and sum-to-total tests in tests/test_cedefop.py"
Task: "Add CLSSI extract and missing-group tests in tests/test_cedefop.py"
Task: "Add git check-ignore tests in tests/test_cedefop.py"
```

## Parallel Example: User Story 3

```bash
# Occupation reference work can start after Foundational, in parallel with US1 or US2:
Task: "Add occupation-reference validation tests in tests/test_processing.py"
Task: "Create data/reference/occupations.csv by copying official Bulgarian names from the НСИ НКПД-2011 publication"
```

## Parallel Example: User Story 4

```bash
# After US1–US3, start the processing tests, then implement shares and exploration:
Task: "Add share-sum, incomplete-year, gap, source-separation, and raw-file-unchanged tests in tests/test_processing.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test Eurostat download and flagged employment processing independently
5. Demo the raw Eurostat file, sidecar, and `data/processed/employment.parquet`

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Eurostat MVP
3. Add User Story 2 → Test independently → Cedefop and CLSSI extracts
4. Add User Story 3 → Test independently → occupation reference
5. Add User Story 4 → Test independently → full `download` and `process`
6. Polish → README, privacy check, quickstart, ruff, and pytest

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done:
   - Developer A: User Story 1
   - Developer B: User Story 2
   - Developer C: User Story 3
3. User Story 4 starts after US1, US2, and US3 are complete

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Do not commit, upload, or paste files from `data/raw/cedefop/` or the raw CLSSI workbook
- Do not invent missing Eurostat `OC63` values or missing CLSSI scores
- Keep Eurostat and Cedefop employment levels in separate processed files
- Run `uv run ruff check` and `uv run pytest` before ticking a task box
- Stop at any checkpoint to validate story independently
