# Research: Data Pipeline

## Dependencies for this feature

**Decision**: Add `pandas`, `numpy`, `httpx`, `openpyxl`, `pyarrow`, and `matplotlib` as runtime dependencies. Add `jupyter` to the uv `dev` group. Do not add `statsmodels` yet. Do not add a JSON-stat helper package.

**Rationale**: The constitution stack names these libraries for the pipeline and exploration. This feature downloads files, reads Excel, writes parquet, and plots series. Model fitting belongs to the next feature. A small in-repo JSON-stat decoder is enough for one filtered Eurostat extract and avoids an extra dependency.

**Alternatives considered**:
- Keep the Phase 1.1 dependency set: rejected because download and process cannot run without HTTP, Excel, parquet, and table libraries.
- Add the full later-phase stack, including `statsmodels`: rejected by Principle VII.
- Use the `eurostat` or `jsonstat` packages: rejected; the extract is small, and a local decoder keeps provenance and tests under project control.
- Use `requests` instead of `httpx`: rejected because the constitution chose `httpx`.

## Eurostat download and JSON-stat parse

**Decision**: `download` fetches `lfsa_egai2d` with `geo=BG`, `sex=T`, `age=Y15-74`, `format=JSON`, `lang=EN`. Save the response bytes unchanged to `data/raw/eurostat/lfsa_egai2d.json`. Write a sidecar `data/raw/eurostat/lfsa_egai2d.download.json` with the URL, HTTP status, and UTC download time. Use `httpx.Client(follow_redirects=True)` with timeouts from config. Write to a `.part` file and replace the destination only after a complete successful response. Parse JSON-stat 2.0 with row-major flat indices: `value` and `status` are sparse maps keyed by that index. Keep `TOTAL` and the 40 two-digit codes `OC11`…`OC96` listed in Appendix A. Drop one-digit aggregates, armed forces, and `NRP`.

**Rationale**: The live extract is JSON-stat 2.0. `id` is `freq, isco08, age, sex, unit, geo, time` and `size` is `[1, 55, 1, 1, 1, 1, 15]` for the current file. The last dimension varies fastest, so the flat index for an occupation-year cell is `isco_position * 15 + time_position` under the current sizes. Reading `value` in insertion order would assign the wrong occupations. The sidecar records download time without editing the raw JSON. Atomic replace prevents a partial file from looking complete.

**Alternatives considered**:
- Save CSV from Eurostat: rejected; the implementation plan specifies the JSON dissemination extract.
- Store the download time inside the raw JSON: rejected because raw downloads stay unchanged.
- Keep armed forces or `NRP` in the processed 40-group table: rejected by v1 scope.

## Eurostat missing cells, flags, and the total check

**Decision**: Preserve published flags `b`, `u`, and `bu` as `flag_break` and `flag_unreliable`. If a kept code-year has a status but no value, store a null employment value and keep the flags. Do not invent a number. Treat a source omission as an explained gap, record it in exploration notes, and continue. Compute 40-group sums and shares only for years in which all 40 groups have published values. Keep the current official total check, 2962.2 thousand in 2011 and 2921.1 thousand in 2025, as configuration verification parameters tied to the Eurostat update of 2026-12-10. If a later download changes those published totals, stop, report the revision, and require the config values to be updated to the new official figures.

**Rationale**: The current official extract publishes `TOTAL` for 2011–2025 and publishes all 40 groups in 2011, 2012, 2013, 2016, and 2018. `OC63` has no published value in 2014, 2015, 2017, and 2019–2025. Several of those cells carry `u` or `bu`. Stopping the whole pipeline would make Phase 1 impossible on the official source. Filling `OC63` would invent data. Shares that sum to 1 need a complete 40-group denominator, so incomplete years keep employment rows and omit share rows.

**Alternatives considered**:
- Stop process on any missing 40-group cell: rejected because the official extract has explained `OC63` omissions.
- Impute `OC63`: rejected by Principle I.
- Drop `OC63` from the 40-group set: rejected by v1 scope.
- Hard-code the total check only in tests: rejected; verification parameters belong in `config.yaml`.

## Cedefop private files and extract

**Decision**: Read local files under `data/raw/cedefop/`. Do not download or reconstruct the private archive. Required workbooks: `Employment_occupation_detail.xlsx`, `Replacement_demand_occupation_detail.xlsx`, `Employment_total.xlsx`, and `Employment_occupation_detail_qualification.xlsx`. Read sheet `Data`, filter `Country == "Bulgaria"`, keep `isco_2d_code` values `11`…`96` from Appendix A, and treat `Total` as the country total, not as a 41st group. Convert persons to thousands by dividing by 1000. Set `flag_small` when the original person count is below `cedefop_small_persons` (10000). Mark `is_forecast` from the workbook `Info_sheet` last historical year; the current files say 2023, so 2024–2035 are forecast unless a later file changes that label. Write:
- `cedefop_occupations.parquet`
- `cedefop_replacement.parquet`
- `cedefop_education.parquet`
- `cedefop_total.parquet`

**Rationale**: Local inspection found the documented workbooks plus `Population_age.xlsx`, which is the undocumented extra file. Each v1 workbook has `Info_sheet` and `Data`. Bulgaria is spelled `Bulgaria`. Employment detail has 40 two-digit codes plus `Total`. Qualification levels are `1 Low`, `2 Medium_general`, `3 Medium_vocational`, `4 High`, plus `Total`. Cedefop units are absolute person counts.

**Alternatives considered**:
- Treat the extra `Total` row as a 41st occupation: rejected; it is a country total.
- Keep Cedefop values in persons: rejected; later within-source rates still need one unit, and the implementation plan requires thousands.
- Commit derived tables only after dropping small cells: rejected; small cells stay and are flagged.

## Cedefop replacement timing and sum check

**Decision**: Record that `Replacement_demand_occupation_detail.xlsx` stores yearly values for 2015–2035, not a single period total and not five-year blocks. Persist yearly rows with `period_start = period_end = year`. Later replacement-rate work must not divide those yearly values by the number of years again. Check that the 40 occupation employment values sum to the Cedefop Bulgaria total within `cedefop_sum_tolerance_thousands` (1.0). A larger gap stops process.

**Rationale**: The replacement workbook uses the same year columns as employment detail. The implementation plan already says that yearly values must not be divided by the period length again. A 1.0 thousand tolerance allows rounding after unit conversion without hiding a real mismatch.

**Alternatives considered**:
- Collapse replacement into one 2024–2035 total during this feature: rejected; yearly source data should stay yearly.
- Require an exact sum: rejected because source values are rounded and armed forces are excluded.

## CLSSI download and extract

**Decision**: `download` also fetches the public CLSSI workbook from the URL in `config.yaml` and saves it under `data/raw/clssi/`, which remains gitignored. `process` reads sheet `BG`, maps occupation names to the 40 codes, and writes `cedefop_clssi.parquet` with the published index and component columns. Record that the current Bulgaria sheet has 38 occupation rows and does not include `OC63` or `OC95`. Do not invent scores for missing groups. Keep `LSI1`, `LSI2`, `LSI3`, and `LSI (Comp.)`. Confirm during extract that the published index equals the mean of the three components; if that check fails, keep the source column names and record the mismatch. Treat the third component as the imbalance candidate only after that confirmation, matching the published briefing order of growth, replacement, and imbalance.

**Rationale**: The live workbook has one sheet per country, including `BG`. Components are published separately. Coverage is not the full 40-group set, so later shortage scoring may lack a CLSSI row for some groups. The raw workbook stays out of Git; the Bulgaria extract may be kept.

**Alternatives considered**:
- Skip CLSSI until the shortage-index feature: rejected; this feature’s spec requires the download, coverage check, and extract.
- Fill missing `OC63`/`OC95` scores: rejected by Principle I.
- Redistribute the raw workbook: rejected by the existing ignore rules.

## Occupation reference

**Decision**: Create `data/reference/occupations.csv` with columns `code, name_en, name_bg_official, name_bg_simple, major_group, example_professions`. Copy `name_bg_official` from the current НСИ НКПД-2011 structure publication. Write everyday Bulgarian names and 3–6 example professions by hand. Store example professions as a `|`-separated list. `process` requires this file and stops if a required field is missing.

**Rationale**: The constitution forbids machine translation of official names. НСИ publishes the two-digit subclass names in the НКПД-2011 structure. Later pages need stable names and examples.

**Alternatives considered**:
- Generate Bulgarian names from English Eurostat labels: rejected by the constitution.
- Delay the reference until the site feature: rejected; this feature’s spec includes it.

## Processing, shares, gap, and exploration

**Decision**: `process` reads raw files, writes `employment.parquet` with `code, year, employed_thousands, flag_break, flag_unreliable`, writes `employment_shares.parquet` for complete years only, and writes `exploration.md` plus `eurostat_series.png`. The notes explain the `TOTAL` versus 40-group gap, list `OC63` missing years, compare break flags on `TOTAL` with each occupation, and list series that are small, unreliable, or jumpy. Small means below `eurostat_small_thousands` (10.0). Jumpy means an absolute year-to-year change of at least `jump_pct` (50) on a published consecutive pair. Add `notebooks/01_explore.ipynb` as a maintainer view over the processed tables. Keep Eurostat and Cedefop employment levels in separate files. Do not write a combined level.

**Rationale**: Later models need flagged Eurostat history and within-source shares. The gap versus `TOTAL` is expected because of armed forces and non-response. Exploration is a Phase 1.5 maintainer task, not a public page.

**Alternatives considered**:
- Compute shares on incomplete years by dropping `OC63` from the denominator: rejected; that would change the 40-group definition.
- Put charts only in the public site: rejected; the site is a later feature.
- Mix Cedefop and Eurostat levels in one table: rejected by Principle III.

## Configuration and CLI

**Decision**: Extend `config.yaml` and the typed loader with a `sources` mapping and a `pipeline` mapping. Keep `models`, `forecast_scenarios`, and `shortage_index` as `null`. `download` and `process` load config, perform their work, and exit `0` on success or `1` on a reported failure. `backtest`, `forecast`, `index`, and `export` stay unimplemented and still exit `1`. Update the existing CLI and config tests.

**Rationale**: Every download and process parameter must live in `config.yaml`. The Phase 1.1 loader rejects unknown keys, so this feature must extend the schema rather than hide settings in code.

**Alternatives considered**:
- Leave later-phase placeholders filled: rejected; those values belong to later features.
- Keep `download` and `process` as stubs: rejected by this feature’s spec.

## Tests and privacy

**Decision**: Unit-test the JSON-stat decoder, flag mapping, unit conversion, share calculation, missing-input failures, and source separation with synthetic fixtures. If the private Cedefop files are present, add an integration check for the Bulgaria extract and the sum-to-total rule. Skip that integration check when the private files are absent. Test that `git check-ignore` still matches Cedefop raw paths and the CLSSI raw workbook. Do not put Cedefop or CLSSI raw values in fixtures committed to Git. Live `download` is a quickstart check, not a required offline unit test.

**Rationale**: Tests must pass on a public checkout that cannot contain private Cedefop files. Synthetic fixtures can prove parser behaviour without redistributing source data. The official total check runs against a saved Eurostat raw file when that open extract is present.

**Alternatives considered**:
- Commit a Cedefop sample workbook: rejected by Principle II.
- Require live network access for every pytest run: rejected; unit tests should stay local and repeatable.
