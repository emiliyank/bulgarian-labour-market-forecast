# Feature Specification: Data Pipeline

**Feature Branch**: `002-data-pipeline`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "002-data-pipeline	Eurostat download and parse, Cedefop extract, occupation reference, processing"

## User Scenarios & Testing *(mandatory)*

This feature prepares the labour-market data that later forecast work will use. The primary user is the project maintainer. After project setup, the maintainer needs to obtain the official source files, keep Cedefop files private, extract Bulgaria figures for the 40 two-digit occupation groups, write a bilingual occupation reference, and produce processed tables that later phases can trust. This feature does not choose a forecast model, publish shortage scores, or build the public site.

The 40 groups are the two-digit НКПД-2011 / ISCO-08 occupations listed in `IMPLEMENTATION_PLAN.md` Appendix A. Armed forces are excluded. Eurostat and Cedefop employment levels stay in separate tables and are never added, averaged, or otherwise mixed.

### User Story 1 - Obtain and read Eurostat employment (Priority: P1)

A maintainer runs the download command and receives the official Eurostat employment series for Bulgaria: annual figures in thousands of persons, for both sexes, ages 15 to 74, covering the national total and the 40 occupation groups. The raw download is saved unchanged, together with the time it was obtained. Processing then turns that download into a readable employment table that keeps the published quality flags, including a break in the series and low reliability.

**Why this priority**: Later share models and the public history charts depend on a complete, flagged Eurostat series. Without this source, processing cannot start.

**Independent Test**: Run download, confirm the raw Eurostat file and its download time exist, then process only the Eurostat extract and confirm the 40 groups, the national total, the years, and the quality flags are present with no invented values.

**Acceptance Scenarios**:

1. **Given** a working project and network access to the official Eurostat source, **When** the maintainer runs download, **Then** the Bulgaria employment extract is saved as an untouched raw file and the download time is recorded.
2. **Given** a saved Eurostat raw file, **When** the maintainer runs process, **Then** the processed Eurostat table contains the national total and all 40 occupation groups, with one row per group and year, and with no duplicate group-year pairs.
3. **Given** the currently published Eurostat extract used by this project, **When** the national total is read for 2011 and 2025, **Then** the values are 2962.2 and 2921.1 thousand persons, matching the Eurostat update of 2026-12-10. If a later official revision changes those published figures, the check uses the revised official values and records the revision; it does not keep stale expected numbers.
4. **Given** the processed Eurostat table, **When** a published cell carries a break-in-series flag or a low-reliability flag, **Then** those flags are preserved on that cell and are not dropped or rewritten.
5. **Given** the national total, **When** break flags are inspected, **Then** the known breaks in 2011, 2019, 2021 and 2024 are visible, and the maintainer can see whether each occupation group carries the same break years.
6. **Given** a successful Eurostat process, **When** the processed table is counted, **Then** it covers 40 occupation groups across the published annual years with no unexplained gaps. The current published span is 15 years, from 2011 through 2025.
7. **Given** a missing, incomplete, or unreadable Eurostat download, **When** process runs, **Then** the project stops and reports the missing file, group, or column. It does not invent employment values.
8. **Given** a kept occupation-year cell for which Eurostat published no employment value, **When** process runs, **Then** the processed table stores a null employment value, keeps any published flags, writes a log entry naming the code and year, and continues. It does not fill the gap with an estimate.

---

### User Story 2 - Extract Cedefop figures for Bulgaria without publishing the raw files (Priority: P2)

A maintainer who already holds the Cedefop Skills Forecast 2026 files locally can extract Bulgaria employment, replacement demand, the education mix, and the separately published shortage-index scores. Cedefop reports people as absolute counts; the extract converts those counts to thousands so later work can compare rates within Cedefop. Cells below 10,000 people are marked as small. The raw Cedefop files stay out of version control. Derived Bulgaria tables may be kept.

**Why this priority**: Replacement demand, education mix, and the shortage-index comparison all come from Cedefop. The files are already on the maintainer's machine, but they must be inspected, converted, and protected before later phases use them.

**Independent Test**: With the local Cedefop files present, run the Cedefop extract and confirm Bulgaria rows for all 40 groups, the unit conversion, the small-cell flag, the documented replacement period, and that version control still ignores the raw Cedefop files.

**Acceptance Scenarios**:

1. **Given** the local Cedefop source files, **When** the maintainer inspects them, **Then** the project README records, for each file, the tables, columns, years, and country labels, and names the one source file that the Cedefop documentation does not list.
2. **Given** the occupation codes in the Cedefop employment file, **When** they are compared with the 40 groups in Appendix A, **Then** the comparison records whether any extra row is a total or a real extra group. The documentation's conflict between 41 and 40 two-digit occupations is resolved from the files, not guessed.
3. **Given** the replacement-demand file, **When** it is inspected, **Then** the README records whether the values are one total for a period, five-year blocks, or yearly figures, and records the exact start year, end year, and number of years.
4. **Given** the required Cedefop employment, replacement, total-employment, and qualification files, **When** the Bulgaria extract runs, **Then** employment and replacement demand are available for all 40 groups, persons are stored as thousands, and any cell below 10,000 people is marked small.
5. **Given** the Cedefop occupation employment extract, **When** the 40 groups are summed for a year, **Then** the sum matches the Cedefop Bulgaria total within a small rounding tolerance. Armed forces are excluded, and the tolerance is recorded.
6. **Given** the separately published Cedefop shortage-index dataset, **When** download and extract run, **Then** the Bulgaria two-digit scores are saved, and the README records whether an imbalance component is published separately.
7. **Given** any Cedefop raw file, **When** the maintainer inspects version-control status, **Then** no Cedefop raw file is tracked, uploaded, or pasted into the repository.
8. **Given** a missing Cedefop source file or column, **When** extract or process runs, **Then** the project stops and reports the missing item. It does not invent Cedefop values.

---

### User Story 3 - Keep a bilingual occupation reference (Priority: P3)

A maintainer creates the occupation reference used by later public pages. Each of the 40 groups has a code, an English name, the official Bulgarian name copied from the НСИ НКПД-2011 publication, a short everyday Bulgarian name, the major group, and 3 to 6 example professions. Official Bulgarian names are copied from the publication; they are not machine-translated.

**Why this priority**: Later pages and search need stable names and example professions. The reference can be written once the 40-group list is fixed, and it does not depend on forecast results.

**Independent Test**: Open the occupation reference and confirm it has exactly 40 rows, the required fields, official Bulgarian names, everyday names, and 3 to 6 example professions per group.

**Acceptance Scenarios**:

1. **Given** the 40 groups in Appendix A, **When** the maintainer opens the occupation reference, **Then** it contains exactly those 40 codes and no armed-forces row.
2. **Given** any occupation row, **When** its fields are read, **Then** it has a code, English name, official Bulgarian name, everyday Bulgarian name, major group, and 3 to 6 example professions.
3. **Given** the official Bulgarian names, **When** they are compared with the НСИ НКПД-2011 publication, **Then** they match that publication and are not machine translations.
4. **Given** a missing occupation reference or a missing required field, **When** a later command that needs names runs, **Then** the project stops and reports the missing reference. It does not invent names.

---

### User Story 4 - Process employment into analysis-ready tables (Priority: P4)

A maintainer runs process after the sources and the occupation reference exist. The project writes a processed Eurostat employment table with break and reliability flags, calculates each occupation's share of the 40-group sum, compares that sum with the national total, and explains the gap. It also keeps the Cedefop extracts in their own tables. Exploration notes list very small, unreliable, or unusually jumpy series, and the 40 Eurostat series can be viewed with break years marked.

**Why this priority**: Later models need clean shares, documented gaps, and a list of weak series. This work comes after the sources exist.

**Independent Test**: Run download and process on a checkout that already holds the private Cedefop files, then confirm the processed Eurostat table, the 40-group shares, the documented total-versus-sum gap, the separate Cedefop tables, and the exploration notes.

**Acceptance Scenarios**:

1. **Given** a saved Eurostat raw file and a complete occupation reference, **When** the maintainer runs process, **Then** the processed Eurostat table contains code, year, employment in thousands, a break flag, and a reliability flag for the national total and the 40 groups.
2. **Given** the processed Eurostat table, **When** shares are calculated, **Then** each occupation's share is its employment divided by the sum of the 40 groups in that year, the 40 shares sum to 1, and shares are written only for years in which all 40 groups have published values.
3. **Given** the 40-group sum and the national total, **When** they are compared, **Then** the gap is reported and explained, including armed forces and non-response where those causes apply.
4. **Given** processed Eurostat and Cedefop tables, **When** a reviewer inspects them, **Then** Eurostat employment levels and Cedefop employment levels remain in separate tables. No combined employment level is written.
5. **Given** the processed Eurostat series, **When** the maintainer reviews exploration notes, **Then** very small, unreliable, or unusually jumpy series are listed, and the 40 series can be viewed with break years marked.
6. **Given** a clean checkout that already contains the private Cedefop files, **When** the maintainer runs download and then process, **Then** both commands succeed and the Phase 1 data checks pass.
7. **Given** raw files under the raw-data folder, **When** process runs, **Then** those raw files are read and left unchanged.

---

### Edge Cases

- What happens when the Eurostat source cannot be reached, returns an error, or returns an incomplete extract? Download stops and reports the failure. It does not write a partial file as if it were complete, and it does not invent values.
- What happens when a later Eurostat revision changes a previously checked total? The project uses the newly published official values, records the revision, and does not keep the old expected numbers as if they were still official.
- What happens when an occupation-year cell is missing from the Eurostat extract? Process stores a null employment value, keeps any published flags, logs the code and year, and continues. It does not fill the gap with an estimate. A missing file, group, or column still stops the work.
- What happens when a quality flag is present on a cell? The flag is kept. A flagged value is still stored; it is not deleted and not treated as missing unless the source itself published no value.
- What happens when Cedefop raw files are absent, for example on a public clean checkout? Download of the public Eurostat and shortage-index sources may still succeed. Process that needs Cedefop stops and reports that the private files are missing. The project does not download or reconstruct those private files from a public copy.
- What happens when the Cedefop documentation and the archive disagree on file count, occupation count, or replacement timing? The files win. The disagreement and the observed facts are recorded in the README.
- What happens when Cedefop occupation employment does not sum exactly to the Cedefop total? The extract still succeeds if the difference is within the recorded rounding tolerance. A larger gap stops the work and is reported.
- What happens when a Cedefop cell is below 10,000 people? The value is kept and marked small. It is not dropped.
- What happens when the shortage-index dataset has no separate imbalance component? The extract keeps the published scores and records that the imbalance component is absent. Later shortage work may then use the remaining components.
- What happens when someone tries to add Eurostat and Cedefop employment levels, or to compute a mixed total? The project must not produce such a combined level. Only rates or ratios calculated inside one source may be prepared for later combination.
- What happens when the occupation reference is missing an official Bulgarian name, or a name looks machine-translated? The reference is incomplete. Process that needs names stops and reports the problem.
- What happens when raw files already exist? Download may refresh a public raw download and must record the new download time. Process never edits raw files in place.
- What happens when process is run twice on the same raw inputs? Both runs produce the same processed tables, apart from recorded generation times if those times are stored.
- What happens when a required configuration setting for data-folder locations is missing? The project stops and reports the setting. It does not guess folder locations.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The download command MUST obtain the official Eurostat annual employment series for Bulgaria, both sexes, ages 15 to 74, in thousands of persons, covering the national total and the 40 two-digit occupation groups in Appendix A.
- **FR-002**: Download MUST save each public raw source file unchanged and MUST record the download time.
- **FR-003**: Process MUST read the saved Eurostat extract and MUST keep the national total and the 40 occupation groups. Other occupation codes MUST NOT be treated as members of the 40-group set.
- **FR-004**: Process MUST preserve published Eurostat quality flags, including break-in-series and low-reliability flags, on the cells that carry them.
- **FR-005**: The processed Eurostat table MUST contain one row per kept code and year, with no duplicate code-year pairs. If Eurostat published no value for a kept cell, that row MUST store a null employment value and MUST be logged. Unexplained missing rows remain forbidden.
- **FR-006**: Using the currently published Eurostat extract, the national total MUST equal 2962.2 thousand persons in 2011 and 2921.1 thousand persons in 2025. If Eurostat later revises those official figures, the check MUST use the revised published values and the revision MUST be recorded.
- **FR-007**: The project MUST make it possible to see the known national-total break years 2011, 2019, 2021 and 2024, and MUST record whether each occupation group carries the same break flags.
- **FR-008**: Download MUST obtain the separately published Cedefop shortage-index dataset. Process MUST extract the Bulgaria two-digit scores and any published components, and MUST record whether an imbalance component is published separately.
- **FR-009**: The project MUST read the local Cedefop employment-by-occupation, replacement-demand-by-occupation, total-employment, and employment-by-occupation-and-qualification sources for Bulgaria. It MUST NOT require those private files to be stored in version control.
- **FR-010**: The README MUST record, for each local Cedefop source file, the tables, columns, years, and country labels, and MUST identify the source file that the Cedefop documentation does not list.
- **FR-011**: The project MUST compare Cedefop occupation codes with Appendix A and MUST record whether any extra row is a total or a real extra group.
- **FR-012**: The project MUST inspect how Cedefop replacement demand reports time and MUST record the exact start year, end year, number of years, and whether the file holds a period total, five-year blocks, or yearly values.
- **FR-013**: Cedefop person counts MUST be converted from absolute numbers to thousands before they are stored in the processed Cedefop tables.
- **FR-014**: The processed Cedefop occupation-employment table MUST contain code, year, employment in thousands, a forecast-versus-history marker, and a small-cell flag. The small-cell flag MUST be set when the original cell is below 10,000 people.
- **FR-015**: The processed Cedefop replacement table MUST contain code, period start, period end, and replacement demand in thousands.
- **FR-016**: For each processed Cedefop year, the 40 occupation employment values MUST sum to the Cedefop Bulgaria total within a recorded rounding tolerance.
- **FR-017**: Cedefop raw files MUST remain untracked. The project MUST NOT commit, upload, paste, or otherwise publish those raw files.
- **FR-018**: The occupation reference MUST contain exactly the 40 Appendix A groups, with code, English name, official Bulgarian name, everyday Bulgarian name, major group, and 3 to 6 example professions.
- **FR-019**: Official Bulgarian occupation names MUST be copied from the НСИ НКПД-2011 publication and MUST NOT be machine-translated.
- **FR-020**: Process MUST write a processed Eurostat employment table with code, year, employment in thousands, break flag, and reliability flag.
- **FR-021**: Process MUST calculate each occupation's share of the 40-group Eurostat sum for every year in which all 40 groups have published values. Those 40 shares MUST sum to 1. Years with a null kept employment value MUST NOT receive share rows.
- **FR-022**: Process MUST compare the 40-group Eurostat sum with the national total and MUST record an explanation of the gap.
- **FR-023**: Eurostat employment levels and Cedefop employment levels MUST remain in separate processed tables. The project MUST NOT write a combined employment level.
- **FR-024**: The feature MUST produce exploration notes that list very small, unreliable, or unusually jumpy Eurostat series, and MUST make it possible to view all 40 series with break years marked.
- **FR-025**: If a required source file, column, year, occupation code, or configuration setting is missing or unreadable, the project MUST stop and report the problem. It MUST NOT invent, estimate, or hard-code replacement values. A kept Eurostat occupation-year cell with no published value is not a missing-file failure: process MUST store null, log the code and year, and continue.
- **FR-026**: Raw downloads MUST remain read-only. Every transformation MUST happen in code that reads those raw files.
- **FR-027**: After this feature, download and process MUST be available commands. Backtest, forecast, index, and export MUST remain unavailable until their later features.
- **FR-028**: From a checkout that already holds the private Cedefop files, download followed by process MUST complete the Phase 1 data preparation.
- **FR-029**: Automated tests MUST cover Eurostat parsing and flags, the national-total check, Cedefop unit conversion and the sum-to-total check, source separation, missing-input failures, and the rule that Cedefop raw files stay untracked.
- **FR-030**: Source code and comments delivered by this feature MUST be in English. README notes that record Cedefop inspection findings MAY be in English, because they are maintainer working notes rather than public site text.
- **FR-031**: This feature MUST NOT choose a forecast model, run a backtest, publish shortage labels, or build the public site.
- **FR-032**: Every parameter used by download or process, including source locations, the small-cell threshold, and the Cedefop sum tolerance, MUST live in the project configuration file.

### Key Entities

- **Eurostat employment observation**: One published Bulgaria employment figure for a code and year, in thousands of persons, with optional break and reliability flags. Codes include the national total and the 40 occupation groups.
- **Eurostat raw download**: The untouched official extract plus the time it was obtained.
- **Cedefop occupation employment**: Bulgaria employment for one of the 40 groups in a year, stored in thousands, marked as history or forecast, and marked small when the original count is below 10,000 people.
- **Cedefop replacement demand**: Bulgaria replacement demand for one of the 40 groups over a documented period, stored in thousands.
- **Cedefop education mix**: The qualification split of employment for each of the 40 groups, using the four Cedefop education levels.
- **Cedefop shortage-index score**: The published Bulgaria two-digit shortage-index value and any separately published components.
- **Cedefop raw archive**: The private local source files. These are inputs only and must not enter version control.
- **Occupation reference**: One row per 40-group code, with English and Bulgarian names, major group, and example professions.
- **Processed Eurostat employment table**: The analysis-ready Eurostat series used by later share calculations.
- **Occupation share**: An occupation's Eurostat employment divided by the 40-group sum in the same year.
- **Inspection record**: README notes that capture Cedefop file structure, the undocumented file, occupation-code comparison, replacement-period facts, and shortage-index coverage.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A maintainer whose checkout already holds the private Cedefop files can run download and then process and obtain the processed Eurostat and Cedefop tables in under 15 minutes on a normal network connection.
- **SC-002**: The processed Eurostat table contains all 40 occupation groups for every published year in the current extract, which is 15 years from 2011 through 2025, with 0 duplicate group-year pairs and 0 unexplained gaps. Published Eurostat omissions stored as null and logged do not count as unexplained gaps.
- **SC-003**: On the currently published Eurostat extract, the national total matches 2962.2 thousand persons in 2011 and 2921.1 thousand persons in 2025 on 100% of process runs, unless a later official revision has changed those published figures.
- **SC-004**: 100% of published break-in-series and low-reliability flags on kept Eurostat cells are present in the processed table.
- **SC-005**: Cedefop employment and replacement demand load for all 40 groups, and the replacement period start year, end year, and length are written down in the README.
- **SC-006**: For every processed Cedefop year, the 40-group employment sum matches the Cedefop Bulgaria total within the recorded rounding tolerance.
- **SC-007**: 0 Cedefop raw files appear in version-control status after download, extract, and process.
- **SC-008**: The occupation reference contains exactly 40 rows, and 100% of those rows have an official Bulgarian name, an everyday Bulgarian name, and 3 to 6 example professions.
- **SC-009**: In every processed Eurostat year where all 40 groups have published values, the 40 occupation shares sum to 1. Years with a missing kept value have no share rows.
- **SC-010**: 100% of missing-file, missing-column, and missing-occupation failures stop with a readable report and produce no invented employment values.
- **SC-011**: A reviewer can confirm, from the processed tables alone, that Eurostat levels and Cedefop levels were not combined.
- **SC-012**: The style check and the automated test suite both finish with a pass result on the delivered project.

## Assumptions

- Feature `001-project-setup` is complete: the project installs, configuration loads, folders exist, and the command-line skeleton is in place.
- The maintainer is the user of this feature. Public Bulgarian site text is out of scope.
- The Cedefop Skills Forecast 2026 request is already complete, and the private files are already stored locally for this project. A public clean checkout will not contain those files, because redistribution is not allowed. Full process therefore assumes the private files are present.
- Download obtains the public Eurostat employment extract and the separately published Cedefop shortage-index dataset. It does not re-request the private Cedefop archive.
- The Eurostat source, filters, current check values, known break years, 40-group list, Cedefop file roles, unit difference, small-cell rule, and source-separation rule are already decided in `IMPLEMENTATION_PLAN.md` and the constitution. This feature adopts those decisions.
- The current Eurostat extract covers 2011 through 2025. If a later download adds a year, process keeps every published year and does not invent a missing year.
- Cedefop documentation currently describes the last historical employment year as 2023 and projections from 2024. The extract records the years actually present in the files if they differ.
- The last historical year marker on Cedefop employment is taken from the inspected files and recorded; forecast years are marked as forecast.
- Education-mix extraction is in scope because later occupation pages need it. Shortage-index calculation, replacement-rate calculation, and job-openings tests belong to later features, except that this feature must document the replacement period those later calculations need.
- Job-openings comparison, model fitting, backtesting, forecast ranges, shortage labels, public forecast export, and the public site are out of scope.
- A small Cedefop sum difference is expected because armed forces are excluded and values are rounded. The exact tolerance is a configuration parameter chosen during planning and then recorded; it is not an invented employment value.
- Official Bulgarian names are copied by the maintainer from the НСИ publication. The project does not generate those names.
- Exploration charts and notes are maintainer tools for this phase. They are not public site pages.
- README inspection notes may be written in English. Existing Bulgarian setup steps in the README stay in Bulgarian.
- Network access is required for public downloads. Private Cedefop extract does not need network access once the files are local.
- Two process runs on the same raw inputs produce the same processed employment figures.
