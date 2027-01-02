# Research: Forecast and Shortage Index

## Dependencies and modules

**Decision**: Keep the existing Python 3.12, `uv`, pandas, numpy, statsmodels, pyarrow, openpyxl, and typer stack. Add no new runtime library. Implement `forecast.py`, `shortage.py`, and `export.py`, and make `forecast`, `index`, and `export` available CLI commands.

**Rationale**: The constitution already names this stack. Forecast, ranking, resampling, and JSON export can be done with the current libraries. Principle VII keeps v1 small.

**Alternatives considered**:
- Add a dedicated forecasting or ranking library: rejected by Principle VII.
- Put forecast, index, and export in one module: rejected; the repository layout already separates those three commands.

## Track models and Track B assignment

**Decision**: Track A uses `models.track_a_chosen`. If that value is missing, Track A forecast stops. Track B uses `average`, writes `models.track_b_chosen: average`, and records that Track B had no scored horizons 3 to 5. The notes state that average was assigned because it is the model Track A chose, not because Track B won a horizons 3 to 5 comparison.

**Rationale**: The clarified spec requires both public tracks. On the current extract, Track A chose `average` and Track B choice stopped.

**Alternatives considered**:
- Leave Track B unpublished: rejected by the clarified spec and by Principle VI, which requires both tracks.
- Reopen Track B choice on horizons 1 to 2: rejected; the user assigned `average` instead.

## Track totals, national reference path, and scenarios

**Decision**: Compute the Cedefop national growth multiplier for year `t` as `cedefop_total_t / cedefop_total_2025` from `cedefop_total.parquet`. Do not copy Cedefop employment levels onto any Eurostat starting total.

- Track A baseline total in year `t` = 2025 Track A 39-group sum × that multiplier.
- Track B baseline total in year `t` = 2025 Track B 40-group sum, after the labeled `OC63` fill, × that multiplier.
- National reference path in year `t` = 2025 Eurostat `TOTAL` × that multiplier. Occupation outlooks are not multiplied by this national path.
- Occupation baseline employment = track share × track baseline total.

Low and high scenarios keep the baseline occupation shares and change only the total path:

- Let `g_t = multiplier_t - 1`.
- Low multiplier in year `t` = `1 + g_t - 0.005 * (t - 2025)`.
- High multiplier in year `t` = `1 + g_t + 0.005 * (t - 2025)`.

By 2035 this is a 5 percentage-point downward or upward shift from the Cedefop cumulative change. Store `low_annual_gap: 0.005`, `high_annual_gap: 0.005`, and those assumptions in `config.yaml`. These gaps are scenario assumptions, not official observations.

**Rationale**: The clarified spec uses each track's own 2025 sum so Track A does not absorb `OC63` or the national-total gap. Year-specific Cedefop multipliers give a 2026–2035 path, not only a 2035 endpoint. The additive gap keeps low below baseline and high above baseline even when the Cedefop total declines.

**Alternatives considered**:
- Multiply both tracks by the Eurostat national total: rejected by clarification.
- Scale the Cedefop change by 0.5 and 1.5: rejected; a declining baseline would reverse the meaning of low and high employment.
- Invent fixed low and high employment levels: rejected by Principle I.

## Share forecasts and employment outlooks

**Decision**: Fit the assigned model on each track's 2011–2025 share history and forecast horizons 1 to 10, covering 2026–2035. Rescale each track's shares to sum to 1. Multiply by the track total path. Store yearly baseline mid values. Label every 2035 row as a scenario. Use only history through 2025. A Track B fill used for this forecast may copy only `OC63` history through 2025.

**Rationale**: The spec requires yearly outlooks, origin 2025, and no leakage.

**Alternatives considered**:
- Forecast only 2030 and 2035: rejected; the spec asks for 2026–2035.
- Train on Cedefop employment: rejected by Principle III.

## 80% ranges, Track B horizon substitution, and coverage

**Decision**: Build ranges separately for each track from that track's scored backtest errors of the assigned model.

- Log-share error = `log(actual_share) - log(forecast_share)`.
- Use 1,000 draws, seed `42`.
- For horizon `h` with scored errors, resample those errors, add them to the forecast log share, convert with `exp`, and rescale the track to sum to 1.
- If 5-year errors exist and `h > 5`, scale the 5-year errors by `sqrt(h / 5)`.
- If Track B has no scored errors for horizon `h`, use Track B errors from the longest scored horizon `h0 < h`, scale by `sqrt(h / h0)`, and record the substitution. On the current extract, Track B scored horizons are 1 and 2 only.
- If Track A lacks errors for a needed horizon, stop Track A ranges. Do not borrow the other track's errors.
- Employment draws = share draws × the baseline track total.
- The 80% range is the 10th and 90th percentiles of the employment draws.
- Low and high scenario mids keep the same resampled shares and convert them with that scenario's total path. Each scenario mid stores its own 10th and 90th employment percentiles.
- If a converted share is not positive, stop and report the track, code, and draw.

Coverage check: for each origin and scored horizon 1 to 5, rebuild the 80% share range from that track's errors after holding out the tested origin, then record whether the official actual share fell inside the range. If a track has no scored cases at a horizon, record coverage as unavailable.

**Rationale**: The spec requires residual resampling, horizon scaling, Track B substitution, and a hold-out coverage check. Share coverage matches the backtest, which scored shares rather than a Cedefop-grown total path.

**Alternatives considered**:
- Borrow Track A errors for Track B: rejected by the spec.
- Use a normal interval from MASE: rejected; the implementation plan chose residual resampling.
- Check coverage on employment after applying the future total path: rejected; that path was not part of the backtest actuals.

## Shortage components, ranks, and labels

**Decision**:

- Growth percent = `(employed_2035 - employed_2025) / employed_2025` on the track baseline outlook. Also store absolute change in thousands. Rank percent change. Higher growth means more shortage pressure.
- Replacement period is 2025–2035. Because replacement values are yearly, average yearly replacement is the mean of the 11 yearly Cedefop values. Average employment is the mean Cedefop occupation employment over the same years. Replacement rate = average yearly replacement / average employment. Do not divide by 11 again.
- Job openings for the test = Cedefop employment change from 2025 to 2035 + the sum of yearly Cedefop replacement over 2025–2035.
- Imbalance = published `lsi3` when present. `OC63` and `OC95` have no CLSSI row; do not invent a score.
- Convert each available component to a 0–1 rank inside the track: average rank for ties, then `(rank - 1) / (n_available - 1)`. If only one group has the component, that rank is 0.5. Higher value gets a higher rank.
- Index = equally weighted mean of available component ranks. Fewer than two components → `insufficient_data`.
- Label thirds after sorting by index ascending, then by occupation code ascending. Track A: 13 low, 13 medium, 13 high. Track B: 13 low, 14 medium, 13 high. Insufficient-data occupations are left out of the thirds and keep that mark.

**Rationale**: These rules make the deferred planning items testable. Percent growth compares occupations of different sizes. Stable code order resolves boundary ties without hand edits.

**Alternatives considered**:
- Rank absolute employment change: rejected by clarification.
- Drop tied occupations into the lower label: rejected; code order is stable and documented.
- Invent CLSSI scores for `OC63` and `OC95`: rejected by Principle I.

## Confidence

**Decision**: Recalculate each labeled occupation 1,000 times with seed `42`.

- Draw component weights from a Dirichlet distribution with equal concentration 1, then keep only available components and renormalize.
- Draw one employment path from the stored baseline range draws, recompute percent growth, rebuild ranks, index, and labels.
- Confidence share = fraction of runs that return the original label.
- High if share `>= 0.80`, medium if `0.60 <= share < 0.80`, low if share `< 0.60`.
- Then force low confidence if the Eurostat series has any `flag_unreliable` year, if 2025 Eurostat employment is below 10.0 thousand, if any Cedefop 2025–2035 cell is flagged small, or if the row is Track B `OC63`.

**Rationale**: The spec requires random weights, random forecast draws, and the forced-low rules. Dirichlet weights stay positive and sum to 1.

**Alternatives considered**:
- Use independent uniform weights without renormalizing: rejected; the index is a weighted mean of ranks.
- Skip forced-low after a high run share: rejected by the spec.

## Openings test, sanity checks, and survey list

**Decision**: `index` reads the private `Job_openings_occupation.xlsx` only for the 1-digit test. Sum 2-digit openings to major groups and compare with the Bulgaria 1-digit openings for the same 2025–2035 window. Record every difference. Treat a relative difference above `0.10` as material and explain it. Do not rewrite openings to force a match. If the private file is missing, stop and report it.

Sanity notes in `data/processed/sanity_checks.md` and English README notes:

- Compare 2025–2035 percent growth with Cedefop occupation employment and explain the 5 largest absolute differences.
- Compare each track's index with published CLSSI `lsi` and state that this is not independent validation.
- Compare each track's top 10 shortage-index occupations with `data/reference/ea_employer_survey_2026.csv` if that maintainer list exists. Required columns: `code`. If the file is missing, record that the comparison could not be completed. Do not invent survey ranks.
- Record that label review may change data or method only.

**Rationale**: The spec requires these checks and forbids invented survey ranks. The survey file is not currently in the repository, so the missing-list path must be explicit.

**Alternatives considered**:
- Scrape the Employment Agency survey: rejected by v1 scope.
- Fail the whole index command when the survey list is missing: rejected; the spec says that comparison stops and is reported.

## Public JSON export

**Decision**: Write `data/output/forecast_v1.json` with version `1.0.0`. Use 2-digit codes. Build `slug` from the English occupation name: lowercase, ASCII, hyphen-separated. Official history uses Eurostat values and leaves missing `OC63` empty. Track B history uses the labeled fill and marks filled years. Baseline forecasts include `mid`, `low80`, and `high80`. Low and high scenario mid values are stored with their own 80% ranges and labeled as scenarios. Include percent and absolute change, shortage fields, replacement rate, and education-mix shares from Cedefop 2023, the last historical qualification year. `generated_at` may change between runs; all figures must stay identical for the same seed.

**Rationale**: The constitution names this exchange file. Principle VI requires a range beside every published forecast number. Scenario mids stay labeled as scenarios and carry their own 80% ranges.

**Alternatives considered**:
- Publish only 2030 and 2035: rejected; yearly outlooks are already required.
- Put Cedefop raw rows in the JSON: rejected by Principle II.

## Configuration, CLI, and tests

**Decision**: Replace `forecast_scenarios: null` and `shortage_index: null` with typed mappings for origin year, outlook years, resample counts, interval percentiles, scenario gaps, replacement period, rank rules, confidence thresholds, openings tolerance, and the optional survey path. `forecast` writes outlook tables and coverage notes. `index` writes shortage tables and sanity notes. `export` writes the JSON. Each command exits `0` on success and `1` on a missing input, without inventing values.

Unit tests use synthetic fixtures for totals, ranges, ranks, labels, confidence, forced-low rules, official-table protection, and missing-input failures. Live `forecast && index && export` needs the private Cedefop files and processed tables.

**Rationale**: Principle V requires every parameter in `config.yaml` and tests for every calculation.

**Alternatives considered**:
- Keep scenario gaps only in code: rejected by Principle V.
- Require the survey file for unit tests: rejected; the missing-list path is a recorded outcome.
