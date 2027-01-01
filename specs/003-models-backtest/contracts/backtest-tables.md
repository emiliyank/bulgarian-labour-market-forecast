# Backtest Table Contract

Later features read these files. Paths are relative to the repository root. Field rules are in [data-model.md](../data-model.md).

## Inputs

| File | Notes |
|------|-------|
| `data/processed/employment.parquet` | Official Eurostat employment. Missing `OC63` stays null. Read-only for this feature. |

## Derived track histories

| File | Grain | Notes |
|------|-------|-------|
| `data/processed/track_a_shares.parquet` | code-year | 39 groups, `OC63` excluded, shares sum to 1 |
| `data/processed/track_b_employment.parquet` | code-year | 40 groups, labeled `OC63` fill, official table unchanged |
| `data/processed/track_b_shares.parquet` | code-year | 40 groups after the labeled fill, shares sum to 1 |

## Backtest outputs

| File | Grain | Notes |
|------|-------|-------|
| `data/processed/backtest_cases.parquet` | track-origin-horizon-model-code | Scored cases only |
| `data/processed/backtest_unavailable.parquet` | track-origin-horizon | Unscored cases, including Track B years without official `OC63` |
| `data/processed/backtest_summary.parquet` | track-model plus horizon or occupation | MAE and mean MASE |
| `data/processed/model_choice.md` | track | Choice or stop, sensitivity, jump check, two-sentence reasons |

## Separation and fill rules

- No output combines Eurostat and Cedefop employment levels.
- Filled Track B `OC63` values appear only in Track B tables and are flagged.
- Official `employment.parquet` is not a Track B output and keeps missing `OC63` empty.
- Track A shares and Track B shares are not interchangeable.

## Choice settings

Completed chosen model names are stored in `config.yaml` under `models.track_a_chosen` and `models.track_b_chosen`. A stopped Track B choice leaves `models.track_b_chosen` null.
