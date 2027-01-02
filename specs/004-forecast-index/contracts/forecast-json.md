# Public JSON Contract: `data/output/forecast_v1.json`

The later site reads this file at build time. Values below describe required structure. They are not labour-market observations.

## Top level

| Field | Rules |
|-------|--------|
| `version` | `"1.0.0"` |
| `generated_at` | ISO datetime |
| `data_updated` | Eurostat update date from configuration |
| `tracks.track_a_39.model` | Track A chosen model |
| `tracks.track_a_39.excludes` | `["63"]` |
| `tracks.track_b_40_filled.model` | `"average"` |
| `tracks.track_b_40_filled.oc63_fill` | `"previous_year"` |
| `tracks.track_b_40_filled.model_assignment` | Statement that Track B had no scored horizons 3 to 5 and that average was assigned |
| `occupations` | One object per Appendix A group |

## Occupation object

| Field | Rules |
|-------|--------|
| `code` | 2-digit code |
| `slug` | Latin slug from the English name |
| `name_bg` | Everyday Bulgarian name |
| `name_bg_official` | Official Bulgarian name |
| `example_professions` | 3 to 6 professions |
| `history` | Official Eurostat history; missing `OC63` employment is null |
| `replacement_rate` | Cedefop replacement rate |
| `education_mix` | `low`, `medium_general`, `medium_vocational`, `high` shares from 2023 |
| `tracks.track_a_39` | Present for every code except `63` |
| `tracks.track_b_40_filled` | Present for every code, including `63` |

## Track outlook object

| Field | Rules |
|-------|--------|
| `history` | Track B only. Filled years set `filled: true` and name `filled_from_year` |
| `forecast` | Years 2026–2035 with `mid`, `low80`, `high80`, `low_scenario`, `low_scenario_low80`, `low_scenario_high80`, `high_scenario`, `high_scenario_low80`, `high_scenario_high80` |
| `forecast[].scenario` | `true` for 2035 and for the low/high mids |
| `growth_pct` | Ranked 2025–2035 percent change |
| `growth_abs_thousands` | Published absolute change |
| `shortage.index` | Index or null when insufficient data |
| `shortage.label` | `low`, `medium`, `high`, or `insufficient_data` |
| `shortage.confidence` | `low`, `medium`, or `high` |
| `shortage.components` | Available ranked components |

## Publication rules

- Track A omits code `63`.
- Track B includes code `63` and marks filled history years.
- Official history never stores a filled `OC63` value.
- Baseline forecast numbers always include `low80` and `high80`.
- Low and high scenario mids are labeled as scenarios and always include their own 80% low and high values.
- The file contains derived Bulgaria results only.
- A second export with the same seed reproduces the same figures. `generated_at` may differ.
