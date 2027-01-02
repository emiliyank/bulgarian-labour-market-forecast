# Feature Specification: Forecast and Shortage Index

**Feature Branch**: `004-forecast-index`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "004-forecast-index Two-track employment forecast, 80% ranges, shortage index, confidence, JSON export"

## Clarifications

### Session 2027-01-01

- Q: Track B has no chosen model on the current extract. Should Track B forecast stop until a chosen model exists, use last-observed share as a documented fallback, or reopen Track B model choice with a different rule? → A: Use average for Track B, the same model Track A chose, and record that Track B had no scored horizons 3 to 5.
- Q: When a track's forecast shares are turned into employment outlooks, which 2025 starting total should those shares be multiplied by? → A: Use each track's own 2025 employment sum, then grow that sum with the Cedefop national growth rate.
- Q: For the shortage index growth component, should occupations be ranked by percent employment change from 2025 to 2035, or by the absolute change in thousands of persons? → A: Rank by percent change from 2025 to 2035, and publish both the percent change and the absolute change.
- Q: How should the low and high total employment scenarios be defined? → A: Keep baseline occupation shares; low and high only change the total growth rate, with those rates stored in configuration.
- Q: Should the public results file include the low and high scenario employment outlooks, or only the baseline outlook with its 80% range? → A: Publish the baseline outlook with its 80% range, and also include low and high scenario mid values labeled as scenarios. Each low and high scenario mid MUST also include its own 80% low and 80% high values.
- Q: For the employer-survey sanity check, which top 10 occupations should be compared with the Employment Agency's 2026 employer survey? → A: Top 10 by shortage index, separately for Track A and Track B.

## User Scenarios & Testing *(mandatory)*

This feature produces the two public employment outlooks and the relative shortage results that the later site will read. The primary user is the project maintainer. After the data pipeline and the model-choice work, the maintainer needs a 2026 to 2035 employment outlook on both public tracks, an 80% range beside every published outlook number, labeled low and high scenario mid values with their own 80% ranges, a relative shortage label with confidence, sanity-check notes, and one versioned public results file. This feature does not build the public site.

The two tracks are:

- **Track A, 39 groups.** Exclude `OC63`. Forecast the 39-group shares from official 39-group history through 2025.
- **Track B, 40 groups with labeled fill.** Keep all 40 groups. Forecast the 40-group shares from the labeled filled `OC63` history through 2025. Filled history is shown only as filled, never as official Eurostat data.

Official Eurostat employment stays unchanged. Missing `OC63` values remain empty in the official employment table. The two tracks use different denominators. A Track A share and a Track B share are not the same number, and shortage ranks are calculated only inside a track.

The 40 groups are the two-digit НКПД-2011 / ISCO-08 occupations used by the earlier data feature. Armed forces stay excluded. Eurostat and Cedefop employment levels stay separate. Only growth rates and ratios calculated inside one source may be combined.

On the current extract, Track A chose the average share model. Track B model choice stopped because horizons 3 to 5 had no scored cases. Track B still publishes an outlook: it uses the average share model, the same model Track A chose. The project records that Track B had no scored horizons 3 to 5, and that average was assigned for Track B rather than chosen by a Track B horizons 3 to 5 comparison.

### User Story 1 - Produce two-track employment outlooks with 80% ranges (Priority: P1)

A maintainer runs the forecast command and receives, for both public tracks, occupation employment outlooks for every year from 2026 through 2035. Track A uses its chosen average share model. Track B uses the same average share model, and the project records that Track B had no scored horizons 3 to 5. Each outlook number is the track's forecast share multiplied by that track's total employment path. Track A's path starts from the 2025 Track A 39-group employment sum. Track B's path starts from the 2025 Track B 40-group employment sum, using the labeled `OC63` fill for 2025. Each track total is then grown with the Cedefop 2025 to 2035 national growth rate. The national baseline path still starts from the 2025 Eurostat national total and uses that same Cedefop growth rate, but occupation outlooks are not multiplied by the national total. Cedefop employment levels are never copied onto the Eurostat path. Low and high total scenarios are also produced. They keep the baseline occupation shares and change only the total growth rate. Those low and high growth rates, and their assumptions, are stored in the project configuration. Every published outlook number, including each low and high scenario mid, is published with an 80% range. Scenario ranges are built from the same track log-share errors as the baseline range, then converted with that scenario's total path. Ranges are built separately for each track by resampling that track's backtest errors of log shares. When a track has scored errors for the requested horizon, those errors are used. Beyond 5 years, the 5-year errors are scaled by the square root of horizon divided by 5, when those 5-year errors exist. If Track B has no scored errors for a needed horizon, Track B uses its longest available scored horizon, scales when needed, and records that substitution. In every draw, Track A shares are rescaled to sum to 1 and Track B shares are rescaled to sum to 1. The maintainer can see how often the 80% range of the forecast share contained the actual later share for each scored horizon from 1 to 5, holding out the origin being tested. 2035 is labeled as a scenario, because the data cannot validate a 10-year horizon.

**Why this priority**: The public outlook is the first result later pages must show, and no outlook number may appear without its range.

**Independent Test**: Run forecast on the processed histories, confirm yearly outlooks and ranges for every occupation on both tracks, confirm Track B uses average and records that it had no scored horizons 3 to 5, confirm shares still sum to 1, confirm official missing `OC63` values stay empty, and confirm a second run with the same seed returns the same outlooks.

**Acceptance Scenarios**:

1. **Given** official 39-group history through 2025 and a chosen Track A model, **When** the maintainer runs forecast, **Then** Track A returns a share and an employment outlook for each of the 39 groups in every year from 2026 through 2035, and the 39 shares sum to 1 in every forecast year.
2. **Given** labeled Track B history through 2025 and the recorded Track B stop on horizons 3 to 5, **When** the maintainer runs forecast, **Then** Track B uses the average share model, returns a share and an employment outlook for each of the 40 groups in every year from 2026 through 2035, the 40 shares sum to 1 in every forecast year, and the project records that Track B had no scored horizons 3 to 5.
3. **Given** a completed forecast, **When** official employment is inspected, **Then** missing `OC63` values are still empty and no filled Track B value has been written to the raw downloads or to the official table.
4. **Given** the 2025 track employment sums, the 2025 Eurostat national total, and the Cedefop total series, **When** the baseline paths are built, **Then** Track A starts from the 2025 Track A 39-group sum, Track B starts from the 2025 Track B 40-group sum, the national reference path starts from the 2025 Eurostat total, and each path applies only the Cedefop 2025 to 2035 total growth rate. Occupation outlooks use the track totals. The Cedefop total level is not used as the starting employment.
5. **Given** the project configuration, **When** forecast runs, **Then** low and high total scenarios are produced, they keep the baseline occupation shares, they change only the total growth rate, and each scenario's growth rate and assumptions are stored in configuration.
6. **Given** a completed outlook, **When** any published forecast employment number is read, including a low or high scenario mid, **Then** that number is accompanied by an 80% low value and an 80% high value, and any low or high scenario mid is labeled as a scenario.
7. **Given** Track A and Track B backtest errors, **When** ranges are built, **Then** each track uses only that track's log-share errors and does not borrow the other track's errors.
8. **Given** a horizon longer than 5 years, **When** the track has scored 5-year errors, **Then** those 5-year errors are scaled by the square root of horizon divided by 5.
9. **Given** Track B has no scored errors for a needed horizon, **When** ranges are built, **Then** Track B uses its scored errors from the longest shorter horizon that has scores, scales them when the requested horizon is longer than that source horizon, and records that substitution. Track A errors are not used.
10. **Given** a resampled draw on a track, **When** shares are converted back, **Then** that track's shares are rescaled so they sum to 1.
11. **Given** backtest origins and actual later shares, **When** the coverage check runs, **Then** the project records how often the 80% range of the forecast share contained the actual later share for each scored horizon from 1 to 5, and the origin being tested is held out of the error sample used for that origin. If a track has no scored cases at a horizon, that horizon's coverage is recorded as unavailable.
12. **Given** a 2035 outlook, **When** the result is stored, **Then** 2035 is labeled as a scenario.
13. **Given** Track A with no chosen model, **When** forecast runs, **Then** Track A outlooks stop and are reported. No Track A model is invented.
14. **Given** the same processed inputs, configuration, and seed, **When** forecast is run twice, **Then** both runs return the same outlooks and ranges.
15. **Given** a completed Track B forecast, **When** the maintainer opens the project configuration and the recorded notes, **Then** Track B is stored as using average, and the notes state that Track B had no scored horizons 3 to 5 and that average was assigned because it is the model Track A chose.

---

### User Story 2 - Calculate a relative shortage index and confidence (Priority: P2)

A maintainer runs the index command and receives, for each occupation on both tracks, a relative shortage index, a low, medium, or high label, and a confidence level. The index uses up to three components: forecast percent employment change from 2025 to 2035, the Cedefop replacement rate, and the Cedefop imbalance component when that component is published separately. Absolute employment change in thousands of persons is also published, but it is not the ranked growth component. Replacement uses Cedefop numbers only. Each component is converted to a 0 to 1 rank inside its track, with a higher rank meaning more shortage pressure. A higher percent employment change receives the higher growth rank. The index is the equally weighted mean of the available components. An occupation with fewer than two components is marked as insufficient data. Labels are assigned by thirds inside the track after leaving insufficient-data occupations outside the split, and are described as relative to other occupations, not as an absolute shortage. Confidence comes from 1,000 recalculations with random weights and random forecast draws: high at 80% or more of runs giving the same label, medium at 60% to 79%, and low below 60%. Confidence is forced to low for occupations with unreliable Eurostat data, for occupations below 10,000 people in either source, and for Track B `OC63` in every year whose employment was filled rather than published.

**Why this priority**: The public result is a relative shortage risk with confidence, not only an employment number. The index can be calculated only after the outlooks exist.

**Independent Test**: Run index after forecast, confirm ranks stay inside each track, confirm the two-component minimum, confirm label thirds and confidence thresholds, confirm the forced-low rules, and confirm a second run with the same seed returns the same labels.

**Acceptance Scenarios**:

1. **Given** completed Track A outlooks, **When** the maintainer runs index, **Then** each of the 39 Track A groups receives a growth component equal to that track's percent employment change from 2025 to 2035, and both the percent change and the absolute change in thousands of persons are stored.
2. **Given** completed Track B outlooks, **When** the maintainer runs index, **Then** each of the 40 Track B groups receives a growth component equal to that track's percent employment change from 2025 to 2035, both the percent change and the absolute change in thousands of persons are stored, and `OC63` appears only in Track B.
3. **Given** Cedefop replacement and Cedefop employment, **When** the replacement rate is calculated, **Then** both numbers come from Cedefop, and yearly replacement values are not divided by the number of years again.
4. **Given** Cedefop employment change and Cedefop replacement demand for the same period, **When** job openings are calculated, **Then** openings equal employment change plus replacement demand, using that one source and period. Yearly replacement values are summed over the period and are not divided by the number of years again.
5. **Given** the 1-digit job-openings table, **When** the openings calculation is tested, **Then** the 2-digit openings are summed to 1-digit groups and compared with the published 1-digit openings, and any relative difference above 0.10 is reported as material.
6. **Given** a published separate imbalance component, **When** index runs, **Then** that component is used. If the imbalance component is not published separately, the index uses the remaining components and records that imbalance was unavailable.
7. **Given** component values on a track, **When** ranks are calculated, **Then** each available component is converted to a 0 to 1 rank across that track's groups only, a higher rank means more shortage pressure, and a higher percent employment change receives the higher growth rank.
8. **Given** at least two available components, **When** the index is calculated, **Then** the index is the equally weighted mean of those available components.
9. **Given** fewer than two available components, **When** the index is calculated, **Then** the occupation is marked as insufficient data and receives no low, medium, or high label.
10. **Given** index values on a track, **When** labels are assigned, **Then** insufficient-data occupations stay outside the thirds, remaining occupations are sorted by index ascending and then by occupation code ascending, Track A splits as 13 low, 13 medium, and 13 high, Track B splits as 13 low, 14 medium, and 13 high, and the label is described as relative to other occupations.
11. **Given** a labeled occupation, **When** confidence is calculated, **Then** the label is recalculated 1,000 times with random weights and random forecast draws, and confidence is high at 80% or more, medium at 60% to 79%, and low below 60%.
12. **Given** an occupation with unreliable Eurostat data, or with fewer than 10,000 people in either source, **When** confidence is assigned, **Then** confidence is forced to low.
13. **Given** Track B `OC63` in a year whose employment was filled rather than published, **When** confidence is assigned, **Then** confidence is forced to low.
14. **Given** the same forecast inputs, configuration, and seed, **When** index is run twice, **Then** both runs return the same indexes, labels, and confidence levels.

---

### User Story 3 - Check the results and export one public results file (Priority: P3)

A maintainer reviews sanity checks, then runs export and receives one versioned public results file for the later site. The checks compare 2025 to 2035 growth rates with the Cedefop occupation employment series and explain the 5 largest differences. They compare the index with the overall Cedefop shortage score and state that this is not independent validation, because the two share inputs. They compare the top 10 occupations by shortage index, separately for Track A and Track B, with the Employment Agency's 2026 employer survey. The maintainer reviews every Track A and Track B label by hand and may fix data or method errors, never individual results. The public results file contains both tracks, official history with missing `OC63` left empty, Track B filled history marked as filled, every baseline outlook with its 80% range, low and high scenario mid values with their own 80% ranges and labeled as scenarios, shortage index, label, confidence, replacement rate, and education mix. Cedefop raw files are never written into that public file.

**Why this priority**: The later site needs one checked, versioned file. Export comes after the outlooks, labels, and sanity review.

**Independent Test**: Run the sanity checks and export, confirm the recorded comparisons, confirm the public file contains both tracks with ranges and confidence, confirm Track B is named as using average with the recorded horizons 3 to 5 stop, confirm official `OC63` gaps stay empty, and confirm a second run with the same seed returns the same public figures.

**Acceptance Scenarios**:

1. **Given** completed outlooks, **When** the growth-rate check runs, **Then** 2025 to 2035 growth rates are compared with the Cedefop occupation employment series, and the 5 largest differences are explained.
2. **Given** completed index values, **When** the Cedefop shortage-score check runs, **Then** the index is compared with the overall Cedefop shortage score, and the notes state that this is not independent validation.
3. **Given** the Employment Agency's 2026 employer survey results, **When** the top-10 check runs, **Then** the top 10 occupations by shortage index on Track A and the top 10 occupations by shortage index on Track B are each compared with that survey.
4. **Given** completed labels, **When** the maintainer reviews them by hand, **Then** any correction is a data or method fix. Individual labels are not edited to obtain a preferred ranking.
5. **Given** completed forecast and index results, **When** the maintainer runs export, **Then** one versioned public results file is written for the later site.
6. **Given** the public results file, **When** Track A is inspected, **Then** `OC63` is omitted, each of the 39 groups has history, a baseline forecast with 80% range, low and high scenario mid values with their own 80% ranges and labeled as scenarios, and a shortage result with confidence.
7. **Given** the public results file, **When** Track B is inspected, **Then** all 40 groups are present, Track B is named as using average, the notes record that Track B had no scored horizons 3 to 5, filled `OC63` history years are marked as filled and name the copied year, and each group has a baseline forecast with 80% range, low and high scenario mid values with their own 80% ranges and labeled as scenarios, and a shortage result with confidence.
8. **Given** the public results file, **When** official history is inspected, **Then** missing official `OC63` values remain empty.
9. **Given** the public results file, **When** a reviewer inspects it, **Then** it contains only derived Bulgaria results and occupation names. It does not contain Cedefop raw files.
10. **Given** a missing forecast result, index result, occupation reference, or required configuration setting, **When** export runs, **Then** the project stops and reports the problem. It does not invent public values.
11. **Given** the same forecast, index, configuration, and seed, **When** export is run twice, **Then** both runs produce the same public figures, apart from a recorded generation time if that time is stored.

---

### Edge Cases

- What happens when Track A has no chosen model? Track A forecast, ranges, shortage results, and public outlook stop and are reported. No Track A model is invented.
- What happens when Track B model choice stopped because horizons 3 to 5 had no scored cases? Track B uses average, the same model Track A chose. The project records that Track B had no scored horizons 3 to 5. It does not present that assignment as a Track B backtest winner.
- What happens when official `OC63` employment is missing for a year? Official history keeps that cell empty. Track A still forecasts the other 39 groups. Track B may use the labeled fill in training history, and any published Track B filled year is marked as filled.
- What happens when someone reads a filled Track B value as an official Eurostat observation? The public results mark the cell as filled and name the copied source year.
- What happens when Track A lacks backtest errors for a needed horizon? Track A ranges stop and are reported. Track B errors are not borrowed.
- What happens when Track B lacks backtest errors for a needed horizon? Track B uses its scored errors from the longest shorter horizon that has scores, scales them when needed, and records that substitution. Track A errors are not borrowed. If Track B has no scored errors at all, Track B ranges stop and are reported.
- What happens when the coverage check holds out an origin? The 80% range for that origin is built without that origin's own errors.
- What happens when a resampled share is not positive? The project stops and reports the track, group, and draw. It does not invent a replacement share.
- What happens when Cedefop replacement values are yearly? The replacement rate uses the yearly values as they stand and does not divide by the number of years again.
- What happens when the imbalance component is not published separately? The index uses the remaining components if at least two remain, and records that imbalance was unavailable.
- What happens when `OC63` or `OC95` has no published Cedefop shortage score? That missing score is not invented. The occupation uses the components that are available.
- What happens when an occupation has fewer than two index components? The result is insufficient data, not a low, medium, or high label.
- What happens when two occupations tie at a label-third boundary? Remaining occupations are sorted by index ascending, then by occupation code ascending. Track A splits as 13 low, 13 medium, and 13 high. Track B splits as 13 low, 14 medium, and 13 high. Insufficient-data occupations stay outside the thirds. Labels are not changed by hand.
- What happens when Eurostat marks a series unreliable, or either source shows fewer than 10,000 people? Confidence is forced to low, even if the 1,000-run share would otherwise be higher.
- What happens when the Employment Agency survey list is missing? That comparison stops and is reported. Rankings are not invented.
- What happens when the 1-digit openings comparison differs from the published table? Any relative difference above 0.10 is reported as material. The project does not silently rewrite the openings figures.
- What happens when someone tries to mix Cedefop and Eurostat employment levels? The project must not do that. Only growth rates and ratios calculated inside one source may be combined.
- What happens when forecast, index, or export is run before its required inputs exist? The command stops and reports the missing input.
- What happens when a required configuration setting for scenarios, resampling, confidence runs, or label thresholds is missing? The project stops and reports the setting. It does not guess the value.
- What happens when raw files are present? Forecast, index, and export read processed tables and reference names. They do not edit raw files.
- What happens when the later site is not yet built? This feature still writes the public results file. Site pages remain out of scope.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The forecast command MUST become available in this feature. Index and export MUST also become available. The public site MUST remain out of scope.
- **FR-002**: Forecast MUST produce Track A shares for the 39 groups other than `OC63`, for every year from 2026 through 2035, from official 39-group history through 2025. The 39 shares MUST sum to 1 in every forecast year.
- **FR-003**: Forecast MUST produce Track B shares for all 40 groups, for every year from 2026 through 2035, from the labeled filled `OC63` history through 2025. The 40 shares MUST sum to 1 in every forecast year.
- **FR-004**: Track A MUST use its chosen share model. If Track A has no chosen model, the project MUST stop Track A forecast and report the stop. Track B MUST use average, the same model Track A chose on the current extract. The project MUST record that Track B had no scored horizons 3 to 5, and MUST NOT present that Track B assignment as a horizons 3 to 5 backtest choice.
- **FR-005**: Official Eurostat employment MUST stay unchanged. Missing `OC63` values MUST remain empty in the official employment table. Filled Track B values MUST NOT be written to raw downloads or to the official table.
- **FR-006**: Each track's employment outlook MUST equal that track's forecast share multiplied by that track's total employment path. Track A's path MUST start from the 2025 Track A 39-group employment sum. Track B's path MUST start from the 2025 Track B 40-group employment sum, using the labeled `OC63` fill for 2025. Occupation outlooks MUST NOT be multiplied by the Eurostat national total.
- **FR-007**: Each track total path and the national reference path MUST apply the Cedefop 2025 to 2035 total growth rate. The national reference path MUST start from the 2025 Eurostat national total. The project MUST use the growth rate only and MUST NOT copy the Cedefop total level onto any Eurostat starting total.
- **FR-008**: Forecast MUST also produce low and high total scenarios. Those scenarios MUST keep the baseline occupation shares and MUST change only the total growth rate. The low and high growth rates and their assumptions MUST live in the project configuration.
- **FR-009**: Every published outlook number MUST include an 80% low value and an 80% high value. That rule covers each baseline outlook number and each low and high scenario mid. Low and high scenario mids MUST be labeled as scenarios.
- **FR-010**: 80% ranges MUST be built separately for each track by resampling that track's backtest errors of log shares. A track MUST NOT use the other track's errors. When a track has scored errors for the requested horizon, those errors MUST be used. Scenario ranges MUST reuse those same track errors and MUST convert the resampled shares with that scenario's total path. The project MUST use 1,000 resampled draws for each track range. That draw count MUST live in configuration.
- **FR-011**: For horizons beyond 5 years, the project MUST scale the 5-year errors by the square root of horizon divided by 5, when those 5-year errors exist. If Track B has no scored errors for a needed horizon, Track B MUST use its scored errors from the longest shorter horizon that has scores, MUST scale them by the square root of requested horizon divided by that source horizon when the requested horizon is longer, and MUST record the substitution. If Track B has no scored errors at all, Track B ranges MUST stop and be reported.
- **FR-012**: In every resampled draw, Track A shares MUST be rescaled to sum to 1, and Track B shares MUST be rescaled to sum to 1.
- **FR-013**: The project MUST check how often the 80% range of the forecast share contained the actual later share for each scored horizon from 1 to 5, holding out the origin being tested, and MUST record the result. If a track has no scored cases at a horizon, that horizon's coverage MUST be recorded as unavailable.
- **FR-014**: 2035 MUST be labeled as a scenario.
- **FR-015**: The index command MUST calculate a relative shortage index separately for each track.
- **FR-016**: The growth component MUST be the track's forecast percent employment change from 2025 to 2035. The project MUST also publish the absolute employment change in thousands of persons for the same years. Ranking and the shortage index MUST use the percent change, not the absolute change. A higher percent employment change MUST receive a higher growth rank.
- **FR-017**: The replacement rate MUST equal average yearly replacement demand divided by average Cedefop employment over the same period. Both numbers MUST come from Cedefop. If replacement values are yearly, the project MUST NOT divide by the number of years again.
- **FR-018**: Job openings per occupation MUST equal Cedefop employment change plus Cedefop replacement demand, using the same source and period. If replacement values are yearly, the project MUST sum those yearly values over the period and MUST NOT divide by the number of years again.
- **FR-019**: The project MUST test the openings calculation by summing it to 1-digit groups and comparing the result with the published 1-digit openings table. A relative difference above 0.10 MUST be treated as material and reported. The 0.10 threshold MUST live in configuration.
- **FR-020**: The imbalance component MUST be used when Cedefop publishes it separately. If it is not published separately, the project MUST record that fact and continue with the remaining components.
- **FR-021**: Each available component MUST be converted to a 0 to 1 rank within its track: across the 39 Track A groups, and across the 40 Track B groups. A higher rank MUST mean more shortage pressure. For the growth component, a higher percent employment change MUST receive the higher rank. `OC63` MUST appear only in Track B.
- **FR-022**: The index MUST be the equally weighted mean of the available components.
- **FR-023**: An occupation with fewer than two available components MUST be marked as insufficient data and MUST NOT receive a low, medium, or high label.
- **FR-024**: Labels MUST be assigned by thirds inside each track: low, medium, and high. Occupations marked insufficient data MUST stay outside the thirds and MUST keep that mark. Remaining occupations MUST be sorted by index ascending, then by occupation code ascending. Track A MUST split as 13 low, 13 medium, and 13 high. Track B MUST split as 13 low, 14 medium, and 13 high. The label MUST be described as relative to other occupations, not as an absolute shortage.
- **FR-025**: Confidence MUST be the share of 1,000 recalculations, with random weights and random forecast draws, that give the same label. Confidence MUST be high at 80% or more, medium at 60% to 79%, and low below 60%.
- **FR-026**: Confidence MUST be forced to low for occupations with unreliable Eurostat data, for occupations with fewer than 10,000 people in either source, and for Track B `OC63` in every year whose employment was filled rather than published.
- **FR-027**: The project MUST compare 2025 to 2035 growth rates with the Cedefop occupation employment series and MUST explain the 5 largest differences.
- **FR-028**: The project MUST compare the index with the overall Cedefop shortage score and MUST record that this comparison is not independent validation.
- **FR-029**: The project MUST compare the top 10 occupations by shortage index on Track A, and the top 10 occupations by shortage index on Track B, with the Employment Agency's 2026 employer survey. If that survey list is missing, the comparison MUST stop and be reported.
- **FR-030**: The maintainer MUST be able to review all Track A and Track B labels. Corrections MUST fix data or method errors. The project MUST NOT change individual results to obtain a preferred ranking.
- **FR-031**: Export MUST write one versioned public results file containing both tracks, occupation names, official history, Track B filled history marked as filled, baseline outlooks with 80% ranges, low and high scenario mid values with their own 80% ranges and labeled as scenarios, percent and absolute employment change from 2025 to 2035, shortage index, label, confidence, components, replacement rate, and education mix. The education mix MUST use the Cedefop 2023 qualification shares. The file MUST name Track A's chosen model and MUST name Track B as using average, with a record that Track B had no scored horizons 3 to 5.
- **FR-032**: The public results file MUST omit `OC63` from Track A, MUST include `OC63` on Track B, and MUST leave official missing `OC63` history empty.
- **FR-033**: The public results file MUST contain only derived Bulgaria results. It MUST NOT contain Cedefop raw files.
- **FR-034**: Eurostat and Cedefop employment levels MUST stay separate. The project MUST NOT write a combined employment level.
- **FR-035**: Every parameter used by forecast, ranges, scenarios, the shortage index, confidence, or export MUST live in the project configuration file.
- **FR-036**: If a required processed table, Track A chosen model, occupation reference, or configuration setting is missing or unreadable, the project MUST stop and report the problem. It MUST NOT invent replacement official values, scores, or labels. If the optional Employment Agency survey list is missing or unreadable, only the survey comparison MUST stop and be reported, as required by FR-029. Forecast, index, and export MUST still be allowed to finish. The only allowed fill is the labeled Track B `OC63` carry-forward. The Track B average assignment is a recorded decision, not an invented official value.
- **FR-037**: Raw downloads MUST remain read-only. Every transformation MUST happen in code that reads processed tables or raw files without editing the raw files.
- **FR-038**: Two runs with the same processed inputs, configuration, and seed MUST produce identical outlooks, ranges, indexes, labels, confidence levels, and public figures. A recorded generation time MAY differ if that time is stored.
- **FR-039**: Automated tests MUST cover Track A and Track B share forecasts, the Track B average assignment and the recorded horizons 3 to 5 stop, share rescaling, track-total construction, baseline growth-rate construction, scenario paths that keep baseline shares, labeled scenario export with scenario 80% ranges, 80% ranges, horizon scaling, Track B range substitution when a horizon has no scored errors, coverage holding out the origin and checking actual later shares, official-table protection, percent-change ranking with published absolute change, replacement-rate yearly handling, openings comparison, within-track ranks, the two-component minimum, label thirds, confidence thresholds, forced-low confidence, missing required-input failures, a missing optional survey list that stops only the survey comparison, and repeat-run identity.
- **FR-040**: Source code and comments delivered by this feature MUST be in English. Maintainer sanity-check notes MAY be in English. Later site text remains a later feature and will be in Bulgarian.
- **FR-041**: This feature MUST NOT build the public site, add machine-learning models, add 3-digit forecasts, or add regional forecasts.
- **FR-042**: A forecast for a later year MUST use only data available up to the origin year 2025. A Track B fill used for that forecast MAY copy only `OC63` history up to 2025.

### Key Entities

- **Official employment history**: The processed Eurostat series with missing `OC63` values left empty. This history is published as official and is not rewritten by the fill.
- **Track A outlook**: Yearly 2026 to 2035 shares, baseline employment mid values, 80% ranges, and labeled low and high scenario mid values with their own 80% ranges for the 39 groups other than `OC63`.
- **Track B filled observation**: A copied `OC63` employment value for a year Eurostat did not publish, flagged as filled and traceable to the copied source year.
- **Track B outlook**: Yearly 2026 to 2035 shares, baseline employment mid values, 80% ranges, and labeled low and high scenario mid values with their own 80% ranges for all 40 groups, with filled history marked as filled. Track B uses average, and the record states that Track B had no scored horizons 3 to 5.
- **Track B model assignment**: The recorded decision to use average for Track B because Track A chose average and Track B had no scored horizons 3 to 5. This assignment is not a Track B backtest winner.
- **Total employment path**: The baseline, low, or high path used to turn shares into employment outlooks. Track A starts from the 2025 Track A 39-group sum. Track B starts from the 2025 Track B 40-group sum. The baseline path follows the Cedefop total growth rate. Low and high paths keep the baseline occupation shares and use the configured low or high total growth rate. The national reference path starts from the 2025 Eurostat total and is not used as the occupation multiplier.
- **Range coverage result**: The recorded share of horizons 1 to 5 cases in which the 80% range of the forecast share contained the actual later share, with the tested origin held out.
- **Shortage component**: Growth, replacement, or imbalance, ranked from 0 to 1 inside one track. Growth is percent employment change from 2025 to 2035. Absolute employment change is published beside it and is not ranked.
- **Shortage result**: The equally weighted index, the relative low, medium, high, or insufficient-data label, the confidence level, and the available components.
- **Confidence run set**: The 1,000 recalculations used to measure how often the same label returns.
- **Sanity-check record**: The growth-rate comparison, the Cedefop shortage-score comparison, the employer-survey comparison against each track's top 10 shortage-index occupations, and the hand-review note.
- **Public results file**: The single versioned file that the later site will read. It includes baseline outlooks with 80% ranges and low and high scenario mid values with their own 80% ranges, labeled as scenarios.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A maintainer can produce Track A outlooks for all 39 groups in every year from 2026 through 2035, and those 39 shares sum to 1 in 100% of forecast years.
- **SC-002**: A maintainer can produce Track B outlooks for all 40 groups in every year from 2026 through 2035, those 40 shares sum to 1 in 100% of forecast years, Track B uses average, and 100% of Track B records state that Track B had no scored horizons 3 to 5.
- **SC-003**: After forecast, 100% of originally missing official `OC63` values remain empty in the official employment table.
- **SC-004**: 100% of published baseline outlook numbers and 100% of published low and high scenario mid values include an 80% low value and an 80% high value. 100% of published low and high scenario mid values are labeled as scenarios.
- **SC-005**: On 100% of forecast runs, Track A outlooks start from the 2025 Track A 39-group sum, Track B outlooks start from the 2025 Track B 40-group sum, the national reference path starts from the published 2025 Eurostat national total, and every path uses the Cedefop total growth rate rather than the Cedefop total level.
- **SC-006**: Low and high total scenarios are both present, they keep the baseline occupation shares on 100% of forecast years, they change only the total growth rate, and 100% of their growth rates and assumptions are stored in configuration.
- **SC-007**: The coverage check records, for each track and for each scored horizon from 1 to 5, how often the 80% range of the forecast share contained the actual later share, with the tested origin held out. A horizon with no scored cases is recorded as unavailable.
- **SC-008**: 100% of 2035 outlooks are labeled as a scenario.
- **SC-009**: Each track produces a shortage index and a relative label or an insufficient-data mark for 100% of that track's occupations. 100% of those occupations also publish both percent employment change and absolute employment change from 2025 to 2035, and the ranked growth component is the percent change.
- **SC-010**: 100% of occupations with fewer than two available components are marked insufficient data and receive 0 low, medium, or high labels.
- **SC-011**: Confidence is recorded for 100% of labeled occupations, using 1,000 recalculations, and 100% of forced-low cases receive low confidence.
- **SC-012**: The sanity-check notes explain the 5 largest growth-rate differences, record the Cedefop shortage-score comparison as not independent validation, and either record the employer-survey comparison against each track's top 10 shortage-index occupations or record that the survey list was missing.
- **SC-013**: A maintainer can write one versioned public results file that contains both tracks, with 80% ranges beside baseline outlooks, low and high scenario mid values with their own 80% ranges and labeled as scenarios, confidence beside labels, and Track B named as using average after the recorded horizons 3 to 5 stop.
- **SC-014**: The public results file contains 0 Cedefop raw files and 0 invented official `OC63` history values.
- **SC-015**: Repeating forecast, index, and export with the same seed produces identical public figures on 100% of repeated runs, apart from a recorded generation time if that time is stored.
- **SC-016**: 100% of missing required-input, missing-setting, and missing Track A model failures stop with a readable report and produce no invented official values, outlooks, or labels. A missing optional survey list stops only the survey comparison and is recorded in the sanity-check notes.
- **SC-017**: The style check and the automated test suite both finish with a pass result on the delivered project.
- **SC-018**: On the current extract, `forecast`, `index`, and `export` each finish in under 5 minutes, including 1,000 range draws and 1,000 confidence runs.

## Assumptions

- Features `001-project-setup`, `002-data-pipeline`, and `003-models-backtest` are complete enough to supply official employment, Cedefop extracts, the occupation reference, track histories, backtest errors, and any completed model choice.
- The maintainer is the user of this feature. Public Bulgarian site pages are out of scope.
- The two tracks, the labeled `OC63` fill, the 2026 to 2035 outlook, the 80% range method, the shortage components, equal weights, the two-component minimum, label thirds, the 1,000-run confidence rule, the forced-low confidence rules, the sanity checks, and the public results file are already decided in `IMPLEMENTATION_PLAN.md` and the constitution. This feature adopts those decisions.
- On the current extract, Track A chose the average share model. Track B model choice stopped because horizons 3 to 5 had no scored cases. Track B uses average, the same model Track A chose. The project records that Track B had no scored horizons 3 to 5, and that this Track B assignment is not a Track B backtest winner. The later site can reuse that recorded statement.
- The forecast origin is 2025, the last published Eurostat year on the current extract. Outlook years are 2026 through 2035. 2030 is the nearer public horizon. 2035 is a scenario.
- Each track's employment outlook multiplies that track's shares by that track's own 2025 employment sum, grown by the Cedefop national growth rate. Track A uses the 2025 39-group sum. Track B uses the 2025 40-group sum after the labeled `OC63` fill. The national reference path still starts from the 2025 Eurostat national total, but it is not the occupation multiplier. This keeps Track A from absorbing the missing `OC63` share of the national total.
- Low and high total scenarios keep the baseline occupation shares and change only the total growth rate. The low and high growth rates and their assumptions are recorded in configuration during planning. Those assumptions are documented choices, not invented official observations.
- 80% ranges are built on the baseline total path and on each low and high scenario path. Low and high totals reuse the baseline occupation shares. Scenario ranges reuse the same track log-share errors as the baseline range, then convert those resampled shares with that scenario's total path.
- On the current extract, Track B can score later official years only when the target is 2018, so Track B scored errors exist only at short horizons. Track B ranges for unscored horizons use Track B's longest available scored horizon, with scaling when the requested horizon is longer, and that substitution is recorded. Track A errors are not used for Track B.
- Shortage growth uses the baseline outlook from 2025 to 2035. The ranked growth component is percent change. Absolute change in thousands of persons is published for the same occupation and years, but it is not ranked.
- Replacement demand on the current extract is yearly from 2015 through 2035. The replacement rate therefore does not divide yearly values by the number of years again. Job openings sum those yearly replacement values over the same period and also do not divide by the number of years again. The period used for the rate and for job openings is the documented projection window recorded for Cedefop, aligned with 2025 to 2035 where those years are present.
- On the current Cedefop shortage workbook, components are published separately, and `OC63` and `OC95` have no published score. Missing scores are not invented.
- Label thirds leave insufficient-data occupations outside the split. Remaining occupations are sorted by index ascending, then by occupation code ascending. Track A splits as 13 low, 13 medium, and 13 high. Track B splits as 13 low, 14 medium, and 13 high. Lowest group is low, middle group is medium, and highest group is high.
- The Employment Agency's 2026 employer survey is an external comparison list. The comparison uses each track's top 10 occupations by shortage index. If the maintainer has not supplied the survey list, the comparison stops and is reported.
- "Insufficient data" is the public meaning of a result with fewer than two components. The later site will show that meaning in Bulgarian.
- The public results file is the project's agreed exchange file for the later site. This feature writes derived Bulgaria results only. The file includes baseline outlooks with 80% ranges, and low and high scenario mid values with their own 80% ranges, labeled as scenarios.
- Cedefop citation wording and the statement that the data was modified belong on the later public site. This feature must still keep Cedefop raw files private.
- README and sanity-check notes may be written in English. Existing Bulgarian setup steps in the README stay in Bulgarian.
- Machine learning, 3-digit forecasts, regional forecasts, job-ad scraping, graduate supply, user accounts, and a database remain out of scope for v1.
- Two forecast, index, and export runs on the same processed inputs produce the same public figures.
