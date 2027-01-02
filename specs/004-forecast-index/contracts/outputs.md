# Output Table Contract

Later commands and the maintainer read these files. Paths are relative to the repository root. Field rules are in [data-model.md](../data-model.md).

## Forecast outputs

| File | Grain | Notes |
|------|-------|-------|
| `data/processed/total_paths.parquet` | path-scenario-year | National reference plus both track totals |
| `data/processed/forecast_track_a.parquet` | code-year | 39 groups, baseline range, labeled scenario mids with scenario ranges |
| `data/processed/forecast_track_b.parquet` | code-year | 40 groups, baseline range, labeled scenario mids with scenario ranges |
| `data/processed/range_coverage.parquet` | track-horizon | Hold-out coverage or unavailable |

## Index outputs

| File | Grain | Notes |
|------|-------|-------|
| `data/processed/shortage_track_a.parquet` | code | Ranked percent growth, published absolute change, label, confidence |
| `data/processed/shortage_track_b.parquet` | code | Same fields; includes `OC63` |
| `data/processed/sanity_checks.md` | notes | Growth, CLSSI, survey, openings, hand-review |

## Export output

| File | Notes |
|------|-------|
| `data/output/forecast_v1.json` | Public exchange file for the later site |

## Protection rules

- Official `employment.parquet` is read-only in this feature.
- Filled Track B values stay out of `data/raw/` and out of the official table.
- No output adds a Eurostat employment level to a Cedefop employment level.
- Cedefop raw files are not copied into processed notes or JSON.
