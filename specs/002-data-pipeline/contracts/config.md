# Configuration Contract: `config.yaml`

The project reads one configuration file at the repository root. `download` and `process` reuse the loaded settings.

## Required shape after this feature

```yaml
seed: 42

data:
  raw: data/raw
  reference: data/reference
  processed: data/processed
  output: data/output

sources:
  eurostat:
    url: "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsa_egai2d?geo=BG&sex=T&age=Y15-74&format=JSON&lang=EN"
  clssi:
    url: "https://www.cedefop.europa.eu/files/2026_cedefop_labour_skills_shortage_index_clssi_dataset.xlsx"
  cedefop_dir: data/raw/cedefop

pipeline:
  occupation_codes: ["11", "12", "13", "14", "21", "22", "23", "24", "25", "26", "31", "32", "33", "34", "35", "41", "42", "43", "44", "51", "52", "53", "54", "61", "62", "63", "71", "72", "73", "74", "75", "81", "82", "83", "91", "92", "93", "94", "95", "96"]
  cedefop_country: Bulgaria
  cedefop_small_persons: 10000
  cedefop_sum_tolerance_thousands: 30.0
  eurostat_small_thousands: 10.0
  jump_pct: 50
  http_timeout_seconds: 60
  eurostat_updated: "2026-12-10"
  expected_total:
    2011: 2962.2
    2025: 2921.1

models: null
forecast_scenarios: null
shortage_index: null
```

See [data-model.md](../data-model.md) for field rules.

## Successful load

A valid file returns typed settings that include the seed, data-folder paths, source locations, pipeline parameters, and the three later-phase placeholder keys.

Two loads of the same valid file return the same settings.

## Failed load

The loader stops and reports the problem. It does not invent values. Existing failure messages from feature 001 still apply. A missing `sources` or `pipeline` key is a missing-key failure. An unknown key is rejected.

`models`, `forecast_scenarios`, and `shortage_index` remain `null` in this feature.

## Revision rule

`expected_total` and `eurostat_updated` are verification parameters for the current official extract. If a new download publishes different official totals for those years, `process` stops and reports the revision. The maintainer then updates the configuration to the new official values. The pipeline does not keep stale expected numbers.
