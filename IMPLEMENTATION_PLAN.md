# Bulgarian Labour Market Forecast: Implementation Plan (v1)

**Goal:** publish two public tracks for Bulgaria: a 39-group outlook that excludes `OC63`, and a 40-group outlook that fills missing `OC63` years by carrying the previous year forward. Each track gives an employment outlook for 2030 and 2035 and a relative shortage risk, in plain Bulgarian, for students, parents, employers and training academies.

**Budget:** 4 weeks x 8 hours = 32 hours, one person, open data only.

**How to use this file:** work through the phases in order. Tick a box (`[x]`) only when the task is done and its check passes. Each phase ends with a **Done when** gate.

This file is the v1 roadmap and scope. Remaining phases are delivered with [GitHub Spec Kit](https://speckit.org): specify, plan, tasks, implement, then converge. See **Spec Kit** below.

## Progress

- [x] Phase 0: Scope decisions
- [x] Phase 1: Data (week 1, 8 h)
- [ ] Phase 2: Models and backtest (week 2, 8 h)
- [ ] Phase 3: Forecast and shortage index (week 3, 8 h)
- [ ] Phase 4: Public site (week 4, 8 h)

---

## Phase 0: Scope decisions

- [x] Audience: students and parents, employers and training academies
- [x] Detail: two public tracks. Track A uses the 39 two-digit groups other than `OC63`. Track B uses all 40 two-digit groups (НКПД-2011 / ISCO-08), with labeled `OC63` carry-forward for missing years. Armed forces excluded
- [x] Output: relative shortage index, not a headcount of missing workers
- [x] Horizon: 2030 and 2035
- [x] Data: open data only

**Not in v1:** 3-digit forecasts, regional forecasts, job-ad scraping, graduate supply, machine learning, user accounts, a database.

---

## Rules for the Cursor agent

1. Work on one task at a time. Do not start the next phase until the current gate passes.
2. Never invent, estimate or hard-code official data values. If a required official file or column is missing, stop and report it. The only allowed fill is the labeled `OC63` carry-forward in the 40-group sensitivity track. Official Eurostat tables keep missing `OC63` empty.
3. Never edit files in `data/raw/`. All transformations happen in code.
4. Never commit, upload or paste the contents of `data/raw/cedefop/`. Never combine Cedefop and Eurostat employment levels.
5. Keep every parameter in `config.yaml`. Fix the random seed.
6. A forecast for year T may only use data available up to its origin year. Any leak is a bug.
7. Use type hints and add tests for every calculation. Run `ruff check` and `pytest` before ticking a box.
8. Code and comments in English, site text in Bulgarian.
9. Never show a forecast number on the site without its range.
10. Follow `.specify/memory/constitution.md`. Deliver each remaining phase with Spec Kit before writing implementation code.

---

## Spec Kit

This project uses GitHub Spec Kit with the Cursor integration (`cursor-agent`). Spec Kit keeps intent ahead of code: each phase gets a specification, a technical plan, and a task list before implementation.

**Already done**
- Specify CLI installed (`specify version`)
- Project initialized in this repository with `specify init --here --force --non-interactive --integration cursor-agent --script py`
- Cursor skills installed under `.cursor/skills/speckit-*/`
- Constitution ratified at `.specify/memory/constitution.md` from the rules in this file, later amended to 2.0.0 for the two public tracks

**How to run a phase**

Invoke these skills in Cursor chat, one at a time, and review each artifact before the next step:

1. `/speckit-specify` — what to build and why, using the current phase in this file as the source of scope
2. `/speckit-clarify` — resolve underspecified behaviour
3. `/speckit-plan` — technical design against the stack in this file
4. `/speckit-checklist` — requirements-quality review
5. `/speckit-tasks` — dependency-ordered task list
6. `/speckit-analyze` — consistency check across spec, plan, and tasks
7. `/speckit-implement` — execute the tasks
8. `/speckit-converge` — find remaining gaps; repeat implement and converge until done

Use `/speckit-constitution` only to amend the constitution. Do not start `/speckit-implement` until the spec, plan, and tasks for that phase exist.

**v1 features**

One Spec Kit feature per remaining phase. Keep each feature inside that phase's gate.

| Feature | Phase | First skill prompt should cover |
|---|---|---|
| `001-project-setup` | 1.1 | `uv` project, folder structure, ruff, pytest, config loader, CLI skeleton |
| `002-data-pipeline` | 1.2–1.5 | Eurostat download and parse, Cedefop extract, occupation reference, processing |
| `003-models-backtest` | 2 | Share models, two-track rolling backtest, model choice |
| `004-forecast-index` | 3 | Two-track employment forecast, 80% ranges, shortage index, confidence, JSON export |
| `005-public-site` | 4 | Next.js static site, both tracks, Bulgarian copy, methodology, release |

Start the next unfinished phase with `/speckit-specify` and a description taken from that phase. Do not specify all of v1 as one feature.

**Where Spec Kit files live**

- `.specify/` — templates, scripts, constitution, Cursor integration metadata
- `.cursor/skills/speckit-*/` — Cursor skills for the commands above
- `specs/<feature>/` — `spec.md`, `plan.md`, `tasks.md`, and related artifacts for each feature

Commit `.specify/`, `.cursor/skills/`, and `specs/`. `.specify/feature.json` is local state and is already ignored.

---

## Tech stack

| Part | Choice |
|---|---|
| Pipeline | Python 3.12, `uv`, pandas, numpy, statsmodels, httpx, openpyxl, pyarrow, typer |
| Quality | pytest, ruff |
| Exploration | Jupyter, matplotlib |
| Site | Next.js static export, TypeScript |
| Exchange format | Versioned JSON from the pipeline, read by the site at build time |
| Spec-driven workflow | GitHub Spec Kit, Cursor skills (`/speckit-*`) |

## Repository structure

```text
labour-market-forecast/
├── IMPLEMENTATION_PLAN.md
├── README.md
├── config.yaml
├── pyproject.toml
├── .specify/           # Spec Kit templates, scripts, constitution
├── .cursor/skills/     # Spec Kit skills for Cursor
├── specs/              # one folder per Spec Kit feature
├── data/
│   ├── raw/            # untouched downloads
│   ├── reference/      # occupations.csv, written by hand
│   ├── processed/      # parquet
│   └── output/         # JSON for the site
├── notebooks/
│   └── 01_explore.ipynb
├── src/lmf/
│   ├── cli.py          # download | process | backtest | forecast | index | export
│   ├── config.py
│   ├── sources/        # eurostat.py, cedefop.py
│   ├── processing.py
│   ├── models.py
│   ├── backtest.py
│   ├── forecast.py
│   ├── shortage.py
│   └── export.py
├── tests/
└── web/                # Next.js site
```

---

## Phase 1: Data (week 1, 8 h)

Deliver 1.2–1.5 as Spec Kit feature `002-data-pipeline`, after `001-project-setup` is done.

### 1.1 Project setup
- [x] Create the repository
- [x] Add `.gitignore`, including `data/raw/cedefop/`
- [x] Initialize Spec Kit with the Cursor integration
- [x] Ratify `.specify/memory/constitution.md` from the rules in this file
- [x] Create the `uv` project and folder structure
- [x] Configure ruff and pytest
- [x] Add a typed loader for `config.yaml`
- [x] Add the CLI skeleton

Deliver the remaining 1.1 work as Spec Kit feature `001-project-setup`.

### 1.2 Eurostat employment
Source: table `lfsa_egai2d`, annual, thousands of persons.

```text
https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsa_egai2d?geo=BG&sex=T&age=Y15-74&format=JSON&lang=EN
```

- [x] Download and save the raw JSON with a download timestamp
- [x] Parse JSON-stat: `value` and `status` are sparse maps keyed by the flattened row-major index over `id` and `size`
- [x] Keep `TOTAL` and the 40 two-digit codes
- [x] Preserve the flags: `b` = break in series, `u` = low reliability
- [x] Test: `TOTAL` is 2962.2 in 2011 and 2921.1 in 2025 (Eurostat update of 2026-12-10; later revisions may change this)

**Known issue:** for `TOTAL`, breaks are flagged in **2011, 2019, 2021 and 2024**. Check whether the individual occupations carry the same flags.

### 1.3 Cedefop Skills Forecast 2026
Request steps, terms of use and the list of files are in **Appendix B**.

**Get and protect the data**
- [x] Submit the request form
- [x] Receive the ZIP archive (20 Excel files and the PDF documentation)
- [x] Add `data/raw/cedefop/` to `.gitignore` **before** saving anything there (redistribution is not allowed)
- [x] Unzip into `data/raw/cedefop/` and keep the original file names
- [x] Confirm with `git status` that no Cedefop file is tracked

**Inspect the files**
- [x] List sheets, columns, years and country labels for each file in `README.md`
- [x] Identify the one Excel file the documentation does not list (it lists 19, the archive has 20)
- [x] Compare the occupation codes with Appendix A. The documentation says 41 two-digit occupations in the text but 40 in a footnote, so check whether the extra row is a total or a real group
- [x] Check how `Replacement_demand_occupation_detail.xlsx` reports time: one total for a period, five-year blocks or yearly values. The technical report describes a cumulative total over the projection period, given as 2024-35. Record the exact start year, end year and number of years

**Extract for Bulgaria**
- [x] Read `Employment_occupation_detail.xlsx`, `Replacement_demand_occupation_detail.xlsx` and `Employment_total.xlsx`
- [x] Read `Employment_occupation_detail_qualification.xlsx` for the education mix of each occupation
- [x] Convert persons to thousands. Cedefop uses **absolute numbers**, Eurostat uses **thousands**
- [x] Write `cedefop_occupations.parquet`: `code, year, employed_thousands, is_forecast, flag_small`
- [x] Write `cedefop_replacement.parquet`: `code, period_start, period_end, replacement_thousands`
- [x] Set `flag_small` for any cell below 10,000 people, as Cedefop advises caution there
- [x] Test: occupations sum to the total within a small tolerance (armed forces are excluded and values are rounded)

**Rule: never mix Cedefop and Eurostat levels.** Cedefop employment is based on National Accounts (jobs by workplace, may include double jobs and cross-border commuters). Eurostat `lfsa_egai2d` is a survey of residents. Only growth rates and ratios calculated **within one source** may be combined.

### 1.3b Cedefop Shortage Index (CLSSI)
- [x] Download it (separate from the ZIP):
      https://www.cedefop.europa.eu/files/2026_cedefop_labour_skills_shortage_index_clssi_dataset.xlsx
- [x] Check that it covers Bulgaria at 2-digit level and whether the imbalance component is published separately
- [x] Extract the score and any components for Bulgaria

### 1.4 Occupation reference table
- [x] Create `data/reference/occupations.csv` with columns `code, name_en, name_bg_official, name_bg_simple, major_group, example_professions`
- [x] Copy the official Bulgarian names from the НСИ НКПД-2011 publication; do not machine-translate them
- [x] Write a short, everyday name for each group
- [x] Add 3-6 example professions per group

### 1.5 Processing and exploration
- [x] Write `employment.parquet`: `code, year, employed_thousands, flag_break, flag_unreliable`
- [x] Calculate each occupation's share of the 40-group sum
- [x] Compare the 40-group sum with `TOTAL` and explain the gap (armed forces, no response)
- [x] Plot all 40 series with the break years marked
- [x] List very small, unreliable or unusually jumpy series

Official processing still keeps missing `OC63` empty and writes 40-group shares only for complete years. Track A 39-group shares and Track B filled `OC63` values are built in later phases. They must not rewrite `employment.parquet` or `data/raw/`.

**Done when**
- [x] `uv run lmf download && uv run lmf process` works from a clean checkout
- [x] Eurostat: 40 codes x 15 years, with no duplicates or unexplained gaps
- [x] Cedefop: employment and replacement demand load for all 40 codes, with the replacement period documented
- [x] No Cedefop raw file is in Git
- [x] All tests pass

---

## Phase 2: Models and backtest (week 2, 8 h)

Deliver this phase as Spec Kit feature `003-models-backtest`.

### Method
Forecast each occupation's **share** of employment, then multiply by a separate total. Breaks from survey changes are likely to distort totals more than shares; task 2.3 tests this assumption.

Official Eurostat employment stays unchanged. Missing `OC63` values remain empty in `employment.parquet`. Official 40-group shares remain available only for years in which all 40 groups have published values: currently 2011, 2012, 2013, 2016 and 2018.

This phase builds two derived share histories and runs the same models on both:

1. **Track A, 39 groups.** Exclude `OC63`. For every year 2011-2025, divide each of the other 39 groups by the sum of those 39 published employment values. These shares sum to 1.
2. **Track B, 40 groups with labeled fill.** Keep all 40 groups. For each year whose `OC63` employment is missing, copy `OC63` from the previous year, even if that previous year was itself filled. Flag every filled cell and record the source year. Then divide each of the 40 groups by the 40-group sum. These shares sum to 1.

On the current extract, Track B fills `OC63` as follows: 2014 and 2015 copy 2013 (`3.8`); 2017 copies 2016 (`3.3`); 2019 through 2025 copy 2018 (`2.7`). These filled numbers are not official Eurostat values.

A fill used at a backtest origin may copy only `OC63` history up to that origin. A later published `OC63` value must not change an earlier origin's filled history or forecast.

Track B scoring uses a target year only when all 40 groups have **official** published employment. A filled `OC63` year may extend Track B training history, but it is not scored as if it were an official actual. Track A may score every later year, because all 39 groups have published employment in 2011-2025.

The two tracks use different denominators. Compare model ranking within each track. Do not treat a Track A share and a Track B share as the same number.

For each track:

1. Take the log of each share and forecast it.
2. Convert back and rescale so the track's shares sum to 1.
3. Later forecast work multiplies those shares by a separate total.

### 2.1 Models
- [ ] `naive`: last observed share
- [ ] `linear_trend`: linear regression on log share
- [ ] `damped_trend`: Holt's method with damping, `phi` fixed at 0.9 in the config
- [ ] `average`: mean of the three forecasts
- [ ] One common interface: `fit(history) -> forecast(horizon)`
- [ ] Fit and forecast both Track A and Track B

### 2.2 Rolling backtest
- [ ] Use origins 2016 to 2024 on both tracks, training only on years up to each origin
- [ ] Forecast 1 to 5 years ahead
- [ ] Track A: score a horizon when the target year has published employment for all 39 groups
- [ ] Track B: score a horizon only when the target year has official published employment for all 40 groups
- [ ] List unscored Track B cases as unavailable; do not score filled `OC63` actuals
- [ ] Calculate MAE (percentage points of share) and MASE against the in-sample naive error
- [ ] Guard against a zero MASE denominator
- [ ] Report results by track, model and horizon, and by occupation
- [ ] Test for leakage: changing values after the origin must not change that origin's fill, history, or forecast

### 2.3 Model choice
- [ ] Choose **one model per track**, for all occupations in that track, by mean MASE over horizons 3 to 5
- [ ] If a track has no scored cases in horizons 3 to 5, stop that track's model choice and report it; do not invent scores
- [ ] If nothing clearly beats `naive` in a track, use `naive` for that track and say so publicly
- [ ] Repeat each track's comparison without forecasts that cross a break year, where enough cases remain
- [ ] Check whether year-to-year jumps at breaks are larger in totals than in shares
- [ ] Record both track decisions, and whether they chose the same model, in `README.md`

**Done when**
- [ ] `uv run lmf backtest` recreates both comparison tables
- [ ] Each track either has its chosen model set in `config.yaml`, or has a recorded stop because horizons 3 to 5 had no scored cases
- [ ] Official `employment.parquet` still stores missing `OC63` as empty
- [ ] Every filled Track B `OC63` cell is flagged and traceable to the copied year
- [ ] You can explain in two sentences why each track that completed a choice chose its model, and you can point to the recorded stop for any track that could not choose

**Learn alongside:** *Forecasting: Principles and Practice* (free online), chapters on simple methods, accuracy and exponential smoothing.

---

## Phase 3: Forecast and shortage index (week 3, 8 h)

Deliver this phase as Spec Kit feature `004-forecast-index`.

### 3.1 Employment forecast
- [ ] Forecast Track A shares for the 39 groups, 2026 to 2035, from official 39-group history through 2025
- [ ] Forecast Track B shares for all 40 groups, 2026 to 2035, from the labeled filled `OC63` history through 2025
- [ ] Build the total employment baseline: apply the 2025-2035 growth rate from `Employment_total.xlsx` to the 2025 Eurostat total (growth rate only, never the level)
- [ ] Add low and high total scenarios, with their assumptions in `config.yaml`
- [ ] Keep official Eurostat `OC63` gaps empty in the published official history; show Track B filled history only as filled

### 3.2 Uncertainty
- [ ] Build 80% ranges separately for each track by resampling that track's backtest errors of log shares, by horizon
- [ ] Beyond 5 years, scale the 5-year errors by `sqrt(h / 5)`
- [ ] Rescale Track A shares to sum to 1, and Track B shares to sum to 1, in every draw
- [ ] Check how often the 80% range contained the actual value for horizons 1 to 5, holding out the origin being tested
- [ ] Label 2035 as a **scenario**: the data cannot validate a 10-year horizon

### 3.3 Shortage index

| Component | Meaning | Source |
|---|---|---|
| Growth | Forecast employment change, 2025-2035 | Own forecast |
| Replacement | Average yearly replacement demand / average employment | Cedefop for **both** numbers |
| Imbalance | Qualification mismatch | Cedefop CLSSI component, if published separately |

- [ ] Calculate the replacement rate: `(replacement total / years in period) / mean Cedefop employment over the same period`. If the file turns out to hold yearly values, do not divide by the years again
- [ ] Calculate job openings per occupation: `employment change + replacement demand`, same source and period
- [ ] Test the calculation: sum it to 1-digit groups and compare with `Job_openings_occupation.xlsx`
- [ ] Convert each component to a 0-1 percentile rank within each track: across the 39 Track A groups, and across the 40 Track B groups. Higher means more shortage pressure. `OC63` appears only in Track B
- [ ] Calculate the index as the equally weighted mean of the available components
- [ ] Require at least two components; otherwise show "недостатъчно данни"
- [ ] Label by thirds: low, medium, high
- [ ] Describe the label as **relative to other occupations**, not as an absolute shortage

### 3.4 Confidence
- [ ] Recalculate the label 1,000 times with random weights and random forecast draws
- [ ] Confidence = share of runs that give the same label: high at 80% or more, medium at 60-79%, low below 60%
- [ ] Force low confidence for occupations with unreliable Eurostat data or fewer than 10,000 people in either source
- [ ] Force low confidence for Track B `OC63` in every year whose employment was filled rather than published

### 3.5 Sanity checks
- [ ] Compare 2025-2035 **growth rates** with `Employment_occupation_detail.xlsx` and explain the 5 largest differences
- [ ] Compare the index with the overall CLSSI score. This is **not independent validation**, because the two share inputs
- [ ] Compare the top 10 with the Employment Agency's 2026 employer survey
- [ ] Review all Track A and Track B labels by hand. Fix data or method errors, never individual results

**Done when**
- [ ] `uv run lmf forecast && uv run lmf index && uv run lmf export` works
- [ ] Track A shares sum to 1 in every year, and Track B shares sum to 1 in every year
- [ ] Official history still leaves missing `OC63` empty
- [ ] Two runs with the same seed give identical output

### Output format
One file, `data/output/forecast_v1.json`. The values below only show the structure.

```json
{
  "version": "1.0.0",
  "generated_at": "<ISO datetime>",
  "data_updated": "<Eurostat update date>",
  "tracks": {
    "track_a_39": { "model": "<chosen Track A model>", "excludes": ["63"] },
    "track_b_40_filled": { "model": "<chosen Track B model>", "oc63_fill": "previous_year" }
  },
  "occupations": [
    {
      "code": "<2-digit code>",
      "slug": "<latin slug>",
      "name_bg": "<simple name>",
      "name_bg_official": "<official name>",
      "example_professions": ["<profession>"],
      "history": [{ "year": 0, "employed_thousands": 0.0, "flags": [] }],
      "tracks": {
        "track_a_39": {
          "forecast": [{ "year": 0, "mid": 0.0, "low80": 0.0, "high80": 0.0 }],
          "shortage": {
            "index": 0.0,
            "label": "low | medium | high | insufficient_data",
            "confidence": "low | medium | high",
            "components": { "growth": 0.0, "replacement": 0.0, "imbalance": 0.0 }
          }
        },
        "track_b_40_filled": {
          "history": [{ "year": 0, "employed_thousands": 0.0, "flags": [], "filled": false, "filled_from_year": null }],
          "forecast": [{ "year": 0, "mid": 0.0, "low80": 0.0, "high80": 0.0 }],
          "shortage": {
            "index": 0.0,
            "label": "low | medium | high | insufficient_data",
            "confidence": "low | medium | high",
            "components": { "growth": 0.0, "replacement": 0.0, "imbalance": 0.0 }
          }
        }
      },
      "replacement_rate": 0.0,
      "education_mix": { "low": 0.0, "medium_general": 0.0, "medium_vocational": 0.0, "high": 0.0 }
    }
  ]
}
```

Track A omits code `63`. Track B includes code `63` and marks filled history years.

---

## Phase 4: Public site (week 4, 8 h)

Deliver this phase as Spec Kit feature `005-public-site`.

### 4.1 Pages
- [ ] Set up Next.js with static export and types that match the JSON
- [ ] **Home:** searchable table with occupation, outlook, shortage risk and confidence, for both tracks
- [ ] Search also matches the example professions
- [ ] **Occupation page:** history and forecast chart with range, openings from replacement, education mix, risk, short explanation, for each track that includes that occupation
- [ ] **Methodology page:** sources, method, both backtest results, the Track B `OC63` fill, and limitations

### 4.2 Content and presentation
- [ ] Explain "недостиг", "заместващо търсене" and "диапазон" in plain Bulgarian
- [ ] Show on every occupation page: "Прогнозата е ориентир, а не гаранция. Не избирайте професия само по нея."
- [ ] State that AI and policy changes are not modelled
- [ ] State on Track A that `OC63` is excluded because Eurostat often does not publish it
- [ ] State on Track B that missing `OC63` years were filled by carrying the previous year forward, and that those filled values are not official Eurostat figures
- [ ] Never use colour alone to show risk
- [ ] Credit Eurostat, and cite Cedefop with the wording in Appendix B; state that the data was modified
- [ ] Publish only derived results for Bulgaria, never the Cedefop files

### 4.3 Test and release
- [ ] Test with 3-5 people, including at least one student and one employer
- [ ] Ask each: "What does this page tell you?" Fix anything they misread
- [ ] Check on mobile and with a keyboard
- [ ] Add a GitHub Actions workflow for lint, tests and site build
- [ ] Finish `README.md`: question, method, results, limitations, how to run
- [ ] Deploy and tag `v1.0.0`
- [ ] Email skills-forecast@cedefop.europa.eu when the site is public

**Done when**
- [ ] The site is public and both tracks open correctly: 39 occupations on Track A, and all 40 occupations on Track B
- [ ] Every forecast shows its range, and every risk label shows its confidence
- [ ] Track B filled `OC63` history is labeled as filled, not as official Eurostat data

**If time runs short:** cut occupation pages first and keep the table and methodology page. Do not cut the backtest.

---

## Risks

| Risk | Response |
|---|---|
| CLSSI has no separate imbalance component | Use the index with two components (growth and replacement) |
| Cedefop raw data is published by mistake | `.gitignore` first, check `git status`, export derived values only |
| Replacement total is read as a yearly value | Document the period, test against `Job_openings_occupation.xlsx` |
| Cedefop and Eurostat levels are mixed | Combine growth rates and ratios only |
| Breaks in 2019, 2021 and 2024 look like real change | Model shares, mark breaks on charts, test sensitivity |
| Only 15 data points | Simple models, one model for all groups in a track, wide ranges |
| `OC63` is often unpublished | Keep official gaps empty; publish Track A without `OC63` and Track B with labeled carry-forward |
| Filled `OC63` is read as official data | Flag every filled cell, name the copied year, and say so on the site |
| Users treat 2035 as certain | Scenario label, range and disclaimer |
| Group averages hide differences between professions | Say that example professions are not forecast separately |

## After v1

- [ ] Check whether 3-digit employment data is available for Bulgaria
- [ ] Add graduates by field as a supply signal
- [ ] Explore supply by education level with `Labour_force_age_qualification.xlsx` (different definition from employment, so no direct subtraction)
- [ ] Add sector detail with `Employment_sector_occupation_detail.xlsx`
- [ ] Add AI impact scenarios
- [ ] Add regional detail
- [ ] Update every year and publish how past forecasts performed

---

## Appendix A: the 40 groups

Eurostat codes add the prefix `OC`, for example `OC25`. English names are shortened.

| Code | Group | Code | Group |
|---|---|---|---|
| 11 | Chief executives, senior officials, legislators | 53 | Personal care workers |
| 12 | Administrative and commercial managers | 54 | Protective services workers |
| 13 | Production and specialised services managers | 61 | Market-oriented agricultural workers |
| 14 | Hospitality, retail and other services managers | 62 | Market-oriented forestry, fishery, hunting workers |
| 21 | Science and engineering professionals | 63 | Subsistence farmers, fishers, hunters |
| 22 | Health professionals | 71 | Building trades workers, excl. electricians |
| 23 | Teaching professionals | 72 | Metal, machinery and related trades workers |
| 24 | Business and administration professionals | 73 | Handicraft and printing workers |
| 25 | ICT professionals | 74 | Electrical and electronic trades workers |
| 26 | Legal, social and cultural professionals | 75 | Food, wood, garment and other craft workers |
| 31 | Science and engineering associate professionals | 81 | Stationary plant and machine operators |
| 32 | Health associate professionals | 82 | Assemblers |
| 33 | Business and administration associate professionals | 83 | Drivers and mobile plant operators |
| 34 | Legal, social, cultural associate professionals | 91 | Cleaners and helpers |
| 35 | ICT technicians | 92 | Agricultural, forestry and fishery labourers |
| 41 | General and keyboard clerks | 93 | Mining, construction, manufacturing, transport labourers |
| 42 | Customer services clerks | 94 | Food preparation assistants |
| 43 | Numerical and material recording clerks | 95 | Street and related sales and service workers |
| 44 | Other clerical support workers | 96 | Refuse workers and other elementary workers |
| 51 | Personal service workers | | |
| 52 | Sales workers | | |

---

## Appendix B: Cedefop Skills Forecast 2026

### How to request the dataset
Completed for this project. A different project needs a new request.

1. Open the form: https://www.cedefop.europa.eu/en/access-detailed-data?please_select_the_dataset_you_are_interested_in=cedsf#edit-scroll-down
2. Check that **Cedefop skills forecast** is selected.
3. Fill in the responsible person: name, surname, organisation (or `Independent researcher`), country, email, type of organisation, position.
4. Fill in the project name and purpose. Suggested text:
   - **Name:** Bulgarian Labour Market Forecast by Occupation
   - **Purpose:** The project estimates the employment outlook to 2030 and 2035 for 40 two-digit ISCO-08 occupation groups in Bulgaria. Cedefop projections and replacement demand will be combined with Eurostat Labour Force Survey data to build a relative shortage index and to compare results. The results will be published on a free website in Bulgarian for students, parents, employers and training providers, with uncertainty ranges, a methodology page and full citation of Cedefop. The full dataset will not be redistributed.
5. Tick both types of analysis: descriptive, and relationships between variables.
6. Read and accept the declaration and privacy statement, then submit.
7. Download the dataset from the link sent by email.

### Terms accepted
- Do not pass the full dataset to anyone. The dataset page says CC BY 4.0, but the declaration is stricter, so follow the declaration.
- Use the data only for the project and purpose given in the request.
- Tell Cedefop when results are made public: skills-forecast@cedefop.europa.eu
- Cedefop may reproduce the public results on its portal.
- Cite it in every public output as:

> European Centre for the Development of Vocational Training (Cedefop). *Cedefop Skills Forecast 2026*, Thessaloniki: Greece, Downloaded from: https://www.cedefop.europa.eu/en/projects/skills-forecast

### Files
Names are as printed in the documentation; the names in the archive may differ slightly.

| File | Breakdown | Use in v1 |
|---|---|---|
| `Employment_occupation_detail.xlsx` | 2-digit occupation | **Yes**: benchmark, replacement rate |
| `Employment_total.xlsx` | Country total | **Yes**: total growth rate |
| `Replacement_demand_occupation_detail.xlsx` | 2-digit occupation | **Yes**: index component |
| `Employment_occupation_detail_qualification.xlsx` | 2-digit occupation x 4 education levels | **Yes**: education mix |
| `Job_openings_occupation.xlsx` | 1-digit occupation | **Yes**: test only |
| `Employment_occupation.xlsx` | 1-digit occupation | No |
| `Employment_qualification.xlsx` | 4 education levels | No |
| `Employment_sector.xlsx` | 1-digit sector | No |
| `Employment_sector_detail.xlsx` | 2-digit sector | No |
| `Employment_sector_broad.xlsx` | 6 sector groups | No |
| `Employment_sector_occupation_detail.xlsx` | 1-digit sector x 2-digit occupation | Later |
| `Labour_force_age_qualification.xlsx` | Age x education level | Later |
| `Labour_force_age_gender.xlsx` | Age x gender | No |
| `Labour_force_gender_qualification.xlsx` | Gender x education level | No |
| `Labour_force_total.xlsx` | Country total | No |
| `Replacement demand_occupation.xlsx` | 1-digit occupation | No |
| `Replacement_demand_occupation_detail_qualification.xlsx` | 2-digit occupation x education level | Later |
| `Replacemend_demand_qualification.xlsx` | 4 education levels | No |
| `Replacement_demand_total.xlsx` | Country total | No |
| *(one more file, not in the documentation)* | To be identified | ? |

### What to know about the data
- Units are absolute numbers of workers.
- Education levels: low (ISCED 0-2), medium general (3-4), medium vocational (3-4), high (5-8).
- The last historical year for employment is 2023; projections start in 2024 (technical report).
- Treat figures as indicative trends. Be careful with any cell below 10,000 people.
- Technical report: https://www.cedefop.europa.eu/files/skills_forecast_2026_technical_report.pdf
