# Data Model: Models and Backtest

This feature reads the official Eurostat employment table and writes two derived share tracks, backtest results, and model-choice records. It does not rewrite official employment, and it does not store 2030 or 2035 outlooks.

## Configuration additions

Existing keys from features 001 and 002 remain. This feature replaces `models: null` with:

| Field | Type | Rules |
|-------|------|--------|
| `models.candidates` | list of strings | `naive`, `linear_trend`, `damped_trend`, `average` |
| `models.damped_phi` | number | `0.9` |
| `models.origins` | list of integers | 2016 through 2024 |
| `models.horizons` | list of integers | 1 through 5 |
| `models.selection_horizons` | list of integers | 3 through 5 |
| `models.break_years` | list of integers | 2011, 2019, 2021, 2024 |
| `models.share_sum_tolerance` | number | Allowed absolute difference from 1 after rescaling |
| `models.mase_guard` | string | `unavailable` |
| `models.track_a_chosen` | string or null | One candidate name after a completed Track A choice |
| `models.track_b_chosen` | string or null | One candidate name after a completed Track B choice; remains null if Track B choice stops |

`forecast_scenarios` and `shortage_index` stay `null`. Unknown keys remain invalid.

## Official employment table

Input file: `data/processed/employment.parquet`

This feature reads the table and does not change it. Missing `OC63` values stay null.

## Track A share history

File: `data/processed/track_a_shares.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `code` | string | One of the 40 groups except `OC63` |
| `year` | integer | 2011–2025 on the current extract |
| `employed_thousands` | float | Published Track A employment |
| `share` | float | Employment divided by the 39-group sum |

Validation: 39 rows per year; shares sum to 1 within `share_sum_tolerance`; `OC63` is absent.

## Track B employment history

File: `data/processed/track_b_employment.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `code` | string | One of the 40 groups |
| `year` | integer | 2011–2025 on the current extract |
| `employed_thousands` | float | Official value, or the labeled `OC63` fill |
| `filled` | boolean | True only for a copied `OC63` cell |
| `filled_from_year` | integer or null | Published source year at the start of the copy chain |

Validation: official non-`OC63` values match `employment.parquet`; official `OC63` values match when published; filled cells exist only for `OC63`; the official employment table still stores those years as null.

Current extract fills: 2014 and 2015 from 2013, 2017 from 2016, 2019–2025 from 2018.

## Track B share history

File: `data/processed/track_b_shares.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `code` | string | One of the 40 groups |
| `year` | integer | 2011–2025 on the current extract |
| `employed_thousands` | float | Track B employment, official or filled |
| `share` | float | Employment divided by the 40-group Track B sum |
| `filled` | boolean | Copied from the Track B employment row |
| `filled_from_year` | integer or null | Copied from the Track B employment row |

Validation: 40 rows per year; shares sum to 1 within `share_sum_tolerance`.

## Origin-limited Track B history

Not a full-sample published table. For each origin, Track B training uses a rebuilt fill from official employment with year `<= origin`.

## Backtest case

File: `data/processed/backtest_cases.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `track` | string | `track_a_39` or `track_b_40_filled` |
| `origin` | integer | One configured origin |
| `horizon` | integer | 1–5 |
| `target_year` | integer | `origin + horizon` |
| `model` | string | One candidate name |
| `code` | string | Occupation code in that track |
| `forecast_share` | float | Rescaled forecast share |
| `actual_share` | float | Official actual share used for scoring |
| `abs_error_pp` | float | Absolute error in percentage points of share |
| `mase` | float or null | Scaled error, or null when guarded |
| `mase_guarded` | boolean | True when in-sample naive MAE is 0 |
| `crosses_break` | boolean | True when a break year lies after the origin and on or before the target year |

Only scored cases appear in this table.

## Unavailable backtest case

File: `data/processed/backtest_unavailable.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `track` | string | Track name |
| `origin` | integer | Origin year |
| `horizon` | integer | Horizon |
| `target_year` | integer | Target year |
| `reason` | string | Why the case was not scored |

Track B rows use this table when the target year lacks official complete 40-group employment. Filled Track B actuals are not scored.

## Accuracy summary

File: `data/processed/backtest_summary.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `track` | string | Track name |
| `model` | string | Candidate name |
| `horizon` | integer or null | Horizon, or null for an occupation-level or selection-window row |
| `code` | string or null | Occupation code, or null for a track-model-horizon row |
| `n_scored` | integer | Number of scored cases in the row |
| `mae_pp` | float or null | Mean absolute error in percentage points |
| `mean_mase` | float or null | Mean available MASE |

The summary must support reports by track, model and horizon, and by occupation.

## Model choice record

Files: `data/processed/model_choice.md` and README notes; chosen names also stored in `config.yaml`.

| Field | Meaning |
|-------|---------|
| Track A decision | Chosen model, or a recorded stop |
| Track B decision | Chosen model, or a recorded stop |
| Same model | Whether both completed choices match |
| Selection window | Mean MASE on horizons 3–5 |
| Break-year sensitivity | Repeated comparison, or a statement that too few cases remained |
| Jump check | Whether break-year jumps are larger in totals than in shares |
| Reasons | Two sentences per track that completed a choice |

## State transitions

1. Official employment exists with empty `OC63` gaps.
2. Full-sample Track A and Track B histories are written.
3. Each origin trains on history up to that origin, with Track B fill limited to that origin.
4. Scored and unavailable cases are written.
5. Each track either receives one chosen model or a recorded stop.
