# Configuration Contract: `config.yaml`

The project reads one configuration file at the repository root. This feature fills the forecast and shortage placeholders and may write `models.track_b_chosen`.

## Required shape after this feature

```yaml
models:
  track_a_chosen: average
  track_b_chosen: average
forecast_scenarios:
  origin_year: 2025
  outlook_years: [2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034, 2035]
  scenario_year: 2035
  n_draws: 1000
  interval_low: 0.10
  interval_high: 0.90
  low_annual_gap: 0.005
  high_annual_gap: 0.005
  low_assumption: "Low total path is the Cedefop-grown path shifted down by 0.5 percentage points per year."
  high_assumption: "High total path is the Cedefop-grown path shifted up by 0.5 percentage points per year."
shortage_index:
  growth_start_year: 2025
  growth_end_year: 2035
  replacement_start_year: 2025
  replacement_end_year: 2035
  min_components: 2
  n_confidence_runs: 1000
  confidence_high: 0.80
  confidence_medium: 0.60
  openings_rel_tolerance: 0.10
  survey_path: data/reference/ea_employer_survey_2026.csv
  education_year: 2023
```

Existing `seed`, `data`, `sources`, `pipeline`, and the rest of `models` stay as defined by features 002 and 003.

See [data-model.md](../data-model.md) for field rules.

## Successful load

A valid file returns typed settings that include the seed, paths, models, forecast scenarios, and shortage-index settings.

Two loads of the same valid file return the same settings.

## Failed load

The loader stops and reports the problem. It does not invent values. A missing inner key is a missing-key failure. An unknown key is rejected.

## Track B write-back

`forecast` writes `models.track_b_chosen: average` and records that this is an assignment after a horizons 3–5 stop, not a Track B backtest win.
