# Data Model: Data Pipeline

This feature stores source downloads, a hand-written occupation reference, and processed Bulgaria tables. It does not store forecasts or shortage labels. Eurostat levels and Cedefop levels stay in separate tables.

## Configuration additions

Existing keys from feature 001 remain. This feature adds:

| Field | Type | Rules |
|-------|------|--------|
| `sources.eurostat.url` | string | Official JSON extract URL, including Bulgaria filters |
| `sources.clssi.url` | string | Public CLSSI workbook URL |
| `sources.cedefop_dir` | path string | Local private folder, starter value `data/raw/cedefop` |
| `pipeline.occupation_codes` | list of 40 strings | Appendix A codes, no armed forces |
| `pipeline.cedefop_country` | string | `Bulgaria` |
| `pipeline.cedefop_small_persons` | integer | `10000` |
| `pipeline.cedefop_sum_tolerance_thousands` | number | `30.0` |
| `pipeline.eurostat_small_thousands` | number | `10.0` |
| `pipeline.jump_pct` | number | `50` |
| `pipeline.http_timeout_seconds` | number | Download timeout |
| `pipeline.expected_total.2011` | number | Current official check value `2962.2` |
| `pipeline.expected_total.2025` | number | Current official check value `2921.1` |
| `pipeline.eurostat_updated` | string | Current official update stamp `2026-12-10` |

Unknown keys remain invalid. Relative paths resolve against the directory that contains `config.yaml`.

## Download sidecar

| Field | Meaning |
|-------|---------|
| `source` | `eurostat` or `clssi` |
| `url` | Requested URL |
| `downloaded_at` | UTC timestamp |
| `http_status` | Successful status code |
| `path` | Saved raw file |

The raw payload file is not edited after a successful download.

## Eurostat employment observation

Processed file: `data/processed/employment.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `code` | string | `TOTAL` or one of the 40 Appendix A codes |
| `year` | integer | Published year |
| `employed_thousands` | float or null | Published thousands of persons; null if Eurostat published no value |
| `flag_break` | boolean | True when status contains `b` |
| `flag_unreliable` | boolean | True when status contains `u` |

Validation:
- one row per kept code and year present in the extract
- no duplicate code-year pairs
- current extract years are 2011–2025
- `TOTAL` 2011 and 2025 match the configured official check values, unless a recorded official revision updates those parameters
- missing `OC63` values stay null

## Occupation share

Processed file: `data/processed/employment_shares.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `code` | string | One of the 40 groups |
| `year` | integer | Year in which all 40 groups have published values |
| `share` | float | Occupation employment divided by the 40-group sum |

Validation: for each complete year, 40 shares are present and sum to 1 within floating-point tolerance. Incomplete years produce no share rows.

## Cedefop occupation employment

Processed file: `data/processed/cedefop_occupations.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `code` | string | Appendix A code |
| `year` | integer | Year column from the source |
| `employed_thousands` | float | Persons divided by 1000 |
| `is_forecast` | boolean | True when year is after the workbook last historical year |
| `flag_small` | boolean | True when original persons are below 10000 |

## Cedefop replacement demand

Processed file: `data/processed/cedefop_replacement.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `code` | string | Appendix A code |
| `year` | integer | Source year; current file is yearly |
| `period_start` | integer | Equal to `year` while the source is yearly |
| `period_end` | integer | Equal to `year` while the source is yearly |
| `replacement_thousands` | float | Persons divided by 1000 |
| `is_forecast` | boolean | Same last-historical rule as employment |
| `flag_small` | boolean | True when original persons are below 10000 |

## Cedefop education mix

Processed file: `data/processed/cedefop_education.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `code` | string | Appendix A code |
| `year` | integer | Source year |
| `qualification` | string | `low`, `medium_general`, `medium_vocational`, or `high` |
| `employed_thousands` | float | Persons divided by 1000 |
| `is_forecast` | boolean | Same last-historical rule |
| `flag_small` | boolean | True when original persons are below 10000 |

The source `Total` qualification row is not stored as a fifth education level.

## Cedefop total employment

Processed file: `data/processed/cedefop_total.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `year` | integer | Source year |
| `employed_thousands` | float | Bulgaria total, persons divided by 1000 |
| `is_forecast` | boolean | Same last-historical rule |

Validation: for each year, the 40 occupation employment values sum to this total within the configured tolerance.

## CLSSI score

Processed file: `data/processed/cedefop_clssi.parquet`

| Field | Type | Rules |
|-------|------|--------|
| `code` | string | Mapped Appendix A code |
| `name_en` | string | Published occupation name |
| `skill_group` | string | Published main occupation group |
| `lsi` | float | Published Labour Shortage Index |
| `lsi_components` | string | Published component string |
| `lsi1` | integer | First published component |
| `lsi2` | integer | Second published component |
| `lsi3` | integer | Third published component |

Current Bulgaria coverage is 38 groups. `OC63` and `OC95` are absent and must not be invented.

## Occupation reference

File: `data/reference/occupations.csv`

| Field | Rules |
|-------|--------|
| `code` | Appendix A code |
| `name_en` | English group name |
| `name_bg_official` | Copied from the НСИ НКПД-2011 publication |
| `name_bg_simple` | Short everyday Bulgarian name |
| `major_group` | First digit of `code` |
| `example_professions` | 3–6 professions, `|`-separated |

Exactly 40 rows. No armed-forces row.

## Exploration outputs

| File | Contents |
|------|----------|
| `data/processed/exploration.md` | Gap explanation, missing-cell list, break-flag comparison, small/unreliable/jumpy series |
| `data/processed/eurostat_series.png` | 40 Eurostat series with break years marked |
| `notebooks/01_explore.ipynb` | Maintainer notebook over the processed tables |

## Relationships

- A download sidecar describes one raw public file.
- Eurostat observations join to the occupation reference on `code`, except `TOTAL`.
- Shares are derived only from Eurostat observations.
- Cedefop occupation, replacement, education, total, and CLSSI tables join to the occupation reference on `code`.
- No table stores a combined Eurostat-Cedefop employment level.

## State transitions

| Command | Before this feature | After this feature |
|---------|---------------------|--------------------|
| `download` | not yet available | implemented |
| `process` | not yet available | implemented |
| `backtest`, `forecast`, `index`, `export` | not yet available | still not yet available |
