---

description: "Task list for project setup implementation"
---

# Tasks: Project Setup

**Input**: Design documents from `/specs/001-project-setup/`

**Prerequisites**: plan.md (required), spec.md (required for user stories), research.md, data-model.md, contracts/

**Tests**: Included because spec.md FR-018 and the constitution require automated tests for configuration loading and the CLI skeleton.

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

## Path Conventions

- Single project: `src/`, `tests/` at repository root
- Paths follow `specs/001-project-setup/plan.md`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Create the uv project, Python 3.12 pin, and planned folders

- [X] T001 Initialize the packaged uv project in `pyproject.toml` and pin Python 3.12 in `.python-version` with `requires-python = ">=3.12,<3.13"`
- [X] T002 Add runtime dependencies `typer` and `pyyaml`, and dev dependencies `pytest` and `ruff`, then write `uv.lock`
- [X] T003 [P] Create planned folders with `.gitkeep` files: `data/raw/`, `data/raw/cedefop/`, `data/reference/`, `data/processed/`, `data/output/`, `notebooks/`, `src/lmf/`, `src/lmf/sources/`, `tests/`, and `web/`
- [X] T004 [P] Confirm `.gitignore` still excludes `data/raw/cedefop/` and do not add, read, or paste Cedefop raw files

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Package entry point and quality-tool configuration that every story needs

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [X] T005 Create `src/lmf/__init__.py` and a minimal Typer app in `src/lmf/cli.py` so `uv run lmf --help` can start, implementing `data-model.md` `Command-line command.--help`
- [X] T006 Wire the console script `lmf = "lmf.cli:app"` in `pyproject.toml`
- [X] T007 Configure ruff (`E`, `F`, `I`, `UP`, `B`, line length 88) and pytest (`testpaths = ["tests"]`, `--import-mode=importlib`) in `pyproject.toml`
- [X] T008 Run `uv sync --locked` so the `lmf` package from `pyproject.toml` is installed into `.venv/`

**Checkpoint**: Foundation ready - user story implementation can now begin

---

## Phase 3: User Story 1 - Start from a clean checkout (Priority: P1) 🎯 MVP

**Goal**: A maintainer can follow Bulgarian README steps, install the project, and confirm the planned folders exist without transforming raw data

**Independent Test**: From a clean checkout with no local environment already present, follow the README setup steps, then confirm that the required folders exist and that `uv run lmf --help` starts

### Implementation for User Story 1

- [X] T009 [US1] Add Bulgarian setup steps to `README.md` for `uv python install`, `uv sync --locked`, `uv run lmf --help`, `uv run ruff check`, and `uv run pytest`
- [X] T010 [US1] Confirm the planned folders from T003 exist and that this feature has not transformed or overwritten files under `data/raw/`
- [X] T011 [US1] Confirm `git status` leaves files under `data/raw/cedefop/` untracked

**Checkpoint**: User Story 1 should be independently testable as a clean-checkout install and layout check

---

## Phase 4: User Story 2 - Run quality checks and tests (Priority: P2)

**Goal**: A maintainer can run the style check and automated tests and get a clear pass or fail result

**Independent Test**: After install, run `uv run ruff check` and `uv run pytest` and confirm both complete with a pass result on the delivered project

### Tests for User Story 2

- [X] T012 [P] [US2] Add a collection smoke test in `tests/test_quality.py` that imports the installed `lmf` package

### Implementation for User Story 2

- [X] T013 [US2] Make `uv run ruff check` report pass or fail for `src/lmf/` and `tests/`, implementing `data-model.md` `Quality check result.Style check`
- [X] T014 [US2] Make `uv run pytest` discover and run tests under `tests/`, implementing `data-model.md` `Quality check result.Automated tests`

**Checkpoint**: Quality commands run; full suite pass depends on US3 and US4 tests being present

---

## Phase 5: User Story 3 - Load project configuration (Priority: P3)

**Goal**: Load typed settings from root `config.yaml`, including seed, data-folder paths, and later-phase placeholder keys, and stop without inventing values when the file is missing or invalid

**Independent Test**: Load a valid configuration file and confirm the seed, data-folder locations, and later-phase placeholder keys are available; then load a missing or invalid file and confirm the project stops with a readable error

### Tests for User Story 3

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T015 [US3] Add success-path tests in `tests/test_config.py` for `data-model.md` fields `Project configuration.seed`, `Project configuration.data.raw`, `Project configuration.data.reference`, `Project configuration.data.processed`, `Project configuration.data.output`, `Project configuration.models`, `Project configuration.forecast_scenarios`, and `Project configuration.shortage_index`
- [X] T016 [US3] Add failure-path tests in `tests/test_config.py` for `data-model.md` `Configuration load result.Failed`, covering missing file, unreadable file, invalid YAML, missing keys, wrong types, boolean seed, and unknown keys
- [X] T017 [US3] Add a repeated-load test in `tests/test_config.py` for `data-model.md` `Configuration load result.Loaded`

### Implementation for User Story 3

- [X] T018 [US3] Write starter `config.yaml` using `data-model.md` fields `Project configuration.seed`, `Project configuration.data.raw`, `Project configuration.data.reference`, `Project configuration.data.processed`, `Project configuration.data.output`, `Project configuration.models`, `Project configuration.forecast_scenarios`, and `Project configuration.shortage_index`
- [X] T019 [US3] Implement the typed loader in `src/lmf/config.py` for `data-model.md` fields `Project configuration.seed`, `Project configuration.data.raw`, `Project configuration.data.reference`, `Project configuration.data.processed`, `Project configuration.data.output`, `Project configuration.models`, `Project configuration.forecast_scenarios`, `Project configuration.shortage_index`, and `Configuration load result.Loaded`, resolving relative paths against the directory that contains `config.yaml` and not requiring data files to exist
- [X] T020 [US3] Implement stop-and-report errors in `src/lmf/config.py` for `data-model.md` `Configuration load result.Failed`, with no defaulted or invented values

**Checkpoint**: User Story 3 should be independently testable through `tests/test_config.py`

---

## Phase 6: User Story 4 - See the planned command-line workflow (Priority: P4)

**Goal**: Help lists `download`, `process`, `backtest`, `forecast`, `index`, and `export`; unimplemented commands fail clearly; unknown commands point to help

**Independent Test**: Run the command-line help and each skeleton command, and confirm the six planned commands are listed and that unimplemented commands fail clearly

### Tests for User Story 4

> **NOTE: Write these tests FIRST, ensure they FAIL before implementation**

- [X] T021 [US4] Add help tests in `tests/test_cli.py` for `data-model.md` `Command-line command.--help`
- [X] T022 [US4] Add unimplemented-command tests in `tests/test_cli.py` for `data-model.md` fields `Command-line command.download`, `Command-line command.process`, `Command-line command.backtest`, `Command-line command.forecast`, `Command-line command.index`, and `Command-line command.export`
- [X] T023 [US4] Add unknown-command tests in `tests/test_cli.py` for `data-model.md` `Command-line command.unknown command`

### Implementation for User Story 4

- [X] T024 [US4] Register the six stub commands in `src/lmf/cli.py` for `data-model.md` fields `Command-line command.download`, `Command-line command.process`, `Command-line command.backtest`, `Command-line command.forecast`, `Command-line command.index`, and `Command-line command.export`, with English help text that says each command is not yet available
- [X] T025 [US4] Make each stub in `src/lmf/cli.py` report that the command is not yet available and use the failure exits from `data-model.md` fields `Command-line command.download`, `Command-line command.process`, `Command-line command.backtest`, `Command-line command.forecast`, `Command-line command.index`, and `Command-line command.export`, without loading `config.yaml` or touching labour-market data
- [X] T026 [US4] Keep unknown-command handling in `src/lmf/cli.py` aligned with `data-model.md` `Command-line command.unknown command`

**Checkpoint**: User Story 4 should be independently testable through `tests/test_cli.py`

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Quality gates, privacy checks, and quickstart validation across stories

- [X] T027 Confirm delivered source and comments in `src/lmf/` and `tests/` are English
- [X] T028 Run `uv run ruff check` and confirm `data-model.md` `Quality check result.Style check` passes
- [X] T029 Run `uv run pytest` and confirm `data-model.md` `Quality check result.Automated tests` passes
- [X] T030 Run the validation steps in `specs/001-project-setup/quickstart.md`
- [X] T031 Confirm `git status` shows no tracked files under `data/raw/cedefop/` and that `data/raw/` was not transformed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies - can start immediately
- **Foundational (Phase 2)**: Depends on Setup completion - BLOCKS all user stories
- **User Stories (Phase 3+)**: All depend on Foundational phase completion
  - Preferred order is P1 → P2 → P3 → P4 because later stories add tests that US2's full suite run expects
  - US3 and US4 can proceed in parallel after Foundational if needed
- **Polish (Final Phase)**: Depends on all user stories being complete

### User Story Dependencies

- **User Story 1 (P1)**: Can start after Foundational (Phase 2) - No dependencies on other stories
- **User Story 2 (P2)**: Can start after Foundational (Phase 2) - Full suite pass depends on US3 and US4 tests
- **User Story 3 (P3)**: Can start after Foundational (Phase 2) - Independent of CLI stubs
- **User Story 4 (P4)**: Can start after Foundational (Phase 2) - Extends `src/lmf/cli.py` from T005

### Within Each User Story

- Tests (included) MUST be written and FAIL before implementation
- Configuration model before loader
- CLI tests before stub commands
- Story complete before moving to next priority when working sequentially

### Parallel Opportunities

- T003 and T004 can run in parallel after T001
- T015, T016, and T017 can run in parallel
- T021, T022, and T023 can run in parallel
- After Foundational, US3 and US4 can proceed in parallel because they touch different files except the shared test runner

---

## Parallel Example: User Story 3

```bash
# Launch all tests for User Story 3 together:
Task: "Add success-path tests in tests/test_config.py"
Task: "Add failure-path tests in tests/test_config.py"
Task: "Add a repeated-load test in tests/test_config.py"
```

## Parallel Example: User Story 4

```bash
# Launch all tests for User Story 4 together:
Task: "Add help tests in tests/test_cli.py"
Task: "Add unimplemented-command tests in tests/test_cli.py"
Task: "Add unknown-command tests in tests/test_cli.py"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup
2. Complete Phase 2: Foundational
3. Complete Phase 3: User Story 1
4. **STOP and VALIDATE**: Follow the README steps, confirm folders, and start `uv run lmf --help`
5. Continue only after that clean-checkout path works

### Incremental Delivery

1. Complete Setup + Foundational → Foundation ready
2. Add User Story 1 → Test independently → MVP
3. Add User Story 2 → Quality commands run
4. Add User Story 3 → Config loader and tests
5. Add User Story 4 → CLI skeleton and tests
6. Polish: ruff, pytest, and quickstart

### Parallel Team Strategy

This is a one-person v1 project. If a second person helps after Foundational:

1. Developer A: User Story 3 (`config.yaml`, `src/lmf/config.py`, `tests/test_config.py`)
2. Developer B: User Story 4 (`src/lmf/cli.py`, `tests/test_cli.py`)

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- Each user story should be independently completable and testable
- Verify tests fail before implementing
- Run `ruff check` and `pytest` before ticking a task box
- Do not add later-phase modules, the exploration notebook, or the Next.js site in this feature
- Do not invent later-phase config values; leave `models`, `forecast_scenarios`, and `shortage_index` unset
