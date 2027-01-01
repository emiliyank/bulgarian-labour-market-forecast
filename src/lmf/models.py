"""Track share histories and the four share-forecast models."""

from __future__ import annotations

import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.tsa.holtwinters import Holt

from lmf.errors import PipelineError

TRACK_A = "track_a_39"
TRACK_B = "track_b_40_filled"
TRACK_A_LABEL = "Track A"
TRACK_B_LABEL = "Track B"
OC63 = "OC63"
TOTAL = "TOTAL"
MODEL_NAMES = ("naive", "linear_trend", "damped_trend", "average")
EMPLOYMENT_COLUMNS = ("code", "year", "employed_thousands")


def eurostat_code(code: str) -> str:
    """Return the Eurostat occupation code used in processed tables."""
    if code in {TOTAL, OC63} or code.startswith("OC"):
        return code
    return f"OC{code}"


def occupation_codes_eurostat(occupation_codes: tuple[str, ...]) -> tuple[str, ...]:
    """Return the 40 Eurostat occupation codes."""
    return tuple(eurostat_code(code) for code in occupation_codes)


def track_a_codes(occupation_codes: tuple[str, ...]) -> tuple[str, ...]:
    """Return Track A codes, excluding OC63."""
    return tuple(
        code for code in occupation_codes_eurostat(occupation_codes) if code != OC63
    )


def track_label(track: str) -> str:
    """Return a readable track name for error messages."""
    if track == TRACK_A:
        return TRACK_A_LABEL
    if track == TRACK_B:
        return TRACK_B_LABEL
    return track


def load_employment(path: Path) -> pd.DataFrame:
    """Load official employment or stop if the table is missing or unreadable."""
    if not path.exists():
        raise PipelineError(
            "Official employment table is missing: employment.parquet. "
            "Run process before backtest."
        )
    try:
        table = pd.read_parquet(path)
    except Exception as exc:
        raise PipelineError(
            "Official employment table is unreadable: employment.parquet"
        ) from exc
    for column in EMPLOYMENT_COLUMNS:
        if column not in table.columns:
            raise PipelineError(
                f"Official employment table is missing column {column}"
            )
    return table


def build_track_a_shares(
    employment: pd.DataFrame,
    occupation_codes: tuple[str, ...],
    share_sum_tolerance: float,
) -> pd.DataFrame:
    """Build 39-group Track A shares from published employment."""
    codes = track_a_codes(occupation_codes)
    rows: list[dict[str, object]] = []
    years = sorted(int(year) for year in employment["year"].unique())
    for year in years:
        values = _published_values(employment, year, codes, TRACK_A)
        total = sum(values.values())
        if total <= 0:
            raise PipelineError(
                f"{TRACK_A_LABEL} employment sum is not positive for {year}"
            )
        year_rows: list[dict[str, object]] = []
        for code in codes:
            employed = values[code]
            share = employed / total
            _require_non_negative_share(TRACK_A, code, year, share)
            year_rows.append(
                {
                    "code": code,
                    "year": year,
                    "employed_thousands": employed,
                    "share": share,
                }
            )
        _require_share_sum(year_rows, TRACK_A, year, share_sum_tolerance)
        rows.extend(year_rows)
    return pd.DataFrame(rows)


def build_track_b_employment(
    employment: pd.DataFrame,
    occupation_codes: tuple[str, ...],
    max_year: int | None = None,
) -> pd.DataFrame:
    """Build Track B employment with the labeled OC63 carry-forward fill."""
    codes = occupation_codes_eurostat(occupation_codes)
    table = employment.copy()
    if max_year is not None:
        table = table[table["year"] <= max_year]
    years = sorted(int(year) for year in table["year"].unique())
    if not years:
        raise PipelineError(f"{TRACK_B_LABEL} has no employment years to fill")
    rows: list[dict[str, object]] = []
    previous_value: float | None = None
    source_year: int | None = None
    for year in years:
        for code in codes:
            official = _official_value(table, code, year)
            if code != OC63:
                if official is None:
                    raise PipelineError(
                        f"{TRACK_B_LABEL} {code} {year}: published employment "
                        "is missing"
                    )
                rows.append(
                    {
                        "code": code,
                        "year": year,
                        "employed_thousands": official,
                        "filled": False,
                        "filled_from_year": pd.NA,
                    }
                )
                continue
            if official is not None:
                previous_value = official
                source_year = year
                rows.append(
                    {
                        "code": OC63,
                        "year": year,
                        "employed_thousands": official,
                        "filled": False,
                        "filled_from_year": pd.NA,
                    }
                )
                continue
            if previous_value is None or source_year is None:
                raise PipelineError(
                    f"{TRACK_B_LABEL} {OC63} {year}: cannot copy a previous "
                    "OC63 value"
                )
            rows.append(
                {
                    "code": OC63,
                    "year": year,
                    "employed_thousands": previous_value,
                    "filled": True,
                    "filled_from_year": source_year,
                }
            )
    filled = pd.DataFrame(rows)
    filled["filled_from_year"] = filled["filled_from_year"].astype("Int64")
    return filled


def build_track_b_shares(
    track_b_employment: pd.DataFrame, share_sum_tolerance: float
) -> pd.DataFrame:
    """Build 40-group Track B shares from official or filled employment."""
    rows: list[dict[str, object]] = []
    years = sorted(int(year) for year in track_b_employment["year"].unique())
    for year in years:
        group = track_b_employment[track_b_employment["year"] == year]
        if group["employed_thousands"].isna().any():
            missing = group[group["employed_thousands"].isna()].iloc[0]
            raise PipelineError(
                f"{TRACK_B_LABEL} {missing.code} {year}: employment is missing"
            )
        total = float(group["employed_thousands"].sum())
        if total <= 0:
            raise PipelineError(
                f"{TRACK_B_LABEL} employment sum is not positive for {year}"
            )
        year_rows: list[dict[str, object]] = []
        for row in group.itertuples(index=False):
            employed = float(row.employed_thousands)
            share = employed / total
            _require_non_negative_share(TRACK_B, str(row.code), year, share)
            year_rows.append(
                {
                    "code": str(row.code),
                    "year": year,
                    "employed_thousands": employed,
                    "share": share,
                    "filled": bool(row.filled),
                    "filled_from_year": row.filled_from_year,
                }
            )
        _require_share_sum(year_rows, TRACK_B, year, share_sum_tolerance)
        rows.extend(year_rows)
    shares = pd.DataFrame(rows)
    shares["filled_from_year"] = shares["filled_from_year"].astype("Int64")
    return shares


def write_track_tables(
    *,
    employment_path: Path,
    processed_dir: Path,
    occupation_codes: tuple[str, ...],
    share_sum_tolerance: float,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Write derived track tables without rewriting official employment."""
    employment = load_employment(employment_path)
    track_a = build_track_a_shares(
        employment, occupation_codes, share_sum_tolerance
    )
    track_b_employment = build_track_b_employment(employment, occupation_codes)
    track_b_shares = build_track_b_shares(track_b_employment, share_sum_tolerance)
    processed_dir.mkdir(parents=True, exist_ok=True)
    track_a.to_parquet(processed_dir / "track_a_shares.parquet", index=False)
    track_b_employment.to_parquet(
        processed_dir / "track_b_employment.parquet", index=False
    )
    track_b_shares.to_parquet(processed_dir / "track_b_shares.parquet", index=False)
    return track_a, track_b_employment, track_b_shares


def fit_forecast(
    model_name: str,
    history: pd.DataFrame,
    horizon: int,
    *,
    damped_phi: float,
    share_sum_tolerance: float,
    track: str,
) -> pd.DataFrame:
    """Fit one share model on a track history and forecast a horizon."""
    if model_name not in MODEL_NAMES:
        raise PipelineError(f"Unknown share model: {model_name}")
    if horizon < 1:
        raise PipelineError(f"Forecast horizon must be positive, got {horizon}")
    _validate_history_shares(history, track)
    forecasts = forecast_horizons(
        model_name,
        history,
        (horizon,),
        damped_phi=damped_phi,
        share_sum_tolerance=share_sum_tolerance,
        track=track,
    )
    return forecasts[horizon]


def forecast_horizons(
    model_name: str,
    history: pd.DataFrame,
    horizons: tuple[int, ...],
    *,
    damped_phi: float,
    share_sum_tolerance: float,
    track: str,
) -> dict[int, pd.DataFrame]:
    """Fit one share model once and forecast every requested horizon."""
    if model_name not in MODEL_NAMES:
        raise PipelineError(f"Unknown share model: {model_name}")
    if not horizons or any(horizon < 1 for horizon in horizons):
        raise PipelineError("Forecast horizons must be positive integers")
    _validate_history_shares(history, track)
    last_year = int(history["year"].max())
    if model_name == "average":
        parts = {
            name: forecast_horizons(
                name,
                history,
                horizons,
                damped_phi=damped_phi,
                share_sum_tolerance=share_sum_tolerance,
                track=track,
            )
            for name in ("naive", "linear_trend", "damped_trend")
        }
        results: dict[int, pd.DataFrame] = {}
        codes = [str(code) for code in parts["naive"][horizons[0]]["code"]]
        for horizon in horizons:
            converted = {
                code: float(
                    np.mean(
                        [
                            float(
                                parts[name][horizon]
                                .set_index("code")
                                .loc[code, "share"]
                            )
                            for name in ("naive", "linear_trend", "damped_trend")
                        ]
                    )
                )
                for code in codes
            }
            target_year = last_year + horizon
            rescaled = _rescale_shares(
                converted, track, target_year, share_sum_tolerance
            )
            results[horizon] = pd.DataFrame(
                [{"code": code, "share": share} for code, share in rescaled.items()]
            )
        return results
    converted_by_horizon = _converted_forecasts(
        model_name,
        history,
        horizons,
        damped_phi=damped_phi,
        track=track,
    )
    results = {}
    for horizon in horizons:
        target_year = last_year + horizon
        rescaled = _rescale_shares(
            converted_by_horizon[horizon],
            track,
            target_year,
            share_sum_tolerance,
        )
        results[horizon] = pd.DataFrame(
            [{"code": code, "share": share} for code, share in rescaled.items()]
        )
    return results


def origin_track_history(
    employment: pd.DataFrame,
    occupation_codes: tuple[str, ...],
    origin: int,
    track: str,
    share_sum_tolerance: float,
) -> pd.DataFrame:
    """Build a track share history using only years up to the origin."""
    limited = employment[employment["year"] <= origin]
    if track == TRACK_A:
        return build_track_a_shares(limited, occupation_codes, share_sum_tolerance)
    if track == TRACK_B:
        filled = build_track_b_employment(
            limited, occupation_codes, max_year=origin
        )
        return build_track_b_shares(filled, share_sum_tolerance)
    raise PipelineError(f"Unknown track: {track}")


def _converted_forecasts(
    model_name: str,
    history: pd.DataFrame,
    horizons: tuple[int, ...],
    *,
    damped_phi: float,
    track: str,
) -> dict[int, dict[str, float]]:
    converted: dict[int, dict[str, float]] = {horizon: {} for horizon in horizons}
    last_year = int(history["year"].max())
    max_horizon = max(horizons)
    for code, series in history.groupby("code"):
        ordered = series.sort_values("year")
        years = ordered["year"].astype(int).to_numpy()
        shares = ordered["share"].astype(float).to_numpy()
        if model_name == "naive":
            values = {horizon: float(shares[-1]) for horizon in horizons}
        elif model_name == "linear_trend":
            values = _linear_trend_forecasts(years, shares, last_year, horizons)
        elif model_name == "damped_trend":
            path = _damped_trend_path(shares, max_horizon, damped_phi)
            values = {horizon: path[horizon] for horizon in horizons}
        else:
            raise PipelineError(f"Unknown share model: {model_name}")
        for horizon, value in values.items():
            target_year = last_year + horizon
            if not np.isfinite(value) or value <= 0:
                raise PipelineError(
                    f"{track_label(track)} {code} {target_year}: converted share "
                    "is not positive"
                )
            converted[horizon][str(code)] = float(value)
    return converted


def _linear_trend_forecasts(
    years: np.ndarray,
    shares: np.ndarray,
    last_year: int,
    horizons: tuple[int, ...],
) -> dict[int, float]:
    design = sm.add_constant(years.astype(float), has_constant="add")
    fitted = sm.OLS(np.log(shares), design).fit()
    forecasts: dict[int, float] = {}
    for horizon in horizons:
        target_year = last_year + horizon
        log_forecast = float(
            fitted.params[0] + fitted.params[1] * float(target_year)
        )
        forecasts[horizon] = float(np.exp(log_forecast))
    return forecasts


def _damped_trend_path(
    shares: np.ndarray, max_horizon: int, damped_phi: float
) -> dict[int, float]:
    series = pd.Series(np.log(shares), dtype=float)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fitted = Holt(
                series,
                damped_trend=True,
                initialization_method="estimated",
            ).fit(damping_trend=float(damped_phi), optimized=True)
            forecast = fitted.forecast(max_horizon)
    except Exception as exc:
        raise PipelineError("Damped-trend model could not be fitted") from exc
    return {
        horizon: float(np.exp(float(forecast.iloc[horizon - 1])))
        for horizon in range(1, max_horizon + 1)
    }


def _rescale_shares(
    shares: dict[str, float],
    track: str,
    year: int,
    share_sum_tolerance: float,
) -> dict[str, float]:
    total = float(sum(shares.values()))
    if total <= 0:
        raise PipelineError(
            f"{track_label(track)} forecast shares cannot be rescaled for {year}"
        )
    rescaled = {code: value / total for code, value in shares.items()}
    share_sum = float(sum(rescaled.values()))
    if abs(share_sum - 1.0) > share_sum_tolerance:
        raise PipelineError(
            f"{track_label(track)} forecast shares do not sum to 1 for {year}"
        )
    for code, share in rescaled.items():
        _require_positive_share(track, code, year, share)
    return rescaled


def _validate_history_shares(history: pd.DataFrame, track: str) -> None:
    required = ("code", "year", "share")
    for column in required:
        if column not in history.columns:
            raise PipelineError(
                f"{track_label(track)} history is missing column {column}"
            )
    if history.empty:
        raise PipelineError(f"{track_label(track)} history is empty")
    for row in history.itertuples(index=False):
        share = row.share
        code = str(row.code)
        year = int(row.year)
        if share is None or pd.isna(share) or float(share) <= 0:
            raise PipelineError(
                f"{track_label(track)} {code} {year}: share is missing, "
                "zero, or negative"
            )


def _require_positive_share(
    track: str, code: str, year: int, share: float
) -> None:
    if not np.isfinite(share) or share <= 0:
        raise PipelineError(
            f"{track_label(track)} {code} {year}: share is missing, "
            "zero, or negative"
        )


def _require_non_negative_share(
    track: str, code: str, year: int, share: float
) -> None:
    if not np.isfinite(share) or share < 0:
        raise PipelineError(
            f"{track_label(track)} {code} {year}: share is missing or negative"
        )


def _require_share_sum(
    rows: list[dict[str, object]],
    track: str,
    year: int,
    share_sum_tolerance: float,
) -> None:
    total = float(sum(float(row["share"]) for row in rows))
    if abs(total - 1.0) > share_sum_tolerance:
        raise PipelineError(
            f"{track_label(track)} shares do not sum to 1 for {year}"
        )


def _published_values(
    employment: pd.DataFrame,
    year: int,
    codes: tuple[str, ...],
    track: str,
) -> dict[str, float]:
    values: dict[str, float] = {}
    year_rows = employment[employment["year"] == year]
    lookup = {
        str(row.code): row.employed_thousands
        for row in year_rows.itertuples(index=False)
    }
    for code in codes:
        raw = lookup.get(code)
        if raw is None or pd.isna(raw):
            raise PipelineError(
                f"{track_label(track)} {code} {year}: published employment "
                "is missing"
            )
        employed = float(raw)
        if employed < 0:
            raise PipelineError(
                f"{track_label(track)} {code} {year}: employment is negative"
            )
        values[code] = employed
    return values


def _official_value(
    employment: pd.DataFrame, code: str, year: int
) -> float | None:
    match = employment[
        (employment["code"] == code) & (employment["year"] == year)
    ]
    if match.empty:
        raise PipelineError(
            f"Official employment table is missing {code} {year}"
        )
    raw = match.iloc[0]["employed_thousands"]
    if raw is None or pd.isna(raw):
        return None
    return float(raw)
