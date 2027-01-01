# Configuration Contract: `config.yaml`

The project reads one configuration file at the repository root. `backtest` reuses the loaded settings and may write completed chosen-model names back into the `models` mapping.

## Required `models` shape after this feature

```yaml
models:
  candidates: [naive, linear_trend, damped_trend, average]
  damped_phi: 0.9
  origins: [2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]
  horizons: [1, 2, 3, 4, 5]
  selection_horizons: [3, 4, 5]
  break_years: [2011, 2019, 2021, 2024]
  share_sum_tolerance: 1.0e-9
  mase_guard: unavailable
  track_a_chosen: null
  track_b_chosen: null
```

Existing `seed`, `data`, `sources`, and `pipeline` keys stay as defined by feature 002. `forecast_scenarios` and `shortage_index` remain `null`.

See [data-model.md](../data-model.md) for field rules.

## Successful load

A valid file returns typed settings that include the seed, paths, pipeline parameters, and the models mapping.

Two loads of the same valid file return the same settings.

`track_a_chosen` and `track_b_chosen` may be null before the first successful model choice. After `backtest`, a completed choice stores one candidate name. A stopped Track B choice leaves `track_b_chosen` null.

## Failed load

The loader stops and reports the problem. It does not invent values. A missing inner `models` key is a missing-key failure. An unknown key is rejected. `damped_phi` must be a number. Candidate names, origins, horizons, and break years must match the allowed sets in this contract.

## Choice write-back

When `backtest` completes a track choice, it writes that candidate name to the matching chosen-model field. It does not write a Track B name when Track B choice stops.
