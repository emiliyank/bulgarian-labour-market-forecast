# Feature Specification: Project Setup

**Feature Branch**: `001-project-setup`

**Created**: 2026-12-31

**Status**: Draft

**Input**: User description: "001-project-setup uv project, folder structure, ruff, pytest, config loader, CLI skeleton"

## Clarifications

### Session 2027-01-01

- Q: Which settings must the first project configuration file require before the loader will accept it? → A: Require the random seed, data-folder locations, and placeholder keys for later phases
- Q: Must this feature add written setup steps that a new maintainer can follow from a clean checkout? → A: Yes, add the setup steps to the project README
- Q: In which language should the new setup steps in the project README be written? → A: Write the new setup steps in Bulgarian, matching the current README

## User Scenarios & Testing *(mandatory)*

This feature prepares the development workspace for the Bulgarian labour market forecast. The primary user is the project maintainer, who needs a reproducible project, a stable folder layout, quality checks, a configuration loader, and a command-line skeleton before any data work begins. Later phases depend on this foundation. This feature does not download, process, model, or publish labour-market data.

### User Story 1 - Start from a clean checkout (Priority: P1)

A maintainer clones the repository and, using the setup steps in the project README, obtains a working project with the agreed folder layout. They can confirm that the project is installed and that the planned places for raw data, reference data, processed data, outputs, source code, tests, notebooks, and the future site exist.

**Why this priority**: Every later phase needs a reproducible project and a known layout. Without this, data work cannot start.

**Independent Test**: From a clean checkout with no local environment already present, follow the README setup steps, then confirm that the required folders exist and that the project can be invoked.

**Acceptance Scenarios**:

1. **Given** a clean checkout of the repository, **When** the maintainer installs the project using the setup steps in the project README, **Then** the install completes without requiring hand-edited environment files.
2. **Given** a successful install, **When** the maintainer inspects the repository, **Then** the folders for raw data, reference data, processed data, outputs, source code, tests, notebooks, and the future site are present.
3. **Given** a successful install, **When** the maintainer asks the project for help or version information, **Then** the project responds without an unhandled error.
4. **Given** the repository after setup, **When** the maintainer inspects version-control status, **Then** files under the Cedefop raw-data folder remain untracked.
5. **Given** the delivered source and comments, **When** a reviewer reads them, **Then** they are in English.
6. **Given** setup has completed, **When** the maintainer inspects the raw-data folder, **Then** this feature has not transformed or overwritten any raw download.
7. **Given** the completed setup, **When** the maintainer opens the project README, **Then** it contains Bulgarian steps to install the project, run the style check and tests, and invoke the command-line interface.

---

### User Story 2 - Run quality checks and tests (Priority: P2)

A maintainer runs the project's style check and automated tests before treating any setup task as done. Both checks finish with a clear pass or fail result. The initial test suite covers the configuration loader and the command-line skeleton.

**Why this priority**: The constitution requires a style check and a passing test suite before a task box is ticked. Quality gates must exist before later calculation work.

**Independent Test**: After install, run the style check and the test suite and confirm both complete with a pass result on the delivered project.

**Acceptance Scenarios**:

1. **Given** a successfully installed project, **When** the maintainer runs the style check, **Then** the check completes and reports no issues in the delivered source and tests.
2. **Given** a successfully installed project, **When** the maintainer runs the automated tests, **Then** the suite completes and every test passes.
3. **Given** a source file that violates the project's style rules, **When** the maintainer runs the style check, **Then** the check fails and names the problem.

---

### User Story 3 - Load project configuration (Priority: P3)

A maintainer keeps every project parameter in one configuration file, including the random seed, the data-folder locations, and placeholder keys for later phases. The project loads that file into typed settings. If the file is missing or a required setting is absent or invalid, the project stops and reports the problem instead of inventing a value.

**Why this priority**: Later calculations must be reproducible. The constitution requires every parameter to live in the configuration file and the random seed to be fixed.

**Independent Test**: Load a valid configuration file and confirm the seed, data-folder locations, and later-phase placeholder keys are available; then load a missing or invalid file and confirm the project stops with a readable error.

**Acceptance Scenarios**:

1. **Given** a valid configuration file at the project root, **When** the maintainer or a later command loads configuration, **Then** the random seed, the data-folder locations, and the later-phase placeholder keys are available as typed values.
2. **Given** the configuration file is missing, **When** configuration is loaded, **Then** the project stops and reports that the file is missing.
3. **Given** the configuration file is present but the random seed is missing or not a valid integer, **When** configuration is loaded, **Then** the project stops and reports the invalid setting.
4. **Given** the same valid configuration file, **When** configuration is loaded twice, **Then** both loads return the same settings.
5. **Given** the configuration file is present but a required data-folder location or later-phase placeholder key is missing, **When** configuration is loaded, **Then** the project stops and reports the missing setting.

---

### User Story 4 - See the planned command-line workflow (Priority: P4)

A maintainer opens the command-line interface and sees the planned pipeline commands: download, process, backtest, forecast, index, and export. Help text lists those commands. Invoking a command that later phases have not yet implemented reports that the command is not yet available and does not crash.

**Why this priority**: Later phases attach real work to these commands. The skeleton must exist now so the public workflow is stable, even though the commands do not yet perform data work.

**Independent Test**: Run the command-line help and each skeleton command, and confirm the six planned commands are listed and that unimplemented commands fail clearly.

**Acceptance Scenarios**:

1. **Given** a successfully installed project, **When** the maintainer requests command-line help, **Then** the help lists download, process, backtest, forecast, index, and export.
2. **Given** a successfully installed project, **When** the maintainer runs one of those six commands before its later-phase work exists, **Then** the command reports that it is not yet available and exits with a failure status.
3. **Given** a successfully installed project, **When** the maintainer runs an unknown command, **Then** the interface reports that the command is unknown and shows how to get help.

---

### Edge Cases

- What happens when the configuration file is missing, empty, unreadable, or not valid structured data? The project stops and reports the problem. It does not invent settings.
- What happens when a required configuration setting is missing or has the wrong type? The project stops and names the setting. Required settings are the random seed, the data-folder locations, and the later-phase placeholder keys.
- What happens when a later-phase placeholder key is present but its value is still unset? The loader accepts the file if the key is present; this feature does not invent a later-phase value.
- What happens when a skeleton command is invoked? The command reports that it is not yet available and does not pretend the work succeeded.
- What happens when an unknown command or option is used? The interface reports the error and points to help.
- What happens if raw Cedefop files are present locally? Setup must leave the existing ignore rules in place so those files stay untracked.
- What happens on a clean checkout with no previously created local environment? Install still succeeds from the setup steps in the project README.
- What happens if a later phase has not yet created data files? Setup does not require those files to exist.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST be installable from a clean checkout using the setup steps in the project README, without manual assembly of the runtime environment.
- **FR-002**: The installed project MUST use the language and runtime version required by the project constitution.
- **FR-003**: The repository MUST contain the planned folders for raw data, reference data, processed data, outputs, source code, tests, notebooks, and the future site.
- **FR-004**: Raw downloads under the raw-data folder MUST remain read-only inputs for later phases; this feature MUST NOT transform or overwrite them.
- **FR-005**: Existing ignore rules that keep Cedefop raw files out of version control MUST remain in force.
- **FR-006**: Maintainers MUST be able to run a project style check that reports pass or fail for the delivered source and tests.
- **FR-007**: Maintainers MUST be able to run an automated test suite that reports pass or fail.
- **FR-008**: The delivered source and tests MUST pass the style check, and the automated test suite MUST pass.
- **FR-009**: Every project parameter MUST live in a single configuration file at the project root. The starter file MUST require a fixed random seed, the data-folder locations, and placeholder keys for later phases covering models, forecast scenarios, and the shortage index.
- **FR-010**: The project MUST load the configuration file into typed settings that later commands can reuse.
- **FR-011**: If the configuration file is missing, unreadable, or invalid, the project MUST stop and report the problem without inventing values.
- **FR-012**: If a required configuration setting is missing or has the wrong type, the project MUST stop and report that setting. A later-phase placeholder key MUST be present; this feature MUST NOT invent its later-phase value.
- **FR-013**: The project MUST expose a command-line interface whose help lists the commands download, process, backtest, forecast, index, and export.
- **FR-014**: Until a later phase implements a listed command, invoking that command MUST report that it is not yet available and MUST exit with a failure status.
- **FR-015**: The command-line interface MUST reject an unknown command with a readable error and a pointer to help.
- **FR-016**: Source code and comments delivered by this feature MUST be in English. The new setup steps in the project README MUST be in Bulgarian, matching the current README.
- **FR-017**: This feature MUST NOT download, parse, or publish labour-market data, and MUST NOT implement forecasting, shortage scoring, or the public site.
- **FR-018**: Automated tests MUST cover successful configuration loading, configuration failure cases, command-line help, and the unimplemented-command behaviour.
- **FR-019**: The project README MUST document, in Bulgarian, how to install the project, run the style check and automated tests, and invoke the command-line interface.

### Key Entities

- **Project configuration**: The single set of project parameters, including the random seed, the locations of data folders, and placeholder keys for later-phase model, forecast-scenario, and shortage-index settings. Later phases fill those placeholder values in the same file.
- **Configuration load result**: Either a complete set of typed settings or a stop-and-report failure. Partial or invented settings are not allowed.
- **Command-line command**: One of the planned pipeline actions (download, process, backtest, forecast, index, export), plus help. In this feature each pipeline action is a named placeholder.
- **Quality check result**: The pass or fail outcome of the style check or the automated test suite.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A maintainer starting from a clean checkout can install the project and confirm the required folders in under 15 minutes using only the setup steps in the project README.
- **SC-002**: After install, the style check and the automated test suite both finish with a pass result on the delivered project.
- **SC-003**: A valid configuration file loads successfully on 100% of repeated loads and returns the same random seed, data-folder locations, and later-phase placeholder keys each time.
- **SC-004**: 100% of missing-file, unreadable-file, missing-required-key, and invalid-setting configuration attempts stop with a readable error and do not continue with invented values.
- **SC-005**: Command-line help lists all 6 planned pipeline commands.
- **SC-006**: Invoking any of the 6 unimplemented pipeline commands reports that the command is not yet available and does not report success.
- **SC-007**: A maintainer can tell, from help text and command output alone, which commands exist and which are not yet implemented, without reading source code.

## Assumptions

- The project constitution and `IMPLEMENTATION_PLAN.md` already chose the runtime, environment manager, style checker, test runner, configuration file name, and command-line commands. This feature adopts those choices rather than reopening them.
- The configuration file is the single project configuration file named by the constitution. The starter file requires the random seed, the data-folder locations, and placeholder keys for later-phase model, forecast-scenario, and shortage-index settings. Later phases fill those placeholder values; this feature does not invent them.
- Skeleton commands fail clearly instead of succeeding as empty no-ops, so a later script cannot mistake an unimplemented command for completed work.
- Notebooks and the future site folder may be created as placeholders. This feature does not add exploration notebooks or site pages.
- Phase 1.2 through 1.5, including Eurostat download, Cedefop extract, the occupation reference table, and processing, are out of scope.
- Existing ignore rules already keep Cedefop raw files out of version control. This feature must not weaken that rule.
- The audience for this feature is the project maintainer. Public Bulgarian site text is out of scope.
- This feature adds maintainer setup steps to the project README, in Bulgarian to match the current README. It does not rewrite the README into a finished public project report.
- A single local maintainer is the expected user. Shared hosting, user accounts, and a database are out of scope for v1.
- The maintainer has a supported local machine and network access sufficient to install the project's declared dependencies.
