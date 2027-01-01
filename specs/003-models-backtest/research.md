# Research: Models and Backtest

## Dependencies for this feature

**Decision**: Add `statsmodels` as a runtime dependency. Keep the existing `pandas`, `numpy`, `pyarrow`, and `typer` stack. Do not add a machine-learning library.

**Rationale**: The constitution names `statsmodels` for the pipeline. Linear trend on log share and Holt's damped trend both belong to that library. Principle VII still excludes machine learning.

**Alternatives considered**:
- Fit the linear trend with `numpy` only: rejected; the constitution chose `statsmodels`.
- Add a forecasting toolkit beyond `statsmodels`: rejected by Principle VII.
- Delay `statsmodels` until the later forecast feature: rejected; this feature must fit and backtest the four share models.

## Track histories and official-table protection

**Decision**: Read `data/processed/employment.parquet` and never rewrite it. Build two derived histories:

- Track A uses codes other than `OC63`. For each year 2011–2025, share = published employment / sum of the 39 published Track A values.
- Track B keeps all 40 codes. For each missing `OC63` year, copy the previous year's Track B `OC63` employment, including a previously filled year. Set `filled=true` and `filled_from_year` to the published source year at the start of the copy chain. Then share = Track B employment / 40-group sum.

Write `track_a_shares.parquet`, `track_b_employment.parquet`, and `track_b_shares.parquet`. On the current extract, Track B fills 2014 and 2015 from 2013 (`3.8`), 2017 from 2016 (`3.3`), and 2019–2025 from 2018 (`2.7`). Those filled numbers are not official Eurostat values. If the first Track B year has no previous `OC63` value, stop and report it.

**Rationale**: Principle I keeps official `OC63` gaps empty and allows only this labeled fill. The two tracks use different denominators, so their shares stay in separate tables.

**Alternatives considered**:
- Fill `OC63` inside `employment.parquet`: rejected by Principle I.
- Score Track B against filled actuals: rejected by the spec.
- Drop incomplete years from Track A: rejected; the other 39 groups are published in every current year.

## Origin-limited Track B fill

**Decision**: The full-sample Track B tables use every published `OC63` year through the last extract year. A backtest origin rebuilds Track B history using only official employment up to that origin. A fill at origin T may copy only `OC63` history with year `<= T`. A later published `OC63` value must not change origin T's fill, shares, or forecast.

**Rationale**: Principle IV treats a later published `OC63` value as future information for an earlier origin.

**Alternatives considered**:
- Reuse the full-sample fill at every origin: rejected; a later published value could rewrite an earlier origin.
- Skip Track B origins whose `OC63` year was filled: rejected; filled years may extend training history.

## Share models

**Decision**: Implement one interface: fit on a track share history, then forecast a horizon. Model names in configuration and outputs are `naive`, `linear_trend`, `damped_trend`, and `average`.

- `naive`: last observed share on that track.
- `linear_trend`: ordinary least squares of `log(share)` on calendar year, separately for each occupation. Convert with `exp`, then rescale.
- `damped_trend`: Holt's method on `log(share)` with additive damped trend and `phi` fixed at `models.damped_phi` (`0.9`). Convert with `exp`, then rescale.
- `average`: arithmetic mean of the three already converted share forecasts, then rescale so the track sums to 1.

If a needed share is missing, zero, or negative, stop and report the track, code, and year. After conversion, reject a non-positive converted value the same way. Use the configured seed only for reproducibility of the run; these four models are deterministic.

**Rationale**: The implementation plan already chose these four methods, log shares, and rescaling. A common fit/forecast interface keeps the backtest identical on both tracks.

**Alternatives considered**:
- Forecast raw shares without logs: rejected by the implementation plan.
- Average the log forecasts: rejected; the spec averages the three share forecasts.
- Choose a different model per occupation: rejected by v1 scope.

## Rolling backtest, scoring, and leakage

**Decision**: Use origins 2016–2024 and horizons 1–5. Train only on years `<= origin`. Track A scores a case when the target year has published employment for all 39 Track A groups. Track B scores a case only when the target year has official published employment for all 40 groups. Write unscored cases to an unavailable table; do not invent actuals. On the current extract, Track B can score a later official year only when the target is 2018, so scored Track B cases are origin 2016 horizon 2 and origin 2017 horizon 1.

Leakage test: after an origin forecast, change a post-origin employment or share value and confirm that origin's fill, history, and forecast stay the same.

**Rationale**: The spec and Principle IV already fix the origin window, scoring rules, and leakage rule.

**Alternatives considered**:
- Score Track B whenever the other 39 groups are published: rejected; Track B actuals need official `OC63`.
- Start origins only in complete official 40-group years: rejected; the spec keeps origins 2016–2024 on both tracks.

## MAE, MASE, and the zero-denominator guard

**Decision**: Absolute error is `|forecast_share - actual_share| * 100`, in percentage points of share. MAE is the mean of those absolute errors. MASE uses the in-sample one-step naive error on the origin's training shares for that occupation:

`naive_mae = mean(|share_t - share_{t-1}| * 100)` over consecutive training years.

Then `MASE = absolute_error / naive_mae`. If `naive_mae` is 0, do not divide. Set MASE to null, set `mase_guarded=true`, and exclude that case from mean MASE. If every horizons 3–5 MASE in a track is guarded, stop that track's model choice and report it.

Mean MASE for model choice is the unweighted average of available occupation-level MASE values in that track for horizons 3, 4, and 5.

**Rationale**: The spec requires MAE in percentage points, MASE against in-sample naive error, and a guard that does not divide by zero. Excluding a zero-denominator case avoids inventing a scaled score.

**Alternatives considered**:
- Put a tiny floor under the denominator: rejected; that would invent a scaled score.
- Compute naive error on log shares: rejected; MAE is defined on shares.
- Weight occupations by employment: rejected; the spec uses the mean of scored occupation-level scaled errors.

## Model choice, break sensitivity, and jump check

**Decision**: Choose one model per track by lowest mean MASE on horizons 3–5. If no candidate has a strictly lower mean MASE than `naive`, choose `naive`. If two non-naive models tie and both beat `naive`, choose the simpler name in this order: `linear_trend`, `damped_trend`, `average`. If a track has no scored horizons 3–5 cases, stop that track's choice, leave its chosen-model setting null, and report the stop.

A forecast crosses a break year when a configured break year lies after the origin and on or before the target year. Break years are the published `TOTAL` breaks: 2011, 2019, 2021, and 2024. Repeat the horizons 3–5 comparison after dropping crossing forecasts if at least one scored case remains. Record the sensitivity result beside the main choice. Do not let the sensitivity result replace the main choice.

For the jump check, skip 2011 because it has no previous year in the extract. For 2019, 2021, and 2024, compute the absolute percent change of `TOTAL` and the mean absolute percent change of Track A shares and of Track B shares. Record whether the total jump is larger than each track's share jump.

Write both comparison tables, the choice or stop, and the two-sentence reasons into README notes in English. `backtest` also writes the chosen names into `config.yaml`. On the current extract, Track A can complete a choice and Track B choice stops.

**Rationale**: These rules make the spec's "clearly beats", "enough cases", and jump-check language testable. Current official complete 40-group years after 2016 are only 2018, so Track B cannot meet the horizons 3–5 rule without inventing scores.

**Alternatives considered**:
- Choose a Track B model from horizons 1–2: rejected; the spec keeps the horizons 3–5 window.
- Default Track B to `naive` when scores are missing: rejected; that would invent a choice.
- Let the break-year sensitivity overwrite the main choice: rejected; the spec records it beside the main choice.

## Configuration, CLI, and outputs

**Decision**: Replace `models: null` with a typed mapping: candidate names, `damped_phi`, origins, horizons, selection horizons, break years, share-sum tolerance, MASE guard mode `unavailable`, and chosen-model fields that start null. `backtest` loads config, builds or refreshes the track tables, runs both backtests, writes comparison outputs under `data/processed/`, updates README notes, and writes any completed choice into `config.yaml`. Success exit is `0` when the comparison tables are written, even if Track B choice stops. A missing input or invalid share exits `1`. `forecast`, `index`, and `export` stay unimplemented.

**Rationale**: Every parameter must live in `config.yaml`. A recorded Track B stop is a completed backtest result, not a missing comparison. Later forecast work still cannot start Track B until a chosen Track B model exists.

**Alternatives considered**:
- Keep model settings only in code: rejected by Principle V.
- Exit `1` whenever Track B choice stops: rejected; the spec treats that stop as a reported outcome, and the comparison tables still exist.
- Require Cedefop files for `backtest`: rejected; share models use Eurostat-derived tracks only.

## Tests

**Decision**: Unit-test track construction, labeled fill, official-table protection, the four models, rescaling, origin-only training, origin-limited fill, Track A and Track B scoring, unavailable filled actuals, MASE guarding, leakage, model-choice rules, the Track B stop, and missing-input failures with synthetic fixtures. Do not require Cedefop files or network access for these tests.

**Rationale**: The calculations are small and must stay repeatable on a public checkout.

**Alternatives considered**:
- Rely only on a live `backtest` run: rejected; Principle V requires tests for every calculation.
