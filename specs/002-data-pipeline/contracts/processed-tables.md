# Processed Table Contract

Later features read these files. Paths are relative to the repository root. Field rules are in [data-model.md](../data-model.md).

## Eurostat

| File | Grain | Notes |
|------|-------|-------|
| `data/processed/employment.parquet` | code-year | Includes `TOTAL` and the 40 groups. Null employment is allowed only when Eurostat published no value. |
| `data/processed/employment_shares.parquet` | code-year | 40 groups, complete years only. Shares sum to 1 in each of those years. |

## Cedefop

| File | Grain | Notes |
|------|-------|-------|
| `data/processed/cedefop_occupations.parquet` | code-year | Thousands of persons, forecast flag, small-cell flag |
| `data/processed/cedefop_replacement.parquet` | code-year | Yearly source values; `period_start` equals `period_end` |
| `data/processed/cedefop_education.parquet` | code-year-qualification | Four education levels |
| `data/processed/cedefop_total.parquet` | year | Bulgaria total used for the sum check |
| `data/processed/cedefop_clssi.parquet` | code | Published scores for groups present on the Bulgaria sheet |

## Reference and exploration

| File | Notes |
|------|-------|
| `data/reference/occupations.csv` | 40 rows, official and everyday Bulgarian names |
| `data/processed/exploration.md` | Gap, missing cells, breaks, weak series |
| `data/processed/eurostat_series.png` | Maintainer chart |

## Separation rule

No processed file contains a column that adds, averages, or otherwise combines a Eurostat employment level with a Cedefop employment level.

## Privacy rule

Raw Cedefop Skills Forecast files and the raw CLSSI workbook are inputs only. They are not part of this contract and must not be committed.
