"""Two-track employment outlooks, 80% ranges, and coverage checks."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from lmf.backtest import write_chosen_models
from lmf.config import Config
from lmf.errors import PipelineError
from lmf.models import (
    OC63,
    TRACK_A,
    TRACK_B,
    build_track_a_shares,
    build_track_b_employment,
    build_track_b_shares,
    forecast_horizons,
    load_employment,
    occupation_codes_eurostat,
    track_a_codes,
    track_label,
)

TRACKS = (TRACK_A, TRACK_B)
NATIONAL = "national_reference"
TRACK_B_ASSIGNMENT = (
    "Track B uses average. Track B had no scored horizons 3 to 5. "
    "Average was assigned because it is the model Track A chose, "
    "not because Track B won a horizons 3 to 5 comparison."
)
FORECAST_NOTE_START = "<!-- lmf-forecast-start -->"
FORECAST_NOTE_END = "<!-- lmf-forecast-end -->"


def run_forecast(
    config: Config,
    *,
    config_path: Path,
    readme_path: Path | None = None,
) -> None:
    """Build totals, outlooks, ranges, and coverage for both public tracks."""
    np.random.seed(config.seed)
    if config.models.track_a_chosen is None:
        raise PipelineError(
            "Track A has no chosen model. Track A forecast stopped. "
            "No Track A model was invented."
        )
    processed = config.data.processed
    employment_path = processed / "employment.parquet"
    employment = load_employment(employment_path)
    origin = config.forecast_scenarios.origin_year
    history_employment = employment[employment["year"] <= origin]
    if int(history_employment["year"].max()) < origin:
        raise PipelineError(
            f"Official employment does not reach origin year {origin}"
        )
    track_a = build_track_a_shares(
        history_employment,
        config.pipeline.occupation_codes,
        config.models.share_sum_tolerance,
    )
    track_b_employment = build_track_b_employment(
        history_employment,
        config.pipeline.occupation_codes,
        max_year=origin,
    )
    track_b = build_track_b_shares(
        track_b_employment, config.models.share_sum_tolerance
    )
    cedefop_total = _load_table(processed / "cedefop_total.parquet", "Cedefop total")
    cases = _load_table(processed / "backtest_cases.parquet", "Backtest cases")
    paths = build_total_paths(
        employment=history_employment,
        track_a=track_a,
        track_b=track_b,
        cedefop_total=cedefop_total,
        config=config,
    )
    rng = np.random.default_rng(config.seed)
    outlooks: dict[str, pd.DataFrame] = {}
    draws: dict[str, dict[int, np.ndarray]] = {}
    histories = {TRACK_A: track_a, TRACK_B: track_b}
    models = {TRACK_A: config.models.track_a_chosen, TRACK_B: "average"}
    for track in TRACKS:
        outlook, track_draws = build_track_outlook(
            track=track,
            history=histories[track],
            model_name=str(models[track]),
            cases=cases,
            paths=paths,
            config=config,
            rng=rng,
        )
        outlooks[track] = outlook
        draws[track] = track_draws
    coverage = build_coverage(cases, histories, models, config)
    processed.mkdir(parents=True, exist_ok=True)
    paths.to_parquet(processed / "total_paths.parquet", index=False)
    outlooks[TRACK_A].to_parquet(processed / "forecast_track_a.parquet", index=False)
    outlooks[TRACK_B].to_parquet(processed / "forecast_track_b.parquet", index=False)
    coverage.to_parquet(processed / "range_coverage.parquet", index=False)
    _assert_official_unchanged(employment_path, employment)
    write_chosen_models(
        config_path, config.models.track_a_chosen, "average"
    )
    write_forecast_notes(
        readme_path or Path("README.md"),
        coverage=coverage,
        cases=cases,
    )
    _ = draws


def build_total_paths(
    *,
    employment: pd.DataFrame,
    track_a: pd.DataFrame,
    track_b: pd.DataFrame,
    cedefop_total: pd.DataFrame,
    config: Config,
) -> pd.DataFrame:
    """Build national and track total paths from Cedefop growth ratios only."""
    origin = config.forecast_scenarios.origin_year
    years = (origin, *config.forecast_scenarios.outlook_years)
    multipliers = _cedefop_multipliers(cedefop_total, origin, years)
    starts = {
        NATIONAL: _published_total(employment, origin),
        TRACK_A: float(
            track_a[track_a["year"] == origin]["employed_thousands"].sum()
        ),
        TRACK_B: float(
            track_b[track_b["year"] == origin]["employed_thousands"].sum()
        ),
    }
    rows: list[dict[str, object]] = []
    for path_name, start in starts.items():
        if start <= 0:
            raise PipelineError(f"{path_name}  {origin} start total is not positive")
        for scenario in ("baseline", "low", "high"):
            for year in years:
                multiplier = _scenario_multiplier(
                    multipliers[year],
                    year,
                    origin,
                    scenario,
                    config.forecast_scenarios.low_annual_gap,
                    config.forecast_scenarios.high_annual_gap,
                )
                rows.append(
                    {
                        "path": path_name,
                        "scenario": scenario,
                        "year": year,
                        "employed_thousands": start * multiplier,
                        "growth_multiplier": multiplier,
                    }
                )
    return pd.DataFrame(rows)


def build_track_outlook(
    *,
    track: str,
    history: pd.DataFrame,
    model_name: str,
    cases: pd.DataFrame,
    paths: pd.DataFrame,
    config: Config,
    rng: np.random.Generator,
) -> tuple[pd.DataFrame, dict[int, np.ndarray]]:
    """Forecast shares, employment mids, scenario mids, and 80% ranges."""
    origin = config.forecast_scenarios.origin_year
    horizons = tuple(year - origin for year in config.forecast_scenarios.outlook_years)
    forecasts = forecast_horizons(
        model_name,
        history[history["year"] <= origin],
        horizons,
        damped_phi=config.models.damped_phi,
        share_sum_tolerance=config.models.share_sum_tolerance,
        track=track,
    )
    codes = [str(code) for code in forecasts[horizons[0]]["code"]]
    path_name = TRACK_A if track == TRACK_A else TRACK_B
    rows: list[dict[str, object]] = []
    draws_by_year: dict[int, np.ndarray] = {}
    outlook_years = config.forecast_scenarios.outlook_years
    for horizon, year in zip(horizons, outlook_years, strict=True):
        point = {
            str(row.code): float(row.share)
            for row in forecasts[horizon].itertuples(index=False)
        }
        source_horizon, scaled, substituted, errors = _horizon_errors(
            cases, track, model_name, horizon
        )
        share_draws = _share_draws(
            point_shares=point,
            codes=codes,
            errors=errors,
            n_draws=config.forecast_scenarios.n_draws,
            scale=scaled,
            source_horizon=source_horizon,
            requested_horizon=horizon,
            track=track,
            year=year,
            rng=rng,
            share_sum_tolerance=config.models.share_sum_tolerance,
        )
        totals = {
            scenario: _path_value(paths, path_name, scenario, year)
            for scenario in ("baseline", "low", "high")
        }
        employment_draws = {
            scenario: share_draws * totals[scenario] for scenario in totals
        }
        draws_by_year[year] = employment_draws["baseline"]
        for index, code in enumerate(codes):
            mid = point[code] * totals["baseline"]
            low_mid = point[code] * totals["low"]
            high_mid = point[code] * totals["high"]
            low80, high80 = _interval(
                employment_draws["baseline"][:, index],
                mid,
                config.forecast_scenarios.interval_low,
                config.forecast_scenarios.interval_high,
            )
            low_s_low, low_s_high = _interval(
                employment_draws["low"][:, index],
                low_mid,
                config.forecast_scenarios.interval_low,
                config.forecast_scenarios.interval_high,
            )
            high_s_low, high_s_high = _interval(
                employment_draws["high"][:, index],
                high_mid,
                config.forecast_scenarios.interval_low,
                config.forecast_scenarios.interval_high,
            )
            label = "scenario"
            rows.append(
                {
                    "track": track,
                    "code": code,
                    "year": year,
                    "share": point[code],
                    "mid": mid,
                    "low80": low80,
                    "high80": high80,
                    "low_scenario": low_mid,
                    "low_scenario_low80": low_s_low,
                    "low_scenario_high80": low_s_high,
                    "high_scenario": high_mid,
                    "high_scenario_low80": high_s_low,
                    "high_scenario_high80": high_s_high,
                    "scenario_label": label,
                    "range_source_horizon": source_horizon,
                    "range_scaled": scaled,
                    "range_substituted": substituted,
                }
            )
    outlook = pd.DataFrame(rows)
    _validate_outlook(outlook, track, config)
    return outlook, draws_by_year


def build_coverage(
    cases: pd.DataFrame,
    histories: dict[str, pd.DataFrame],
    models: dict[str, str],
    config: Config,
) -> pd.DataFrame:
    """Record hold-out share coverage for horizons 1 to 5."""
    rows: list[dict[str, object]] = []
    rng = np.random.default_rng(config.seed)
    for track in TRACKS:
        model_name = models[track]
        track_cases = cases[
            (cases["track"] == track) & (cases["model"] == model_name)
        ]
        for horizon in (1, 2, 3, 4, 5):
            horizon_cases = track_cases[track_cases["horizon"] == horizon]
            if horizon_cases.empty:
                rows.append(
                    {
                        "track": track,
                        "horizon": horizon,
                        "n_scored": 0,
                        "n_inside": 0,
                        "coverage": None,
                        "status": "unavailable",
                        "holdout_blocked": False,
                    }
                )
                continue
            n_inside = 0
            n_scored = 0
            holdout_blocked = False
            for origin, origin_cases in horizon_cases.groupby("origin"):
                remaining = horizon_cases[horizon_cases["origin"] != origin]
                if remaining.empty:
                    holdout_blocked = True
                    continue
                errors = _log_errors(remaining)
                history = histories[track]
                origin_history = history[history["year"] <= int(origin)]
                point = {
                    str(row.code): float(row.forecast_share)
                    for row in origin_cases.itertuples(index=False)
                }
                codes = list(point)
                share_draws = _share_draws(
                    point_shares=point,
                    codes=codes,
                    errors=errors,
                    n_draws=config.forecast_scenarios.n_draws,
                    scale=False,
                    source_horizon=horizon,
                    requested_horizon=horizon,
                    track=track,
                    year=int(origin) + horizon,
                    rng=rng,
                    share_sum_tolerance=config.models.share_sum_tolerance,
                )
                actuals = {
                    str(row.code): float(row.actual_share)
                    for row in origin_cases.itertuples(index=False)
                }
                for index, code in enumerate(codes):
                    low, high = _interval(
                        share_draws[:, index],
                        point[code],
                        config.forecast_scenarios.interval_low,
                        config.forecast_scenarios.interval_high,
                    )
                    n_scored += 1
                    if low <= actuals[code] <= high:
                        n_inside += 1
                _ = origin_history
            coverage = None if n_scored == 0 else n_inside / n_scored
            rows.append(
                {
                    "track": track,
                    "horizon": horizon,
                    "n_scored": n_scored,
                    "n_inside": n_inside,
                    "coverage": coverage,
                    "status": "unavailable" if n_scored == 0 else "scored",
                    "holdout_blocked": holdout_blocked and n_scored == 0,
                }
            )
    return pd.DataFrame(rows)


def simulate_baseline_draws(
    config: Config,
) -> dict[str, dict[int, pd.DataFrame]]:
    """Rebuild baseline employment draws with the forecast seed."""
    processed = config.data.processed
    employment = load_employment(processed / "employment.parquet")
    origin = config.forecast_scenarios.origin_year
    history_employment = employment[employment["year"] <= origin]
    track_a = build_track_a_shares(
        history_employment,
        config.pipeline.occupation_codes,
        config.models.share_sum_tolerance,
    )
    track_b = build_track_b_shares(
        build_track_b_employment(
            history_employment,
            config.pipeline.occupation_codes,
            max_year=origin,
        ),
        config.models.share_sum_tolerance,
    )
    cases = _load_table(processed / "backtest_cases.parquet", "Backtest cases")
    paths = pd.read_parquet(processed / "total_paths.parquet")
    rng = np.random.default_rng(config.seed)
    result: dict[str, dict[int, pd.DataFrame]] = {}
    histories = {TRACK_A: track_a, TRACK_B: track_b}
    models = {
        TRACK_A: config.models.track_a_chosen or "",
        TRACK_B: "average",
    }
    for track in TRACKS:
        _outlook, draws = build_track_outlook(
            track=track,
            history=histories[track],
            model_name=str(models[track]),
            cases=cases,
            paths=paths,
            config=config,
            rng=rng,
        )
        codes = (
            track_a_codes(config.pipeline.occupation_codes)
            if track == TRACK_A
            else occupation_codes_eurostat(config.pipeline.occupation_codes)
        )
        result[track] = {
            year: pd.DataFrame(values, columns=list(codes))
            for year, values in draws.items()
        }
    return result


def write_forecast_notes(
    readme_path: Path,
    *,
    coverage: pd.DataFrame | None = None,
    cases: pd.DataFrame | None = None,
) -> None:
    """Record the Track B average assignment and coverage notes in the README."""
    coverage_note = _coverage_note(coverage, cases)
    block = (
        f"{FORECAST_NOTE_START}\n"
        "## Forecast assignment\n\n"
        f"{TRACK_B_ASSIGNMENT} Official missing `OC63` values stay empty.\n"
        f"{coverage_note}"
        f"{FORECAST_NOTE_END}\n"
    )
    current = readme_path.read_text(encoding="utf-8") if readme_path.exists() else ""
    if FORECAST_NOTE_START in current and FORECAST_NOTE_END in current:
        start = current.index(FORECAST_NOTE_START)
        end = current.index(FORECAST_NOTE_END) + len(FORECAST_NOTE_END)
        updated = current[:start] + block.rstrip() + current[end:]
    else:
        updated = current.rstrip() + "\n\n" + block
    readme_path.write_text(updated, encoding="utf-8")


def _coverage_note(
    coverage: pd.DataFrame | None, cases: pd.DataFrame | None
) -> str:
    if coverage is None or cases is None or coverage.empty:
        return ""
    lines: list[str] = []
    blocked = coverage[
        (coverage["track"] == TRACK_B) & coverage["holdout_blocked"].astype(bool)
    ]
    if not blocked.empty:
        horizons = ", ".join(str(int(value)) for value in blocked["horizon"])
        lines.append(
            "Track B coverage for scored horizon(s) "
            f"{horizons} is unavailable because hold-out left no remaining "
            "origin errors. Track A errors were not borrowed."
        )
    if not lines:
        return ""
    return "\n".join(lines) + "\n"


def _horizon_errors(
    cases: pd.DataFrame, track: str, model_name: str, horizon: int
) -> tuple[int, bool, bool, np.ndarray]:
    track_cases = cases[(cases["track"] == track) & (cases["model"] == model_name)]
    scored = {
        int(value)
        for value in track_cases["horizon"].unique()
        if not track_cases[track_cases["horizon"] == value].empty
    }
    if horizon in scored:
        source = horizon
        substituted = False
    elif track == TRACK_B:
        shorter = [value for value in scored if value < horizon]
        if not shorter:
            raise PipelineError(
                "Track B has no scored errors for a needed horizon and no "
                "shorter scored horizon. Track B ranges stopped."
            )
        source = max(shorter)
        substituted = True
    elif horizon > 5 and 5 in scored:
        source = 5
        substituted = False
    else:
        raise PipelineError(
            f"{track_label(track)} lacks backtest errors for horizon {horizon}. "
            "Ranges stopped. The other track's errors were not borrowed."
        )
    scaled = horizon > source
    if horizon > 5 and source == 5:
        scaled = True
    errors = _log_errors(track_cases[track_cases["horizon"] == source])
    if errors.size == 0:
        raise PipelineError(
            f"{track_label(track)} has no usable log-share errors for horizon {horizon}"
        )
    return source, scaled, substituted, errors


def _share_draws(
    *,
    point_shares: dict[str, float],
    codes: list[str],
    errors: np.ndarray,
    n_draws: int,
    scale: bool,
    source_horizon: int,
    requested_horizon: int,
    track: str,
    year: int,
    rng: np.random.Generator,
    share_sum_tolerance: float,
) -> np.ndarray:
    factor = 1.0
    if scale:
        factor = float(np.sqrt(requested_horizon / source_horizon))
    draws = np.empty((n_draws, len(codes)), dtype=float)
    for code in codes:
        if point_shares[code] <= 0:
            raise PipelineError(
                f"{track_label(track)} {code} {year}: forecast share is not positive"
            )
    log_point = np.array([np.log(point_shares[code]) for code in codes], dtype=float)
    for draw in range(n_draws):
        sampled = rng.choice(errors, size=len(codes), replace=True) * factor
        converted = np.exp(log_point + sampled)
        if np.any(~np.isfinite(converted)) or np.any(converted <= 0):
            bad_index = int(
                np.where((~np.isfinite(converted)) | (converted <= 0))[0][0]
            )
            bad = codes[bad_index]
            raise PipelineError(
                f"{track_label(track)} {bad} {year} draw {draw}: "
                "resampled share is not positive"
            )
        total = float(converted.sum())
        if total <= 0:
            raise PipelineError(
                f"{track_label(track)} {year} draw {draw}: shares cannot be rescaled"
            )
        rescaled = converted / total
        if abs(float(rescaled.sum()) - 1.0) > share_sum_tolerance:
            raise PipelineError(
                f"{track_label(track)} {year} draw {draw}: shares do not sum to 1"
            )
        draws[draw] = rescaled
    return draws


def _interval(
    values: np.ndarray, mid: float, low_q: float, high_q: float
) -> tuple[float, float]:
    low = float(np.quantile(values, low_q))
    high = float(np.quantile(values, high_q))
    return min(low, mid), max(high, mid)


def _log_errors(cases: pd.DataFrame) -> np.ndarray:
    forecast = cases["forecast_share"].astype(float).to_numpy()
    actual = cases["actual_share"].astype(float).to_numpy()
    valid = (forecast > 0) & (actual > 0)
    return np.log(actual[valid]) - np.log(forecast[valid])


def _cedefop_multipliers(
    total: pd.DataFrame, origin: int, years: tuple[int, ...]
) -> dict[int, float]:
    lookup = {
        int(row.year): float(row.employed_thousands)
        for row in total.itertuples(index=False)
    }
    if origin not in lookup or lookup[origin] <= 0:
        raise PipelineError(f"Cedefop total is missing a positive {origin} value")
    start = lookup[origin]
    multipliers: dict[int, float] = {}
    for year in years:
        if year not in lookup:
            raise PipelineError(f"Cedefop total is missing year {year}")
        multipliers[year] = lookup[year] / start
    return multipliers


def _scenario_multiplier(
    baseline: float,
    year: int,
    origin: int,
    scenario: str,
    low_gap: float,
    high_gap: float,
) -> float:
    growth = baseline - 1.0
    shift = year - origin
    if scenario == "baseline":
        return baseline
    if scenario == "low":
        return 1.0 + growth - low_gap * shift
    if scenario == "high":
        return 1.0 + growth + high_gap * shift
    raise PipelineError(f"Unknown total scenario: {scenario}")


def _path_value(paths: pd.DataFrame, path: str, scenario: str, year: int) -> float:
    match = paths[
        (paths["path"] == path)
        & (paths["scenario"] == scenario)
        & (paths["year"] == year)
    ]
    if match.empty:
        raise PipelineError(f"Total path is missing {path} {scenario} {year}")
    return float(match.iloc[0]["employed_thousands"])


def _published_total(employment: pd.DataFrame, year: int) -> float:
    match = employment[(employment["code"] == "TOTAL") & (employment["year"] == year)]
    if match.empty or pd.isna(match.iloc[0]["employed_thousands"]):
        raise PipelineError(f"Official TOTAL employment is missing for {year}")
    return float(match.iloc[0]["employed_thousands"])


def _load_table(path: Path, label: str) -> pd.DataFrame:
    if not path.exists():
        raise PipelineError(f"{label} table is missing: {path.name}")
    try:
        return pd.read_parquet(path)
    except Exception as exc:
        raise PipelineError(f"{label} table is unreadable: {path.name}") from exc


def _validate_outlook(outlook: pd.DataFrame, track: str, config: Config) -> None:
    expected = 39 if track == TRACK_A else 40
    codes = set(outlook["code"])
    if len(codes) != expected:
        raise PipelineError(
            f"{track_label(track)} outlook has {len(codes)} codes, expected {expected}"
        )
    if track == TRACK_A and OC63 in codes:
        raise PipelineError("Track A outlook must omit OC63")
    if track == TRACK_B and OC63 not in codes:
        raise PipelineError("Track B outlook must include OC63")
    if (outlook["low80"] > outlook["mid"]).any() or (
        outlook["mid"] > outlook["high80"]
    ).any():
        raise PipelineError(f"{track_label(track)} baseline range does not contain mid")
    if (outlook["low_scenario_low80"] > outlook["low_scenario"]).any() or (
        outlook["low_scenario"] > outlook["low_scenario_high80"]
    ).any():
        raise PipelineError(
            f"{track_label(track)} low-scenario range does not contain mid"
        )
    if (outlook["high_scenario_low80"] > outlook["high_scenario"]).any() or (
        outlook["high_scenario"] > outlook["high_scenario_high80"]
    ).any():
        raise PipelineError(
            f"{track_label(track)} high-scenario range does not contain mid"
        )
    for year, group in outlook.groupby("year"):
        share_sum = float(group["share"].sum())
        if abs(share_sum - 1.0) > config.models.share_sum_tolerance:
            raise PipelineError(
                f"{track_label(track)} forecast shares do not sum to 1 for {year}"
            )


def _assert_official_unchanged(path: Path, original: pd.DataFrame) -> None:
    current = pd.read_parquet(path)
    if not current.equals(original):
        raise PipelineError("Official employment table changed during forecast")
