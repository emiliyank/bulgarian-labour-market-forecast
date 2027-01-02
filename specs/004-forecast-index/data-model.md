# Data Model: Forecast and Shortage Index

This feature reads official employment, track histories, backtest cases, Cedefop extracts, CLSSI scores, and the occupation reference. It writes outlooks, shortage results, sanity notes, and one public JSON file. It does not rewrite official employment or raw downloads.

## Configuration additions

Existing keys from features 001–003 remain. This feature replaces the two null placeholders.

### `forecast_scenarios`

| Field | Type | Rules |
|-------|------|--------|
| `origin_year` | integer | `2025` |
| `outlook_years` | list of integers | 2026 through 2035 |
| `scenario_year` | integer | `2035` |
| `n_draws` | integer | `1000` |
| `interval_low` | number | `0.10` |
| `interval_high` | number | `0.90` |
| `low_annual_gap` | number | `0.005` |
| `high_annual_gap` | number | `0.005` |
| `low_assumption` | string | Low total path is the Cedefop-grown path shifted down by 0.5 percentage points per year |
| `high_assumption` | string | High total path is the Cedefop-grown path shifted up by 0.5 percentage points per year |

### `shortage_index`

| Field | Type | Rules |
|-------|------|--------|
| `growth_start_year` | integer | `2025` |
| `growth_end_year` | integer | `2035` |
| `replacement_start_year` | integer | `2025` |
| `replacement_end_year` | integer | `2035` |
| `min_components` | integer | `2` |
| `n_confidence_runs` | integer | `1000` |
| `confidence_high` | number | `0.80` |
| `confidence_medium` | number | `0.60` |
| `openings_rel_tolerance` | number | `0.10` |
| `survey_path` | string | `data/reference/ea_employer_survey_2026.csv` |
| `education_year` | integer | `2023` |

`models.track_b_chosen` is set to `average` by this feature, with a recorded assignment rather than a Track B horizons 3–5 win. Unknown keys remain invalid.

## Inputs

| File | Role |
|------|------|
| `data/processed/employment.parquet` | Official Eurostat history; missing `OC63` stays null |
| `data/processed/track_a_shares.parquet` | Track A history |
| `data/processed/track_b_shares.parquet` | Track B history with fill flags |
| `data/processed/track_b_employment.parquet` | Track B employment and fill years |
| `data/processed/backtest_cases.parquet` | Scored share errors for ranges and coverage |
| `data/processed/cedefop_total.parquet` | Cedefop Bulgaria total used only as a growth ratio |
| `data/processed/cedefop_occupations.parquet` | Cedefop occupation employment for replacement, openings, and growth comparison |
| `data/processed/cedefop_replacement.parquet` | Yearly Cedefop replacement |
| `data/processed/cedefop_education.parquet` | Education mix |
| `data/processed/cedefop_clssi.parquet` | CLSSI score and `lsi3` imbalance |
| `data/reference/occupations.csv` | Names, slug source, example professions |
| `data/raw/cedefop/Job_openings_occupation.xlsx` | Private 1-digit openings test input |
| `data/reference/ea_employer_survey_2026.csv` | Optional survey list with column `code` |

## Total employment path

File: `data/processed/total_paths.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `path` | string | `national_reference`, `track_a_39`, or `track_b_40_filled` |
| `scenario` | string | `baseline`, `low`, or `high` |
| `year` | integer | 2025 through 2035 |
| `employed_thousands` | float | Path value |
| `growth_multiplier` | float | Year value divided by the 2025 start value |

Track occupation outlooks use `track_a_39` or `track_b_40_filled`. `national_reference` is stored and is not the occupation multiplier.

## Track outlook

Files: `data/processed/forecast_track_a.parquet`, `data/processed/forecast_track_b.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `track` | string | Track name |
| `code` | string | Eurostat occupation code in that track |
| `year` | integer | 2026–2035 |
| `share` | float | Baseline forecast share; track shares sum to 1 |
| `mid` | float | Baseline employment in thousands |
| `low80` | float | 10th percentile of baseline employment draws |
| `high80` | float | 90th percentile of baseline employment draws |
| `low_scenario` | float | Low-scenario employment mid |
| `low_scenario_low80` | float | 10th percentile of low-scenario employment draws |
| `low_scenario_high80` | float | 90th percentile of low-scenario employment draws |
| `high_scenario` | float | High-scenario employment mid |
| `high_scenario_low80` | float | 10th percentile of high-scenario employment draws |
| `high_scenario_high80` | float | 90th percentile of high-scenario employment draws |
| `scenario_label` | string or null | `scenario` for 2035 and for every low/high mid |
| `range_source_horizon` | integer | Horizon whose errors were used |
| `range_scaled` | boolean | True when errors were scaled |
| `range_substituted` | boolean | True when Track B used a shorter scored horizon |

Validation: Track A has 39 codes and no `OC63`. Track B has 40 codes. `low80 <= mid <= high80`. `low_scenario_low80 <= low_scenario <= low_scenario_high80`. `high_scenario_low80 <= high_scenario <= high_scenario_high80`. Official `employment.parquet` is unchanged.

## Coverage result

File: `data/processed/range_coverage.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `track` | string | Track name |
| `horizon` | integer | 1–5 |
| `n_scored` | integer | Hold-out cases checked |
| `n_inside` | integer | Cases whose actual share fell inside the 80% range |
| `coverage` | float or null | `n_inside / n_scored`, or null when unavailable |
| `status` | string | `scored` or `unavailable` |

## Shortage result

Files: `data/processed/shortage_track_a.parquet`, `data/processed/shortage_track_b.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `track` | string | Track name |
| `code` | string | Occupation code |
| `growth_pct` | float | Ranked growth component |
| `growth_abs_thousands` | float | Published absolute change |
| `replacement_rate` | float | Cedefop replacement rate |
| `imbalance` | float or null | `lsi3`, or null when unpublished |
| `growth_rank` | float or null | 0–1 rank |
| `replacement_rank` | float or null | 0–1 rank |
| `imbalance_rank` | float or null | 0–1 rank |
| `index` | float or null | Mean of available ranks |
| `label` | string | `low`, `medium`, `high`, or `insufficient_data` |
| `confidence` | string | `low`, `medium`, or `high` |
| `confidence_share` | float | Fraction of 1,000 matching labels, before forced-low |
| `forced_low` | boolean | True when a forced-low rule applied |
| `openings_thousands` | float | Cedefop openings used in the 1-digit test |

## Sanity-check record

File: `data/processed/sanity_checks.md`

Contains the five largest growth-rate differences, the CLSSI comparison with the non-independence statement, each track's top-10 survey comparison or a missing-list statement, the openings comparison, and the hand-review rule.

## Public results file

File: `data/output/forecast_v1.json`

See [contracts/forecast-json.md](./contracts/forecast-json.md). Official history never fills `OC63`. Track B history marks filled years. Cedefop raw contents are absent.

## State transitions

1. Track histories, backtest cases, and chosen or assigned models exist.
2. `forecast` writes total paths, track outlooks, and coverage.
3. `index` writes shortage results and sanity notes.
4. `export` writes `forecast_v1.json`.
