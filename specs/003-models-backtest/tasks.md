---

description: "Task list for models and backtest implementation"
---

# Tasks: Models and Backtest

**Input**: Design documents from `/specs/003-models-backtest/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included because spec.md FR-034 and the constitution require automated tests for track construction, the four models, scoring, leakage, model choice, and missing-input failures.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single project: `src/`, `tests/` at repository root
- Paths follow `specs/003-models-backtest/plan.md`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add `statsmodels` and keep the existing project layout

- [X] T001 Add runtime dependency `statsmodels` to `pyproject.toml` and write `uv.lock`
- [X] T002 Run `uv sync --locked` so `statsmodels` from `pyproject.toml` is installed into `.venv/`
- [X] T003 [P] Confirm `.gitignore` still excludes `data/raw/cedefop/` and do not add, read, or paste Cedefop raw files

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Typed `models` settings and a synthetic official-employment fixture that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T004 Replace `models: null` in `config.yaml` with the mapping in `specs/003-models-backtest/contracts/config.md`, implementing `data-model.md` `Configuration additions.models.candidates`, `Configuration additions.models.damped_phi`, `Configuration additions.models.origins`, `Configuration additions.models.horizons`, `Configuration additions.models.selection_horizons`, `Configuration additions.models.break_years`, `Configuration additions.models.share_sum_tolerance`, `Configuration additions.models.mase_guard`, `Configuration additions.models.track_a_chosen`, and `Configuration additions.models.track_b_chosen`
- [X] T005 Extend the typed loader in `src/lmf/config.py` to require the `models` mapping, keep `forecast_scenarios` and `shortage_index` as `null`, reject unknown keys, and allow null chosen-model fields before the first choice
- [X] T006 Update `tests/test_config.py` for successful load of the `models` mapping and for missing inner `models` keys, invalid `damped_phi`, and unknown-key failures
- [X] T007 [P] Add a synthetic official-employment fixture helper in `tests/fixtures/` that writes `employment.parquet` with `TOTAL`, the 40 groups, published flags, and nullable `OC63` cells, without using live Eurostat or Cedefop files

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Build two share tracks and forecast them with simple models (Priority: P1) 🎯 MVP

**Goal**: Build Track A and Track B share histories from official Eurostat employment, then fit and forecast with the four share models

**Independent Test**: Build both track histories from the official employment table, fit each model on each track, request a forecast for a stated horizon, and confirm that the expected number of positive shares is returned, that those shares sum to 1, that official missing `OC63` values stay empty, and that repeating the same fit gives the same shares

### Tests for User Story 1

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T008 [P] [US1] Add Track A share, Track B labeled-fill, official-table protection, first-year fill failure, and share-sum tests in `tests/test_models.py` using the synthetic fixture from `tests/fixtures/`
- [X] T009 [P] [US1] Add `naive`, `linear_trend`, `damped_trend`, `average`, rescaling, invalid-share, and repeat-forecast tests in `tests/test_models.py`

### Implementation for User Story 1

- [X] T010 [US1] Implement Track A and Track B history builders in `src/lmf/models.py`, reading official `data/processed/employment.parquet` without rewriting it, writing `data/processed/track_a_shares.parquet`, `data/processed/track_b_employment.parquet`, and `data/processed/track_b_shares.parquet`, and implementing `data-model.md` `Track A share history.code`, `Track A share history.year`, `Track A share history.employed_thousands`, `Track A share history.share`, `Track B employment history.code`, `Track B employment history.year`, `Track B employment history.employed_thousands`, `Track B employment history.filled`, `Track B employment history.filled_from_year`, `Track B share history.code`, `Track B share history.year`, `Track B share history.employed_thousands`, `Track B share history.share`, `Track B share history.filled`, and `Track B share history.filled_from_year`
- [X] T011 [US1] Implement the common fit/forecast interface and the four models in `src/lmf/models.py`: last observed share, OLS on log share, Holt damped trend on log share with `models.damped_phi`, and the average of the three share forecasts, then rescale each track so its shares sum to 1 within `models.share_sum_tolerance`
- [X] T012 [US1] Stop and report the track, code, and year in `src/lmf/models.py` when a needed share is missing, zero, or negative, or when a converted share is not positive; do not invent a replacement share
- [X] T013 [US1] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_models.py` and `tests/test_config.py`

**Checkpoint**: User Story 1 should be independently testable as track construction plus four share-model forecasts

---

## Phase 4: User Story 2 - Run a two-track rolling backtest without leakage (Priority: P2)

**Goal**: Run origins 2016–2024 on both tracks, score only allowed actuals, and write comparison tables without using future data

**Independent Test**: Run the backtest on both track histories, confirm that each origin used only years up to that origin, confirm Track A and Track B scoring rules, confirm that filled Track B actuals are not scored, and confirm that altering a post-origin value does not change the origin fill, history, or forecast

### Tests for User Story 2

- [X] T014 [P] [US2] Add origin-only training, origin-limited Track B fill, Track A scoring, Track B official-only scoring, unavailable filled actuals, MAE/MASE, zero-denominator guard, leakage, and missing-input tests in `tests/test_backtest.py`
- [X] T015 [P] [US2] Update `tests/test_cli.py` so `backtest` is an available command, missing `employment.parquet` exits `1`, and `forecast`, `index`, and `export` still fail as unimplemented

### Implementation for User Story 2

- [X] T016 [US2] Implement origin-limited Track B fill and rolling forecasts in `src/lmf/backtest.py` for `models.origins` and `models.horizons`, training only on years up to each origin and rebuilding Track B from official employment with year `<= origin`
- [X] T017 [US2] Write scored and unavailable cases from `src/lmf/backtest.py` to `data/processed/backtest_cases.parquet` and `data/processed/backtest_unavailable.parquet`, implementing `data-model.md` `Backtest case.track`, `Backtest case.origin`, `Backtest case.horizon`, `Backtest case.target_year`, `Backtest case.model`, `Backtest case.code`, `Backtest case.forecast_share`, `Backtest case.actual_share`, `Backtest case.abs_error_pp`, `Backtest case.mase`, `Backtest case.mase_guarded`, `Backtest case.crosses_break`, `Unavailable backtest case.track`, `Unavailable backtest case.origin`, `Unavailable backtest case.horizon`, `Unavailable backtest case.target_year`, and `Unavailable backtest case.reason`
- [X] T018 [US2] Write `data/processed/backtest_summary.parquet` from `src/lmf/backtest.py`, implementing `data-model.md` `Accuracy summary.track`, `Accuracy summary.model`, `Accuracy summary.horizon`, `Accuracy summary.code`, `Accuracy summary.n_scored`, `Accuracy summary.mae_pp`, and `Accuracy summary.mean_mase`, with MAE in percentage points and MASE guarded as `models.mase_guard`
- [X] T019 [US2] Wire `backtest` in `src/lmf/cli.py` so `uv run lmf backtest` loads `config.yaml`, builds track histories, writes comparison tables, exits `0` on success, and exits `1` on missing inputs without inventing official values or scores
- [X] T020 [US2] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_backtest.py`, `tests/test_cli.py`, and `tests/test_models.py`

**Checkpoint**: User Stories 1 and 2 should both work; backtest comparison tables can be recreated independently of model-choice write-back

---

## Phase 5: User Story 3 - Choose one model per track and record why (Priority: P3)

**Goal**: Choose one model per track from horizons 3–5 mean MASE, or record a stop, then write the decision to configuration and README notes

**Independent Test**: From completed comparison tables, confirm that each track either has one chosen model or a recorded stop, that configuration names any chosen model, that the README states both decisions and the reasons, and that the break-year checks are recorded

### Tests for User Story 3

- [X] T021 [P] [US3] Add model-choice, naive-fallback, tie-break, Track B stop, break-year sensitivity, jump-check, config write-back, and finished `backtest` CLI tests in `tests/test_backtest.py` and `tests/test_cli.py`

### Implementation for User Story 3

- [X] T022 [US3] Implement per-track model choice in `src/lmf/backtest.py` using mean MASE on `models.selection_horizons`, choosing `naive` unless another candidate is strictly better, applying the simpler-model tie-break, and stopping a track with no horizons 3–5 scores
- [X] T023 [US3] Implement the break-year sensitivity comparison and the totals-versus-shares jump check in `src/lmf/backtest.py` using `models.break_years`, recording a sensitivity stop when fewer than one scored horizons 3–5 case remains
- [X] T024 [US3] Write `data/processed/model_choice.md` and English README notes from `src/lmf/backtest.py`, implementing `data-model.md` `Model choice record.Track A decision`, `Model choice record.Track B decision`, `Model choice record.Same model`, `Model choice record.Selection window`, `Model choice record.Break-year sensitivity`, `Model choice record.Jump check`, and `Model choice record.Reasons`
- [X] T025 [US3] Write completed chosen-model names from `src/lmf/backtest.py` into `config.yaml` `models.track_a_chosen` and `models.track_b_chosen`, leaving a stopped track's chosen-model field null, and extend `src/lmf/cli.py` so `uv run lmf backtest` also runs model choice, writes `data/processed/model_choice.md` and README notes, and still exits `0` when Track B choice stops
- [X] T026 [US3] Run `uv run ruff check` on `src/` and `tests/`, then run `uv run pytest` against `tests/test_backtest.py` and `tests/test_config.py`

**Checkpoint**: All user stories should now be independently functional; each track has a chosen model or a recorded stop

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: README run notes, quickstart validation, and full quality gates

- [X] T027 [P] Add English README notes in `README.md` for `uv run lmf backtest`, the two track histories, and the rule that official `OC63` gaps stay empty
- [X] T028 Run the validation steps in `specs/003-models-backtest/quickstart.md`, including a second `uv run lmf backtest` that reproduces the same comparison figures
- [X] T029 Confirm `data/processed/employment.parquet` still stores missing `OC63` as empty, filled Track B cells stay out of `data/raw/`, and no Cedefop raw file is tracked
- [X] T030 Run `uv run ruff check` and `uv run pytest` on the delivered project
- [X] T031 Confirm `forecast`, `index`, and `export` in `src/lmf/cli.py` still report that they are not yet available
- [X] T032 Time `uv run lmf backtest` on the current extract and confirm it recreates both comparison tables in under 5 minutes, matching the performance goal in `specs/003-models-backtest/plan.md`
- [X] T033 Confirm `src/lmf/models.py`, `src/lmf/backtest.py`, `src/lmf/config.py`, and `src/lmf/cli.py` use type hints on the new calculation and command functions, as required by the constitution

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - User Story 1 can start after Foundational
  - User Story 2 needs User Story 1 track histories and models
  - User Story 3 needs User Story 2 comparison tables
- **Polish (Final Phase)**: Depends on all desired user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Depends on User Story 1 track histories and models; independently testable through `backtest` comparison tables
- **User Story 3 (P3)**: Depends on User Story 2 scored cases; independently testable from completed comparison tables

### Within Each User Story

- Tests MUST be written and FAIL before implementation
- Track tables and models before backtest
- Backtest scoring before model choice
- Core implementation before CLI wiring
- Run `uv run ruff check` and `uv run pytest` before ticking a task box
- Story complete before moving to next priority

### Parallel Opportunities

- T003 can run in parallel with T001–T002 after Setup starts
- T007 can run in parallel with T004–T006
- T008 and T009 can run in parallel
- T014 and T015 can run in parallel
- T027 can run in parallel with later polish checks after US3

---

## Parallel Example: User Story 1

```bash
# Launch all tests for User Story 1 together:
Task: "Add Track A share, Track B labeled-fill, official-table protection, first-year fill failure, and share-sum tests in tests/test_models.py"
Task: "Add naive, linear_trend, damped_trend, average, rescaling, invalid-share, and repeat-forecast tests in tests/test_models.py"
```

## Parallel Example: User Story 2

```bash
# Launch all tests for User Story 2 together:
Task: "Add origin-only training, origin-limited Track B fill, Track A scoring, Track B official-only scoring, unavailable filled actuals, MAE/MASE, zero-denominator guard, leakage, and missing-input tests in tests/test_backtest.py"
Task: "Update tests/test_cli.py so backtest is an available command"
```

## Parallel Example: User Story 3

```bash
# After US2 comparison tables exist:
Task: "Add model-choice, naive-fallback, tie-break, Track B stop, break-year sensitivity, jump-check, and config write-back tests in tests/test_backtest.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational (CRITICAL - blocks all stories)
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Build both track histories and forecast with all four models
5. Demo `data/processed/track_a_shares.parquet`, `data/processed/track_b_employment.parquet`, and `data/processed/track_b_shares.parquet`

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → track histories and share models
3. Add User Story 2 → Test independently → two-track rolling backtest
4. Add User Story 3 → Test independently → model choice or recorded stop
5. Polish → README, quickstart, official-table check, ruff, and pytest

### Parallel Team Strategy

This feature is planned for one maintainer. If more than one person is available:

1. Team completes Setup + Foundational together
2. User Story 1 is completed first because later stories need the tracks and models
3. User Story 2 follows User Story 1
4. User Story 3 follows User Story 2

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Do not rewrite official `data/processed/employment.parquet` or fill `OC63` there
- Do not score filled Track B `OC63` actuals
- Do not invent a Track B model when horizons 3–5 have no scored cases
- Keep Track A shares and Track B shares in separate tables
- Run `uv run ruff check` and `uv run pytest` before ticking a task box
- Stop at any checkpoint to validate story independently
