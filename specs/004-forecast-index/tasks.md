---

description: "Task list for forecast and shortage index implementation"
---

# Tasks: Forecast and Shortage Index

**Input**: Design documents from `/specs/004-forecast-index/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included because spec.md FR-039 and the constitution require automated tests for outlooks, ranges, shortage ranks, confidence, export, and missing-input failures.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single project: `src/`, `tests/` at repository root
- Paths follow `specs/004-forecast-index/plan.md`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Keep the existing project layout and add the Phase 3 module files

- [X] T001 Run `uv sync --locked` so the existing runtime dependencies in `pyproject.toml` are installed into `.venv/`
- [X] T002 [P] Confirm `.gitignore` still excludes `data/raw/cedefop/` and do not add, read, or paste Cedefop raw files except the later openings-test read of `data/raw/cedefop/Job_openings_occupation.xlsx`
- [X] T003 [P] Create module stubs `src/lmf/forecast.py`, `src/lmf/shortage.py`, and `src/lmf/export.py` with English docstrings and type-hinted placeholders

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Typed forecast and shortage settings, plus synthetic fixtures that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Replace `forecast_scenarios: null` and `shortage_index: null` in `config.yaml` with the mappings in `specs/004-forecast-index/contracts/config.md`, implementing `data-model.md` `forecast_scenarios.origin_year`, `forecast_scenarios.outlook_years`, `forecast_scenarios.scenario_year`, `forecast_scenarios.n_draws`, `forecast_scenarios.interval_low`, `forecast_scenarios.interval_high`, `forecast_scenarios.low_annual_gap`, `forecast_scenarios.high_annual_gap`, `forecast_scenarios.low_assumption`, `forecast_scenarios.high_assumption`, `shortage_index.growth_start_year`, `shortage_index.growth_end_year`, `shortage_index.replacement_start_year`, `shortage_index.replacement_end_year`, `shortage_index.min_components`, `shortage_index.n_confidence_runs`, `shortage_index.confidence_high`, `shortage_index.confidence_medium`, `shortage_index.openings_rel_tolerance`, `shortage_index.survey_path`, and `shortage_index.education_year`
- [X] T005 Extend the typed loader in `src/lmf/config.py` to require the `forecast_scenarios` and `shortage_index` mappings, reject unknown keys, and keep the existing `models` mapping
- [X] T006 Update `tests/test_config.py` for successful load of the new mappings and for missing inner keys, invalid numeric settings, and unknown-key failures
- [X] T007 [P] Add synthetic fixture helpers in `tests/fixtures/` that write official employment, Track A and Track B histories, backtest cases, Cedefop totals, occupation employment, replacement, education, CLSSI scores, and an occupation reference, without using live Eurostat files or pasting Cedefop raw contents

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Produce two-track employment outlooks with 80% ranges (Priority: P1) 🎯 MVP

**Goal**: Produce Track A and Track B outlooks for 2026–2035, with baseline 80% ranges, labeled scenario mids with their own 80% ranges, and a recorded Track B average assignment

**Independent Test**: Run forecast on the processed histories, confirm yearly outlooks and ranges for every occupation on both tracks, confirm Track B uses average and records that it had no scored horizons 3 to 5, confirm shares still sum to 1, confirm official missing `OC63` values stay empty, and confirm a second run with the same seed returns the same outlooks

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T008 [P] [US1] Add track-total, Cedefop growth-ratio, scenario-path, official-table protection, and Track B average-assignment tests in `tests/test_forecast.py` using the synthetic fixtures from `tests/fixtures/`
- [X] T009 [P] [US1] Add share-forecast, rescaling, 80% range, scenario-mid 80% range, horizon-scaling, Track B range-substitution, coverage hold-out on actual later shares, non-positive draw, missing Track A model, and repeat-forecast tests in `tests/test_forecast.py`

### Implementation for User Story 1

- [X] T010 [US1] Implement total-path construction in `src/lmf/forecast.py`, writing `data/processed/total_paths.parquet` and implementing `data-model.md` `Total employment path.path`, `Total employment path.scenario`, `Total employment path.year`, `Total employment path.employed_thousands`, and `Total employment path.growth_multiplier`
- [X] T011 [US1] Implement Track A and Track B share forecasts, baseline employment, scenario mids, and 80% ranges in `src/lmf/forecast.py`, writing `data/processed/forecast_track_a.parquet` and `data/processed/forecast_track_b.parquet` and implementing `data-model.md` `Track outlook.track`, `Track outlook.code`, `Track outlook.year`, `Track outlook.share`, `Track outlook.mid`, `Track outlook.low80`, `Track outlook.high80`, `Track outlook.low_scenario`, `Track outlook.low_scenario_low80`, `Track outlook.low_scenario_high80`, `Track outlook.high_scenario`, `Track outlook.high_scenario_low80`, `Track outlook.high_scenario_high80`, `Track outlook.scenario_label`, `Track outlook.range_source_horizon`, `Track outlook.range_scaled`, and `Track outlook.range_substituted`
- [X] T012 [US1] Implement the hold-out coverage check in `src/lmf/forecast.py`, writing `data/processed/range_coverage.parquet` and implementing `data-model.md` `Coverage result.track`, `Coverage result.horizon`, `Coverage result.n_scored`, `Coverage result.n_inside`, `Coverage result.coverage`, and `Coverage result.status`
- [X] T013 [US1] Write the Track B average assignment into `config.yaml` `models.track_b_chosen` and record in `README.md` that Track B had no scored horizons 3 to 5; leave official `data/processed/employment.parquet` unchanged
- [X] T014 [US1] Wire `forecast` in `src/lmf/cli.py` so `uv run lmf forecast` loads `config.yaml`, writes the outlook tables, exits `0` on success, and exits `1` on missing inputs without inventing official values
- [X] T015 [US1] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_forecast.py` and `tests/test_config.py`

**Checkpoint**: User Story 1 should be independently testable as two-track outlooks with ranges

---

## Phase 4: User Story 2 - Calculate a relative shortage index and confidence (Priority: P2)

**Goal**: Produce a relative shortage index, label, and confidence for each occupation on both tracks

**Independent Test**: Run index after forecast, confirm ranks stay inside each track, confirm the two-component minimum, confirm label thirds and confidence thresholds, confirm the forced-low rules, and confirm a second run with the same seed returns the same labels

### Tests for User Story 2

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T016 [P] [US2] Add percent-growth ranking, published absolute change, yearly replacement-rate, openings, within-track rank, two-component minimum, and label-third tests in `tests/test_shortage.py`
- [X] T017 [P] [US2] Add confidence-threshold, forced-low, missing CLSSI score, missing survey-list, openings-mismatch, and repeat-index tests in `tests/test_shortage.py`

### Implementation for User Story 2

- [X] T018 [US2] Implement growth, replacement, imbalance, openings, ranks, index, and labels in `src/lmf/shortage.py`, writing `data/processed/shortage_track_a.parquet` and `data/processed/shortage_track_b.parquet` and implementing `data-model.md` `Shortage result.track`, `Shortage result.code`, `Shortage result.growth_pct`, `Shortage result.growth_abs_thousands`, `Shortage result.replacement_rate`, `Shortage result.imbalance`, `Shortage result.growth_rank`, `Shortage result.replacement_rank`, `Shortage result.imbalance_rank`, `Shortage result.index`, `Shortage result.label`, and `Shortage result.openings_thousands`
- [X] T019 [US2] Implement 1,000-run confidence and the forced-low rules in `src/lmf/shortage.py`, implementing `data-model.md` `Shortage result.confidence`, `Shortage result.confidence_share`, and `Shortage result.forced_low`
- [X] T020 [US2] Write `data/processed/sanity_checks.md` from `src/lmf/shortage.py`, covering the five largest growth-rate differences, the non-independent CLSSI comparison, each track's top-10 survey comparison or a missing-list statement, the openings comparison, and the hand-review rule
- [X] T021 [US2] Wire `index` in `src/lmf/cli.py` so `uv run lmf index` loads `config.yaml`, writes shortage tables and sanity notes, exits `0` on success, and exits `1` on missing forecast or Cedefop inputs without inventing scores
- [X] T022 [US2] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_shortage.py` and `tests/test_forecast.py`

**Checkpoint**: User Stories 1 and 2 should both work independently, with US2 reading US1 outlooks

---

## Phase 5: User Story 3 - Check the results and export one public results file (Priority: P3)

**Goal**: Export one versioned public results file that the later site can read

**Independent Test**: Run the sanity checks and export, confirm the recorded comparisons, confirm the public file contains both tracks with ranges and confidence, confirm Track B is named as using average with the recorded horizons 3 to 5 stop, confirm official `OC63` gaps stay empty, and confirm a second run with the same seed returns the same public figures

### Tests for User Story 3

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T023 [P] [US3] Add public-file structure, Track A `OC63` omission, Track B fill flags, baseline ranges, labeled scenario mids with 80% ranges, official empty `OC63` history, Cedefop-privacy, missing-input, and repeat-export tests in `tests/test_export.py`

### Implementation for User Story 3

- [X] T024 [US3] Implement JSON export in `src/lmf/export.py`, writing `data/output/forecast_v1.json` from the occupation reference, official history, Track B filled history, outlooks, and shortage results, following `specs/004-forecast-index/contracts/forecast-json.md`
- [X] T025 [US3] Wire `export` in `src/lmf/cli.py` so `uv run lmf export` loads `config.yaml`, writes the public file, exits `0` on success, and exits `1` on missing forecast or index outputs without inventing public values
- [X] T026 [US3] Update `tests/test_cli.py` so `forecast`, `index`, and `export` are available commands and missing inputs exit `1`
- [X] T027 [US3] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_export.py`, `tests/test_cli.py`, and `tests/test_shortage.py`

**Checkpoint**: All user stories should now be independently functional

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, live validation, and quality gates

- [X] T028 [P] Add English README notes in `README.md` for `uv run lmf forecast`, `uv run lmf index`, and `uv run lmf export`, including the Track B average assignment and the rule that official `OC63` gaps stay empty
- [X] T029 Run the validation steps in `specs/004-forecast-index/quickstart.md`, including a second `forecast`, `index`, and `export` run that reproduces the same figures
- [X] T030 Confirm `data/processed/employment.parquet` still stores missing `OC63` as empty, filled Track B cells stay out of `data/raw/`, and no Cedefop raw file is tracked
- [X] T031 Run `uv run ruff check` and `uv run pytest` on the delivered project
- [X] T032 Time `uv run lmf forecast`, `uv run lmf index`, and `uv run lmf export` on the current extract and confirm each finishes in under 5 minutes, matching `specs/004-forecast-index/plan.md`
- [X] T033 Confirm `src/lmf/forecast.py`, `src/lmf/shortage.py`, `src/lmf/export.py`, `src/lmf/config.py`, and `src/lmf/cli.py` use type hints on the new calculation and command functions

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - User Story 2 needs User Story 1 outlooks
  - User Story 3 needs User Story 1 outlooks and User Story 2 shortage results
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Depends on User Story 1 outlook tables; independently testable with synthetic forecast fixtures
- **User Story 3 (P3)**: Depends on User Story 1 and User Story 2 outputs; independently testable with synthetic outlook and shortage fixtures

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Path and outlook tables before CLI wiring
- Core implementation before integration
- Story complete before moving to next priority

### Parallel Opportunities

- T002 and T003 can run in parallel after T001
- T007 can run in parallel with T004–T006
- T008 and T009 can run in parallel
- T016 and T017 can run in parallel
- T028 can run in parallel with later polish checks after the stories exist

---

## Parallel Example: User Story 1

```bash
# Launch User Story 1 tests together:
Task: "Add track-total, Cedefop growth-ratio, scenario-path, official-table protection, and Track B average-assignment tests in tests/test_forecast.py"
Task: "Add share-forecast, rescaling, 80% range, scenario-mid 80% range, horizon-scaling, Track B range-substitution, coverage hold-out on actual later shares, non-positive draw, missing Track A model, and repeat-forecast tests in tests/test_forecast.py"
```

## Parallel Example: User Story 2

```bash
# Launch User Story 2 tests together:
Task: "Add percent-growth ranking, published absolute change, yearly replacement-rate, openings, within-track rank, two-component minimum, and label-third tests in tests/test_shortage.py"
Task: "Add confidence-threshold, forced-low, missing CLSSI score, missing survey-list, openings-mismatch, and repeat-index tests in tests/test_shortage.py"
```

## Parallel Example: User Story 3

```bash
# Launch User Story 3 tests:
Task: "Add public-file structure, Track A OC63 omission, Track B fill flags, baseline ranges, labeled scenario mids with 80% ranges, official empty OC63 history, Cedefop-privacy, missing-input, and repeat-export tests in tests/test_export.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Test User Story 1 independently
5. Demo the two-track outlooks and ranges if ready

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → Demo outlooks and ranges
3. Add User Story 2 → Test independently → Demo shortage labels and confidence
4. Add User Story 3 → Test independently → Demo the public results file
5. Each story adds value without breaking previous stories

### Parallel Team Strategy

With multiple developers:

1. Team completes Setup + Foundational together
2. Once Foundational is done, User Story 1 starts first because later stories read its outlooks
3. After User Story 1, User Story 2 can proceed; User Story 3 waits for shortage results

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Commit after each task or logical group
- Stop at any checkpoint to validate story independently
- Avoid: vague tasks, same file conflicts, cross-story dependencies that break independence
- Constrained fields from `specs/004-forecast-index/data-model.md` are cited on the implementing tasks

## Phase 7: Convergence

- [X] T034 Label every low and high scenario mid as a scenario in `data/processed/forecast_track_a.parquet`, `data/processed/forecast_track_b.parquet`, and `data/output/forecast_v1.json`, including years 2026–2034, and update `tests/test_forecast.py` and `tests/test_export.py` so they require that labeling per FR-009 (partial)
- [X] T035 Keep `uv run lmf index` successful when `data/reference/ea_employer_survey_2026.csv` is unreadable: stop only the survey comparison, record that stop in `data/processed/sanity_checks.md`, and add a test for the unreadable-list path per FR-036 (partial)
- [X] T036 Add automated tests in `tests/test_shortage.py` for confidence high/medium/low thresholds and for the 1-digit openings comparison, including a material mismatch above the configured 0.10 tolerance per FR-039 (partial)
- [X] T037 Explain each of the five largest 2025–2035 growth-rate differences in `data/processed/sanity_checks.md` with occupation-specific reasons per FR-027 (partial)
- [X] T038 Record in `data/processed/range_coverage.parquet` or the forecast notes that Track B scored-horizon coverage is unavailable when hold-out leaves no remaining origin errors, without borrowing Track A errors per SC-007 (partial)

## Phase 8: Convergence

- [X] T039 Record in `data/processed/sanity_checks.md` when the CLSSI imbalance component is not published separately, continue `uv run lmf index` with the remaining components, and add a test for that path per FR-020 (partial)
- [X] T040 Stop `uv run lmf index` when `data/reference/occupations.csv` is missing or unreadable, without inventing occupation names, and add a test for that stop per FR-036 (partial)
- [X] T041 Use `shortage_index.min_components` from `config.yaml` in confidence reweighting in `src/lmf/shortage.py` instead of a hardcoded `2` per FR-035 (partial)
