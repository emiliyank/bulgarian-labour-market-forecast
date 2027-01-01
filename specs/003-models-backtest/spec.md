# Feature Specification: Models and Backtest

**Feature Branch**: `003-models-backtest`

**Created**: 2027-01-01

**Status**: Draft

**Input**: User description: "003-models-backtest Share models, two-track rolling backtest, model choice"

## User Scenarios & Testing *(mandatory)*

This feature chooses how the project will forecast each occupation group's share of employment on two public tracks. The primary user is the project maintainer. After the data pipeline has produced official Eurostat employment, the maintainer needs two derived share histories, four simple share models, a rolling backtest that never uses future data, a recorded comparison of those models on each track, and one chosen model per track. This feature does not publish 2030 or 2035 employment outlooks, shortage labels, or the public site.

The two tracks are:

- **Track A, 39 groups.** Exclude `OC63`. For every year from 2011 through 2025, divide each of the other 39 groups by the sum of those 39 published employment values. These shares sum to 1.
- **Track B, 40 groups with labeled fill.** Keep all 40 groups. For each year whose `OC63` employment is missing, copy `OC63` from the previous year, even if that previous year was itself filled. Flag every filled cell and record the source year. Then divide each of the 40 groups by the 40-group sum. These shares sum to 1.

Official Eurostat employment stays unchanged. Missing `OC63` values remain empty in the official employment table. Filled Track B values are sensitivity inputs, not official Eurostat observations. The two tracks use different denominators. A Track A share and a Track B share are not the same number, and model ranking is compared only within a track.

The 40 groups are the two-digit НКПД-2011 / ISCO-08 occupations used by the earlier data feature. Armed forces stay excluded. Share models use Eurostat employment only. Cedefop employment levels are not mixed into those shares.

On the current extract, official 40-group employment is complete only in 2011, 2012, 2013, 2016 and 2018. Track B therefore fills `OC63` as follows: 2014 and 2015 copy 2013; 2017 copies 2016; 2019 through 2025 copy 2018. Track A can score later years, because the other 39 groups have published employment in every year from 2011 through 2025. Track B scores a target year only when all 40 groups have official published employment.

### User Story 1 - Build two share tracks and forecast them with simple models (Priority: P1)

A maintainer builds the Track A and Track B share histories from official Eurostat employment, then fits each of four share models on a track history and asks for a forecast a given number of years ahead. The four models are: last observed share; a linear trend on the log of the share; a damped trend on the log of the share, with damping fixed at 0.9; and the average of those three forecasts. After each model produces the track's forecasts, the project converts them back to shares where needed and rescales them so that track's shares sum to 1. Every model uses the same history-in, forecast-out behaviour on both tracks.

**Why this priority**: The backtest and the later public forecast both need the two share histories and a common set of share models. Without these, no comparison can start.

**Independent Test**: Build both track histories from the official employment table, fit each model on each track, request a forecast for a stated horizon, and confirm that the expected number of positive shares is returned, that those shares sum to 1, that official missing `OC63` values stay empty, and that repeating the same fit gives the same shares.

**Acceptance Scenarios**:

1. **Given** the official Eurostat employment table, **When** the maintainer builds Track A, **Then** `OC63` is excluded, each remaining group has a share for every year from 2011 through 2025, and the 39 shares sum to 1 in every year.
2. **Given** the official Eurostat employment table, **When** the maintainer builds Track B, **Then** every missing `OC63` year is filled by copying the previous year's `OC63` employment, including a previously filled year, every filled cell is flagged and names the copied source year, and the 40 shares sum to 1 in every year.
3. **Given** a completed Track B fill, **When** the official employment table is inspected, **Then** missing `OC63` values are still empty and no filled value has been written to the raw downloads or to the official table.
4. **Given** a Track A or Track B share history, **When** the maintainer fits the last-observed-share model and asks for any allowed horizon, **Then** each group's forecast share is its last observed share on that track, and the track's shares still sum to 1.
5. **Given** the same history, **When** the maintainer fits the linear-trend model, **Then** the model uses the log of each share, converts the forecast back to a share, and the project rescales that track's converted values so they sum to 1.
6. **Given** the same history, **When** the maintainer fits the damped-trend model, **Then** damping is 0.9 from the project configuration, the model uses the log of each share, and the track's rescaled shares sum to 1.
7. **Given** forecasts from the last-observed-share, linear-trend and damped-trend models on one track, **When** the average model is formed, **Then** each group's average share is the mean of those three forecasts, and that track's average shares are rescaled so they sum to 1.
8. **Given** any of the four models, **When** the maintainer inspects how a forecast is requested, **Then** each model accepts a share history and a horizon and returns one forecast share per occupation group in that track.
9. **Given** a share that is missing, zero, or negative on a track history used by a log-share model, **When** that model is fitted, **Then** the project stops and reports the track, group, and year. It does not invent a replacement share.
10. **Given** the same track history, model, and horizon, **When** the forecast is produced twice, **Then** both runs return the same shares.

---

### User Story 2 - Run a two-track rolling backtest without leakage (Priority: P2)

A maintainer runs the backtest command and receives a comparison of the four models on both tracks. Origins are 2016 to 2024. For each origin, every model is trained only on years up to that origin. A Track B fill used at an origin may copy only `OC63` history up to that origin. The project then forecasts 1 to 5 years ahead. Track A scores a horizon when the target year has published employment for all 39 groups. Track B scores a horizon only when the target year has official published employment for all 40 groups. Unscored Track B cases are listed as unavailable. Accuracy is reported as mean absolute error in percentage points of share, and as a scaled error against the in-sample last-observed-share error. Results are shown by track, model and horizon, and by occupation. Changing any value after the origin must not change that origin's fill, history, or forecast.

**Why this priority**: Model choice is only honest if the backtest copies a real forecast: later years stay hidden, filled Track B actuals are not treated as official, and missing official years stay unscored on Track B.

**Independent Test**: Run the backtest on both track histories, confirm that each origin used only years up to that origin, confirm Track A and Track B scoring rules, confirm that filled Track B actuals are not scored, and confirm that altering a post-origin value does not change the origin fill, history, or forecast.

**Acceptance Scenarios**:

1. **Given** official Eurostat employment and the two derived track histories, **When** the maintainer runs backtest, **Then** the command writes a comparison covering both tracks and all four models.
2. **Given** an origin from 2016 to 2024, **When** a model is trained for that origin on either track, **Then** training uses only years up to and including the origin. Later years are not used.
3. **Given** a Track B origin, **When** `OC63` is filled for that origin, **Then** the fill copies only `OC63` history up to that origin. A later published `OC63` value does not change that origin's filled history.
4. **Given** a Track A origin and a horizon of 1 to 5 years, **When** the target year has published employment for all 39 Track A groups, **Then** the backtest records the forecast share, the actual share, the absolute error in percentage points of share, and the scaled error for each model and occupation.
5. **Given** a Track B origin and a horizon of 1 to 5 years, **When** the target year has official published employment for all 40 groups, **Then** the backtest scores that case against the official actual shares.
6. **Given** a Track B origin and a horizon, **When** the target year is missing official `OC63` employment, **Then** that origin-horizon case is left unscored and is listed as unavailable. The filled Track B value is not used as if it were an official actual.
7. **Given** scored cases, **When** results are summarised, **Then** the comparison reports mean absolute error and mean scaled error by track, model and horizon, and by occupation.
8. **Given** an in-sample last-observed-share error of zero, **When** the scaled error is calculated, **Then** the project uses the configured guard and does not divide by zero. The guarded case is recorded.
9. **Given** a completed origin forecast, **When** any employment or share value after that origin is changed and the origin is repeated, **Then** that origin's fill, history, and forecast stay the same.
10. **Given** missing official employment, a missing configuration setting, or an unreadable input, **When** backtest runs, **Then** the project stops and reports the problem. It does not invent shares or scores.
11. **Given** the same official employment, configuration, and seed, **When** backtest is run twice, **Then** both runs produce the same comparison figures.

---

### User Story 3 - Choose one model per track and record why (Priority: P3)

A maintainer uses each track's backtest comparison to choose one model for all occupations in that track. The choice uses mean scaled error over horizons 3 to 5. If a track has no scored cases in those horizons, that track's model choice stops and is reported. If no other model clearly beats last-observed share in a track, last-observed share is chosen for that track and that fact is written down. Each track's comparison is repeated without forecasts that cross a survey break year, where enough scored cases remain. The maintainer also checks whether year-to-year jumps at break years are larger in totals than in shares. Both track decisions, and whether they chose the same model, are stored in the project configuration and in the README, in two sentences per track that the maintainer can reuse later.

**Why this priority**: Later forecast work needs one agreed model per track. The choice can be made only after the models and the backtest exist.

**Independent Test**: From completed comparison tables, confirm that each track either has one chosen model or a recorded stop, that configuration names any chosen model, that the README states both decisions and the reasons, and that the break-year checks are recorded.

**Acceptance Scenarios**:

1. **Given** a completed Track A comparison with scored cases in horizons 3 to 5, **When** model choice runs, **Then** exactly one of the four models is chosen for all 39 Track A occupations.
2. **Given** a completed Track B comparison with scored cases in horizons 3 to 5, **When** model choice runs, **Then** exactly one of the four models is chosen for all 40 Track B occupations.
3. **Given** a track with no scored cases in horizons 3 to 5, **When** model choice runs, **Then** that track's choice stops, the stop is reported, and no score or model is invented for that track.
4. **Given** mean scaled errors on horizons 3 to 5, **When** one model has a strictly lower mean scaled error than last-observed share and than the other candidates in that track, **Then** that model is chosen for the track.
5. **Given** mean scaled errors on horizons 3 to 5, **When** no other model has a strictly lower mean scaled error than last-observed share in that track, **Then** last-observed share is chosen for the track and the README says that nothing clearly beat it.
6. **Given** two non-naive models tied for the lowest mean scaled error in a track, and last-observed share is worse, **When** the choice is made, **Then** the simpler model is chosen in this order: linear trend, then damped trend, then the average.
7. **Given** survey break years in the Eurostat history, **When** enough scored cases remain in a track after dropping forecasts that cross a break year, **Then** that track's comparison is repeated on the remaining cases and the result is recorded beside the main choice.
8. **Given** the same break-year filter, **When** too few scored cases remain in a track, **Then** the project records that the sensitivity check could not be completed for that track and does not invent extra cases.
9. **Given** published national totals and the two track share histories, **When** the break-year jump check runs, **Then** the README records whether year-to-year jumps at break years are larger in totals than in shares.
10. **Given** a completed choice for a track, **When** the maintainer opens the project configuration and the README, **Then** any chosen model is set in configuration, and the README explains in two sentences why that track chose its model, and whether the two tracks chose the same model.
11. **Given** a later public methodology page, **When** that page is written in a later feature, **Then** it can reuse the recorded choices, including a public statement if last-observed share was chosen. This feature itself does not build that page.

---

### Edge Cases

- What happens when official `OC63` employment is missing for a year? The official employment table keeps that cell empty. Track A still builds 39-group shares for that year. Track B fills `OC63` by copying the previous year, flags the cell, and names the copied year.
- What happens when the previous Track B year was itself filled? The next missing year copies that filled value. The filled cell remains labeled as filled and names the published source year at the start of the copy chain. On the current extract, 2015 therefore names 2013, not 2014.
- What happens when a Track B origin is a year whose `OC63` value was filled? Training may use the labeled fill up to that origin. Scoring still refuses to treat a filled target year as an official actual.
- What happens when a later published `OC63` value appears after an origin? That later value must not change the earlier origin's fill, history, or forecast.
- What happens when Track B has scored cases only at horizons 1 or 2? Those cases are reported in the comparison. Model choice still uses horizons 3 to 5. If horizons 3 to 5 have no scored Track B cases, Track B model choice stops and is reported.
- What happens when a Track A target year is after the last published year? That origin-horizon case is left unscored and listed as unavailable. No actual share is invented.
- What happens when a share needed by a log-share model is missing, zero, or negative? The project stops and reports the track, group, and year.
- What happens when the in-sample last-observed-share error is zero? The scaled-error calculation uses the configured guard and records the guarded case. It does not divide by zero.
- What happens when a forecast is asked for a horizon outside 1 to 5 years? The backtest scores only horizons 1 to 5. Later forecast work may ask for longer horizons, but this feature does not publish those outlooks.
- What happens when Eurostat later publishes a previously missing `OC63` value and process is rerun? Track B uses the newly published official value for that year, still fills any remaining gaps, and still scores only official complete 40-group years.
- What happens when someone tries to compare a Track A share with a Track B share as if they were the same number, or to rank models across tracks? The project must not do that. Ranking stays inside each track.
- What happens when someone tries to train on Cedefop employment, or to mix Cedefop and Eurostat levels into one share? The project must not do that. Share models use Eurostat-derived track shares only.
- What happens when backtest is run before process has written official employment? The command stops and reports that the processed employment table is missing.
- What happens when configuration still has an empty models setting at the start of this feature? Backtest may run the four candidate models on both tracks. After model choice, each chosen model must be stored in configuration. A track whose choice stopped keeps that track's chosen-model setting empty and records the stop.
- What happens when raw files are present? Backtest reads official processed employment and published totals. It does not edit raw files.
- What happens when a required configuration setting for origins, horizons, damping, or the scaled-error guard is missing? The project stops and reports the setting. It does not guess the value.
- What happens when the first Track B year has no previous `OC63` value to copy? The current extract publishes `OC63` in 2011, so a fill is not required at the start of the series. If a later extract left the first year empty, Track B stops and reports that it cannot copy a previous year. It does not invent a starting value.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The project MUST build Track A shares for the 39 groups other than `OC63`. For every year from 2011 through 2025, each Track A share MUST be that group's published employment divided by the sum of the 39 published Track A values. The 39 shares MUST sum to 1 in every year.
- **FR-002**: The project MUST build Track B shares for all 40 groups. For each year whose `OC63` employment is missing, Track B MUST copy `OC63` from the previous year, including a previously filled year. Every filled cell MUST be flagged, MUST name the published source year at the start of the copy chain, and MUST NOT be written to raw downloads or to the official employment table.
- **FR-003**: After the Track B fill, each Track B share MUST be that group's employment, official or filled, divided by the 40-group sum. The 40 shares MUST sum to 1 in every year.
- **FR-004**: Official Eurostat employment MUST stay unchanged. Missing `OC63` values MUST remain empty in the official employment table.
- **FR-005**: The project MUST provide four share models: last observed share; linear trend on the log of the share; damped trend on the log of the share with damping fixed at 0.9; and the average of those three forecasts.
- **FR-006**: Each model MUST accept a share history and a horizon and MUST return one forecast share for each occupation group in the track being forecast.
- **FR-007**: Linear-trend, damped-trend and average forecasts MUST be converted back to shares where needed and MUST then be rescaled so the track's shares sum to 1.
- **FR-008**: Last-observed-share forecasts MUST use each group's last observed share on that track and MUST keep the track's shares summing to 1.
- **FR-009**: If a share needed by a log-share model is missing, zero, or negative, the project MUST stop and report the track, group, and year.
- **FR-010**: The backtest command MUST become available in this feature. Forecast, index, and export MUST remain unavailable until their later features.
- **FR-011**: Backtest MUST evaluate the four models on both tracks, using origins 2016 to 2024 and horizons 1 to 5 years.
- **FR-012**: For each origin, every model MUST be trained only on years up to that origin. A forecast for a later year MUST NOT use data after its origin.
- **FR-013**: A Track B fill used at an origin MUST copy only `OC63` history up to that origin. A later published `OC63` value MUST NOT change an earlier origin's filled history or forecast.
- **FR-014**: Track A MUST score a horizon when the target year has published employment for all 39 Track A groups.
- **FR-015**: Track B MUST score a horizon only when the target year has official published employment for all 40 groups. Unscored Track B cases MUST be listed as unavailable. Filled `OC63` actuals MUST NOT be scored as official observations.
- **FR-016**: Backtest MUST calculate mean absolute error in percentage points of share, and scaled error against the in-sample last-observed-share error.
- **FR-017**: If the in-sample last-observed-share error is zero, the scaled-error calculation MUST use a configured guard and MUST NOT divide by zero.
- **FR-018**: Backtest MUST report results by track, model and horizon, and by occupation, and MUST write a comparison that a later run can recreate.
- **FR-019**: The project MUST include a leakage check: changing values after an origin MUST NOT change that origin's fill, history, or forecast.
- **FR-020**: Model choice MUST select one model per track, for all occupations in that track, by mean scaled error over horizons 3 to 5.
- **FR-021**: If a track has no scored cases in horizons 3 to 5, the project MUST stop that track's model choice and report it. It MUST NOT invent scores.
- **FR-022**: A candidate model MUST be treated as clearly better than last-observed share only when its mean scaled error on horizons 3 to 5 is strictly lower. If no candidate clearly beats last-observed share in a track, last-observed share MUST be chosen for that track and the README MUST say so.
- **FR-023**: If two non-naive models tie for the lowest mean scaled error in a track and last-observed share is worse, the project MUST choose the simpler model in this order: linear trend, then damped trend, then the average.
- **FR-024**: The project MUST repeat each track's model comparison without forecasts that cross a survey break year, where enough scored cases remain. If too few cases remain, it MUST record that the sensitivity check could not be completed for that track.
- **FR-025**: The project MUST check whether year-to-year jumps at break years are larger in national totals than in shares, and MUST record the result.
- **FR-026**: After model choice, each chosen model MUST be stored in the project configuration, and the README MUST record both track decisions, whether they chose the same model, and the reasons in two sentences per track.
- **FR-027**: If last-observed share is chosen for a track, the recorded decision MUST state that nothing clearly beat it, so a later public page can repeat that statement.
- **FR-028**: Model ranking MUST be compared only within a track. The project MUST NOT treat a Track A share and a Track B share as the same number.
- **FR-029**: Every parameter used by the track histories, models, backtest, or model choice, including damping, origins, horizons, the selection window, and the scaled-error guard, MUST live in the project configuration file.
- **FR-030**: If a required official employment table, total series, configuration setting, or occupation list is missing or unreadable, the project MUST stop and report the problem. It MUST NOT invent replacement official values. The only allowed fill is the labeled Track B `OC63` carry-forward.
- **FR-031**: Share models and the backtest MUST use Eurostat-derived track shares. They MUST NOT combine Eurostat and Cedefop employment levels.
- **FR-032**: Raw downloads MUST remain read-only. Every transformation MUST happen in code that reads processed tables or raw files without editing the raw files.
- **FR-033**: Two runs with the same processed inputs, configuration, and seed MUST produce identical track histories, model forecasts, backtest scores, and model choice.
- **FR-034**: Automated tests MUST cover Track A share construction, Track B labeled fill, official-table protection, the four models, share rescaling, origin-only training, Track B origin-limited fill, Track A and Track B scoring rules, unscored filled actuals, scaled-error guarding, leakage, model-choice rules, the stop when a track has no horizons 3 to 5 scores, and missing-input failures.
- **FR-035**: Source code and comments delivered by this feature MUST be in English. README notes that record the model choices MAY be in English, because they are maintainer working notes; later site text that repeats the choices will be in Bulgarian.
- **FR-036**: This feature MUST NOT publish 2030 or 2035 employment outlooks, 80% ranges, shortage labels, public forecast export, or the public site.
- **FR-037**: This feature MUST NOT add machine-learning models, occupation-specific model choices, 3-digit forecasts, or regional forecasts.

### Key Entities

- **Official employment table**: The processed Eurostat series with missing `OC63` values left empty. This table is an input and is not rewritten by the fill.
- **Track A share history**: The 39 occupation shares for every year from 2011 through 2025, excluding `OC63`, each year summing to 1.
- **Track B filled observation**: A copied `OC63` employment value for a year Eurostat did not publish, flagged as filled and traceable to the copied source year.
- **Track B share history**: The 40 occupation shares after the labeled `OC63` fill, each year summing to 1.
- **Share model**: One of the four candidate methods that turns a track share history and a horizon into forecast shares that sum to 1 on that track.
- **Backtest origin**: A year from 2016 to 2024 at which models are trained on history up to that origin and then asked to forecast 1 to 5 years ahead.
- **Backtest case**: One track, origin, horizon, model, and occupation. Track A scores it when the 39 groups have published actuals. Track B scores it only when all 40 groups have official published actuals.
- **Accuracy summary**: Mean absolute error in percentage points of share, and mean scaled error, reported by track, model and horizon, and by occupation.
- **Model choice**: The single model selected for all occupations in a track, or a recorded stop if that track has no scored cases in horizons 3 to 5, with the comparison window, any break-year sensitivity result, and the recorded reasons.
- **Break-year jump check**: The comparison of year-to-year changes at survey break years in national totals and in shares.
- **Chosen-model setting**: The configuration values that later forecast work will read for Track A and Track B.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A maintainer can build Track A shares for all 39 groups in every year from 2011 through 2025, and those 39 shares sum to 1 in 100% of years.
- **SC-002**: A maintainer can build Track B shares for all 40 groups in every year from 2011 through 2025, 100% of filled `OC63` cells are flagged and name the copied year, and the 40 shares sum to 1 in 100% of years.
- **SC-003**: After Track B is built, 100% of originally missing official `OC63` values remain empty in the official employment table.
- **SC-004**: A maintainer can fit each of the 4 share models on each track and obtain forecast shares that sum to 1 on that track.
- **SC-005**: Repeating the same model fit and horizon produces identical shares on 100% of repeated runs.
- **SC-006**: 100% of origin forecasts in the backtest use only years up to that origin, and 100% of Track B fills at an origin use only `OC63` history up to that origin.
- **SC-007**: Changing any value after an origin changes 0 origin fills, histories, or forecasts in the leakage check.
- **SC-008**: 100% of Track B target years without official complete 40-group employment remain unscored, are listed as unavailable, and receive 0 invented official actuals.
- **SC-009**: The backtest comparison reports mean absolute error and mean scaled error for both tracks and all 4 models, by horizon and by occupation, for every scored case.
- **SC-010**: A maintainer can recreate both comparison tables by running the backtest command once, and a second run reproduces the same figures.
- **SC-011**: Each track with scored cases in horizons 3 to 5 receives exactly 1 chosen model, stored in configuration. A track with no such cases stops model choice, records the stop, and receives 0 invented scores.
- **SC-012**: If no candidate has a strictly lower mean scaled error than last-observed share on horizons 3 to 5 in a track, last-observed share is chosen for that track and the README states that nothing clearly beat it.
- **SC-013**: The README records both track decisions, whether they chose the same model, and a 2-sentence reason for each track that completed a choice.
- **SC-014**: The break-year sensitivity comparison and the totals-versus-shares jump check are both recorded, including an explicit statement if too few cases remain for a track's sensitivity comparison.
- **SC-015**: 100% of missing-input, missing-setting, and invalid-share failures stop with a readable report and produce no invented official values or scores.
- **SC-016**: The style check and the automated test suite both finish with a pass result on the delivered project.

## Assumptions

- Features `001-project-setup` and `002-data-pipeline` are complete: the project installs, download and process work, the official Eurostat employment table exists with missing `OC63` left empty, and later commands other than backtest are still unavailable.
- The maintainer is the user of this feature. Public Bulgarian site text is out of scope.
- The two tracks, the labeled `OC63` fill, the four candidate models, damping of 0.9, the share-then-rescale method, origins 2016 to 2024, horizons 1 to 5, the Track A and Track B scoring rules, the horizons 3 to 5 selection window, the one-model-per-track rule, the leakage rule, and the README decision record are already decided in `IMPLEMENTATION_PLAN.md` and the constitution. This feature adopts those decisions.
- Phase 1 recorded that the official Eurostat extract publishes all 40 groups only in 2011, 2012, 2013, 2016 and 2018. `OC63` has no published value in 2014, 2015, 2017, and 2019 through 2025. Those official gaps stay empty. The other 39 groups have published employment in every year from 2011 through 2025.
- On the current extract, Track B fills `OC63` as 2014 and 2015 from 2013, 2017 from 2016, and 2019 through 2025 from 2018. Those filled numbers are not official Eurostat values.
- On the current extract, Track B can score a later official year only when the target is 2018. Origins 2016 to 2024 therefore have no Track B scored cases in horizons 3 to 5, so Track B model choice stops and is reported unless a later official extract publishes more complete 40-group years. Track A can still complete model choice.
- A filled Track B year may extend Track B training history. It is not scored as if it were an official actual.
- "Clearly beats last-observed share" means a strictly lower mean scaled error on horizons 3 to 5. Exact ties with last-observed share keep last-observed share.
- Mean scaled error over horizons 3 to 5 is the average of the scored occupation-level scaled errors in that track for horizons 3, 4 and 5.
- Survey break years used by the sensitivity checks are the published Eurostat break years already recorded for the national total: 2011, 2019, 2021 and 2024. A forecast crosses a break year when a break year lies after the origin and on or before the target year.
- The break-year sensitivity comparison is repeated for a track only when at least one scored case remains in horizons 3 to 5 after dropping forecasts that cross a break year. The sensitivity result is recorded beside the main choice. It does not by itself replace the main choice.
- The totals-versus-shares jump check uses published national totals, Track A 39-group shares, and Track B 40-group shares. It does not invent official occupation values.
- When a Track B fill copies a previously filled year, the filled cell records both that it was filled and the published source year at the start of the copy chain.
- Multiplying rescaled shares by a total employment path belongs to the later forecast feature. This feature forecasts and scores shares, and it checks break-year jumps in totals versus shares.
- 80% ranges, 2026-2035 outlooks, shortage labels, confidence, public JSON export, and the public site belong to later features.
- Cedefop tables are not inputs to the share models or the backtest.
- The scaled-error guard value is a configuration parameter chosen during planning and then recorded. It is not an invented labour-market value.
- README model-choice notes may be written in English. Existing Bulgarian setup steps in the README stay in Bulgarian. If last-observed share is chosen, the README records that fact so a later public page can say so.
- Two backtest runs on the same processed inputs produce the same comparison figures.
- Machine learning remains out of scope for v1.
- If Track B model choice stops on the current extract, later forecast work for Track B cannot start until a chosen Track B model exists. This feature reports that stop rather than inventing a Track B model.
