"""Two-track rolling backtest, scoring, and model choice."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from lmf.config import Config
from lmf.errors import PipelineError
from lmf.models import (
    OC63,
    TOTAL,
    TRACK_A,
    TRACK_B,
    build_track_a_shares,
    build_track_b_employment,
    build_track_b_shares,
    forecast_horizons,
    load_employment,
    occupation_codes_eurostat,
    origin_track_history,
    track_a_codes,
    write_track_tables,
)

TRACKS = (TRACK_A, TRACK_B)
SIMPLER_NON_NAIVE = ("linear_trend", "damped_trend", "average")
CHOICE_START = "<!-- lmf-model-choice-start -->"
CHOICE_END = "<!-- lmf-model-choice-end -->"


def run_backtest(
    config: Config,
    *,
    config_path: Path,
    readme_path: Path | None = None,
    choose_models: bool = True,
) -> None:
    """Build track tables, run the rolling backtest, and optionally choose models."""
    np.random.seed(config.seed)
    employment_path = config.data.processed / "employment.parquet"
    employment = load_employment(employment_path)
    write_track_tables(
        employment_path=employment_path,
        processed_dir=config.data.processed,
        occupation_codes=config.pipeline.occupation_codes,
        share_sum_tolerance=config.models.share_sum_tolerance,
    )
    cases, unavailable = _run_origins(employment, config)
    cases_table = pd.DataFrame(cases)
    unavailable_table = pd.DataFrame(unavailable)
    if cases_table.empty:
        cases_table = _empty_cases()
    if unavailable_table.empty:
        unavailable_table = _empty_unavailable()
    summary = build_summary(cases_table)
    processed = config.data.processed
    cases_table.to_parquet(processed / "backtest_cases.parquet", index=False)
    unavailable_table.to_parquet(
        processed / "backtest_unavailable.parquet", index=False
    )
    summary.to_parquet(processed / "backtest_summary.parquet", index=False)
    if choose_models:
        choose_and_record(
            config=config,
            config_path=config_path,
            employment=employment,
            cases=cases_table,
            readme_path=readme_path or Path("README.md"),
        )


def forecast_origin(
    employment: pd.DataFrame,
    occupation_codes: tuple[str, ...],
    *,
    origin: int,
    horizon: int,
    track: str,
    model_name: str,
    damped_phi: float,
    share_sum_tolerance: float,
) -> dict[str, pd.DataFrame | pd.Series]:
    """Forecast one origin using only years up to that origin."""
    history = origin_track_history(
        employment,
        occupation_codes,
        origin,
        track,
        share_sum_tolerance,
    )
    forecast = forecast_horizons(
        model_name,
        history,
        (horizon,),
        damped_phi=damped_phi,
        share_sum_tolerance=share_sum_tolerance,
        track=track,
    )[horizon]
    filled_oc63 = pd.Series(dtype=float)
    if track == TRACK_B:
        filled = history[history["code"] == OC63][
            ["year", "employed_thousands"]
        ].set_index("year")["employed_thousands"]
        filled_oc63 = filled
    return {
        "history": history.reset_index(drop=True),
        "forecast": forecast.reset_index(drop=True),
        "filled_oc63": filled_oc63,
    }


def naive_mae(history: pd.DataFrame, code: str) -> float:
    """Return in-sample one-step naive MAE in percentage points of share."""
    series = (
        history[history["code"] == code]
        .sort_values("year")["share"]
        .astype(float)
        .to_numpy()
    )
    if len(series) < 2:
        raise PipelineError(
            f"Naive MAE needs at least two training years for {code}"
        )
    diffs = np.abs(np.diff(series)) * 100.0
    return float(np.mean(diffs))


def score_case(
    *,
    forecast_share: float,
    actual_share: float,
    naive_error: float,
    mase_guard: str,
) -> dict[str, float | bool | None]:
    """Score one forecast against an official actual share."""
    if mase_guard != "unavailable":
        raise PipelineError(f"Unsupported MASE guard: {mase_guard}")
    abs_error_pp = abs(forecast_share - actual_share) * 100.0
    if naive_error == 0:
        return {
            "abs_error_pp": abs_error_pp,
            "mase": None,
            "mase_guarded": True,
        }
    return {
        "abs_error_pp": abs_error_pp,
        "mase": abs_error_pp / naive_error,
        "mase_guarded": False,
    }


def crosses_break(origin: int, target_year: int, break_years: tuple[int, ...]) -> bool:
    """Return True when a break year lies after the origin and on or before target."""
    return any(origin < year <= target_year for year in break_years)


def build_summary(cases: pd.DataFrame) -> pd.DataFrame:
    """Summarise MAE and mean MASE by horizon and by occupation."""
    rows: list[dict[str, object]] = []
    if cases.empty:
        return pd.DataFrame(
            columns=[
                "track",
                "model",
                "horizon",
                "code",
                "n_scored",
                "mae_pp",
                "mean_mase",
            ]
        )
    grouped_horizon = cases.groupby(["track", "model", "horizon"], dropna=False)
    for (track, model, horizon), group in grouped_horizon:
        rows.append(
            _summary_row(
                track=str(track),
                model=str(model),
                horizon=int(horizon),
                code=None,
                group=group,
            )
        )
    grouped_code = cases.groupby(["track", "model", "code"], dropna=False)
    for (track, model, code), group in grouped_code:
        rows.append(
            _summary_row(
                track=str(track),
                model=str(model),
                horizon=None,
                code=str(code),
                group=group,
            )
        )
    grouped_selection = cases.groupby(["track", "model"], dropna=False)
    for (track, model), group in grouped_selection:
        rows.append(
            _summary_row(
                track=str(track),
                model=str(model),
                horizon=None,
                code=None,
                group=group,
            )
        )
    return pd.DataFrame(rows)


def choose_track_model(
    cases: pd.DataFrame,
    track: str,
    candidates: tuple[str, ...],
    selection_horizons: tuple[int, ...],
) -> dict[str, object]:
    """Choose one model for a track, or record a stop."""
    selected = _selection_cases(cases, track, selection_horizons)
    if selected.empty:
        return {
            "track": track,
            "chosen": None,
            "stopped": True,
            "mean_mase": {},
            "reason": (
                f"{_track_title(track)} model choice stopped because "
                "horizons 3 to 5 had no scored cases."
            ),
        }
    mean_mase: dict[str, float | None] = {}
    for model in candidates:
        model_rows = selected[selected["model"] == model]
        available = model_rows.loc[~model_rows["mase_guarded"], "mase"]
        mean_mase[model] = None if available.empty else float(available.mean())
    if all(score is None for score in mean_mase.values()):
        return {
            "track": track,
            "chosen": None,
            "stopped": True,
            "mean_mase": mean_mase,
            "reason": (
                f"{_track_title(track)} model choice stopped because every "
                "horizons 3 to 5 MASE value was guarded."
            ),
        }
    naive_score = mean_mase.get("naive")
    better = [
        model
        for model in candidates
        if model != "naive"
        and mean_mase.get(model) is not None
        and naive_score is not None
        and float(mean_mase[model]) < float(naive_score)
    ]
    if not better:
        chosen = "naive"
        reason = (
            f"{_track_title(track)} chose naive because nothing clearly beat "
            "last-observed share on horizons 3 to 5. The README records that "
            "statement so a later public page can repeat it."
        )
    else:
        best = min(float(mean_mase[model]) for model in better)
        tied = [
            model
            for model in SIMPLER_NON_NAIVE
            if model in better and float(mean_mase[model]) == best
        ]
        chosen = tied[0]
        reason = (
            f"{_track_title(track)} chose {chosen} because it had the lowest "
            "mean MASE on horizons 3 to 5 and strictly beat naive. Ties among "
            "non-naive models keep the simpler name in the configured order."
        )
    return {
        "track": track,
        "chosen": chosen,
        "stopped": False,
        "mean_mase": mean_mase,
        "reason": reason,
    }


def sensitivity_choice(
    cases: pd.DataFrame,
    track: str,
    candidates: tuple[str, ...],
    selection_horizons: tuple[int, ...],
) -> dict[str, object]:
    """Repeat model choice after dropping forecasts that cross a break year."""
    selected = _selection_cases(cases, track, selection_horizons)
    remaining = selected[~selected["crosses_break"]]
    if remaining.empty:
        return {
            "track": track,
            "stopped": True,
            "chosen": None,
            "reason": (
                f"{_track_title(track)} break-year sensitivity stopped because "
                "too few scored horizons 3 to 5 cases remained."
            ),
        }
    decision = choose_track_model(
        remaining, track, candidates, selection_horizons
    )
    decision["reason"] = (
        f"{_track_title(track)} sensitivity comparison used "
        f"{len(remaining)} scored horizons 3 to 5 cases that did not cross a "
        f"break year. The sensitivity result is {decision['chosen']} and does "
        "not replace the main choice."
    )
    return decision


def jump_check(
    employment: pd.DataFrame,
    track_a_shares: pd.DataFrame,
    track_b_shares: pd.DataFrame,
    break_years: tuple[int, ...],
) -> dict[str, object]:
    """Compare break-year jumps in totals and in track shares."""
    years = sorted(int(year) for year in employment["year"].unique())
    first_year = years[0]
    rows: list[dict[str, object]] = []
    for year in break_years:
        previous = year - 1
        if year == first_year or previous not in years:
            continue
        total_jump = _absolute_percent_change(
            published_total(employment, previous),
            published_total(employment, year),
        )
        track_a_jump = _mean_share_jump(track_a_shares, previous, year)
        track_b_jump = _mean_share_jump(track_b_shares, previous, year)
        rows.append(
            {
                "year": year,
                "total_jump": total_jump,
                "track_a_share_jump": track_a_jump,
                "track_b_share_jump": track_b_jump,
                "track_a_total_larger": total_jump > track_a_jump,
                "track_b_total_larger": total_jump > track_b_jump,
            }
        )
    return {
        "years": rows,
        "track_a_total_larger": all(
            bool(row["track_a_total_larger"]) for row in rows
        )
        if rows
        else False,
        "track_b_total_larger": all(
            bool(row["track_b_total_larger"]) for row in rows
        )
        if rows
        else False,
    }


def choose_and_record(
    *,
    config: Config,
    config_path: Path,
    employment: pd.DataFrame,
    cases: pd.DataFrame,
    readme_path: Path,
) -> None:
    """Choose models, write records, and update configuration."""
    decisions = {
        track: choose_track_model(
            cases,
            track,
            config.models.candidates,
            config.models.selection_horizons,
        )
        for track in TRACKS
    }
    sensitivity = {
        track: sensitivity_choice(
            cases,
            track,
            config.models.candidates,
            config.models.selection_horizons,
        )
        for track in TRACKS
    }
    track_a = build_track_a_shares(
        employment,
        config.pipeline.occupation_codes,
        config.models.share_sum_tolerance,
    )
    track_b = build_track_b_shares(
        build_track_b_employment(employment, config.pipeline.occupation_codes),
        config.models.share_sum_tolerance,
    )
    jumps = jump_check(
        employment, track_a, track_b, config.models.break_years
    )
    notes = render_choice_notes(decisions, sensitivity, jumps)
    processed = config.data.processed
    (processed / "model_choice.md").write_text(notes, encoding="utf-8")
    write_chosen_models(
        config_path,
        None
        if decisions[TRACK_A]["stopped"]
        else str(decisions[TRACK_A]["chosen"]),
        None
        if decisions[TRACK_B]["stopped"]
        else str(decisions[TRACK_B]["chosen"]),
    )
    write_readme_notes(readme_path, notes)


def render_choice_notes(
    decisions: dict[str, dict[str, object]],
    sensitivity: dict[str, dict[str, object]],
    jumps: dict[str, object],
) -> str:
    """Render the English model-choice record."""
    track_a = decisions[TRACK_A]
    track_b = decisions[TRACK_B]
    same = (
        not track_a["stopped"]
        and not track_b["stopped"]
        and track_a["chosen"] == track_b["chosen"]
    )
    if track_a["stopped"] or track_b["stopped"]:
        same_text = (
            "The tracks cannot be compared as choosing the same model because "
            "at least one track stopped."
        )
    elif same:
        same_text = "Both tracks chose the same model."
    else:
        same_text = "The two tracks chose different models."
    lines = [
        "# Model choice",
        "",
        f"Track A decision: {_decision_label(track_a)}",
        f"Track B decision: {_decision_label(track_b)}",
        f"Same model: {same_text}",
        "Selection window: mean MASE on horizons 3 to 5.",
        "",
        "## Reasons",
        "",
        str(track_a["reason"]),
        "",
        str(track_b["reason"]),
        "",
        "## Break-year sensitivity",
        "",
        str(sensitivity[TRACK_A]["reason"]),
        "",
        str(sensitivity[TRACK_B]["reason"]),
        "",
        "## Jump check",
        "",
    ]
    year_rows = jumps["years"]
    if not year_rows:
        lines.append("No break-year jump comparison could be calculated.")
    else:
        for row in year_rows:
            track_a_cmp = (
                "totals larger"
                if row["track_a_total_larger"]
                else "shares larger or equal"
            )
            track_b_cmp = (
                "totals larger"
                if row["track_b_total_larger"]
                else "shares larger or equal"
            )
            lines.append(
                f"- {row['year']}: total jump {row['total_jump']:.4f}; "
                f"Track A share jump {row['track_a_share_jump']:.4f} "
                f"({track_a_cmp}); "
                f"Track B share jump {row['track_b_share_jump']:.4f} "
                f"({track_b_cmp})."
            )
        lines.append(
            "The jump check records whether year-to-year jumps at break years "
            "are larger in national totals than in shares."
        )
    lines.append("")
    return "\n".join(lines)


def write_chosen_models(
    config_path: Path, track_a_chosen: str | None, track_b_chosen: str | None
) -> None:
    """Write completed chosen-model names into config.yaml."""
    text = config_path.read_text(encoding="utf-8")
    text = _replace_chosen_field(text, "track_a_chosen", track_a_chosen)
    text = _replace_chosen_field(text, "track_b_chosen", track_b_chosen)
    config_path.write_text(text, encoding="utf-8")


def write_readme_notes(readme_path: Path, notes: str) -> None:
    """Insert or replace the English model-choice notes in the README."""
    block = f"{CHOICE_START}\n{notes.rstrip()}\n{CHOICE_END}\n"
    if readme_path.exists():
        current = readme_path.read_text(encoding="utf-8")
    else:
        current = ""
    if CHOICE_START in current and CHOICE_END in current:
        pattern = re.compile(
            re.escape(CHOICE_START) + r".*?" + re.escape(CHOICE_END),
            flags=re.DOTALL,
        )
        updated = pattern.sub(block.rstrip(), current)
    else:
        updated = current.rstrip() + "\n\n" + block
    readme_path.write_text(updated, encoding="utf-8")


def _selection_cases(
    cases: pd.DataFrame, track: str, selection_horizons: tuple[int, ...]
) -> pd.DataFrame:
    if cases.empty:
        return cases
    return cases[
        (cases["track"] == track) & (cases["horizon"].isin(selection_horizons))
    ]


def _track_title(track: str) -> str:
    if track == TRACK_A:
        return "Track A"
    if track == TRACK_B:
        return "Track B"
    return track


def _decision_label(decision: dict[str, object]) -> str:
    if decision["stopped"]:
        return "recorded stop"
    return str(decision["chosen"])


def _absolute_percent_change(previous: float, current: float) -> float:
    if previous == 0:
        raise PipelineError("Cannot compute a percent change from a zero total")
    return abs(current / previous - 1.0)


def _mean_share_jump(shares: pd.DataFrame, previous: int, year: int) -> float:
    left = shares[shares["year"] == previous][["code", "share"]]
    right = shares[shares["year"] == year][["code", "share"]]
    merged = left.merge(right, on="code", suffixes=("_prev", "_year"))
    if merged.empty:
        raise PipelineError(
            f"Share jump check is missing overlapping codes for {year}"
        )
    changes = []
    for row in merged.itertuples(index=False):
        previous_share = float(row.share_prev)
        if previous_share == 0:
            raise PipelineError(
                f"Share jump check cannot divide by a zero share in {previous}"
            )
        changes.append(abs(float(row.share_year) / previous_share - 1.0))
    return float(np.mean(changes))


def _replace_chosen_field(
    text: str, key: str, value: str | None
) -> str:
    rendered = "null" if value is None else value
    pattern = re.compile(rf"^(\s*{key}:\s*).*$", flags=re.MULTILINE)
    if not pattern.search(text):
        raise PipelineError(f"Configuration is missing models.{key}")
    return pattern.sub(rf"\g<1>{rendered}", text, count=1)


def _run_origins(
    employment: pd.DataFrame, config: Config
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    cases: list[dict[str, object]] = []
    unavailable: list[dict[str, object]] = []
    last_year = int(employment["year"].max())
    occupation_codes = config.pipeline.occupation_codes
    tolerance = config.models.share_sum_tolerance
    for origin in config.models.origins:
        for track in TRACKS:
            history = origin_track_history(
                employment,
                occupation_codes,
                origin,
                track,
                tolerance,
            )
            codes = (
                track_a_codes(occupation_codes)
                if track == TRACK_A
                else occupation_codes_eurostat(occupation_codes)
            )
            naive_errors = {code: naive_mae(history, code) for code in codes}
            forecasts: dict[tuple[str, int], pd.DataFrame] = {}
            for model_name in config.models.candidates:
                model_forecasts = forecast_horizons(
                    model_name,
                    history,
                    config.models.horizons,
                    damped_phi=config.models.damped_phi,
                    share_sum_tolerance=tolerance,
                    track=track,
                )
                for horizon, forecast in model_forecasts.items():
                    forecasts[(model_name, horizon)] = forecast
            for horizon in config.models.horizons:
                target_year = origin + horizon
                reason = _unavailable_reason(
                    employment,
                    occupation_codes,
                    track,
                    target_year,
                    last_year,
                )
                if reason is not None:
                    unavailable.append(
                        {
                            "track": track,
                            "origin": origin,
                            "horizon": horizon,
                            "target_year": target_year,
                            "reason": reason,
                        }
                    )
                    continue
                actuals = _actual_shares(
                    employment,
                    occupation_codes,
                    track,
                    target_year,
                    tolerance,
                )
                crossed = crosses_break(
                    origin, target_year, config.models.break_years
                )
                for model_name in config.models.candidates:
                    forecast = forecasts[(model_name, horizon)].set_index("code")
                    for code in codes:
                        scored = score_case(
                            forecast_share=float(forecast.loc[code, "share"]),
                            actual_share=actuals[code],
                            naive_error=naive_errors[code],
                            mase_guard=config.models.mase_guard,
                        )
                        cases.append(
                            {
                                "track": track,
                                "origin": origin,
                                "horizon": horizon,
                                "target_year": target_year,
                                "model": model_name,
                                "code": code,
                                "forecast_share": float(
                                    forecast.loc[code, "share"]
                                ),
                                "actual_share": actuals[code],
                                "abs_error_pp": scored["abs_error_pp"],
                                "mase": scored["mase"],
                                "mase_guarded": scored["mase_guarded"],
                                "crosses_break": crossed,
                            }
                        )
    return cases, unavailable


def _unavailable_reason(
    employment: pd.DataFrame,
    occupation_codes: tuple[str, ...],
    track: str,
    target_year: int,
    last_year: int,
) -> str | None:
    if target_year > last_year:
        return "Target year is after the last published year"
    if track == TRACK_A:
        codes = track_a_codes(occupation_codes)
        if _year_complete(employment, codes, target_year):
            return None
        return "Target year lacks published Track A employment"
    codes = occupation_codes_eurostat(occupation_codes)
    if _year_complete(employment, codes, target_year):
        return None
    return (
        "Target year lacks official complete 40-group employment"
    )


def _actual_shares(
    employment: pd.DataFrame,
    occupation_codes: tuple[str, ...],
    track: str,
    target_year: int,
    share_sum_tolerance: float,
) -> dict[str, float]:
    year_table = employment[employment["year"] == target_year]
    if track == TRACK_A:
        shares = build_track_a_shares(
            year_table, occupation_codes, share_sum_tolerance
        )
    else:
        codes = occupation_codes_eurostat(occupation_codes)
        values = {}
        for code in codes:
            match = year_table[year_table["code"] == code]
            raw = match.iloc[0]["employed_thousands"]
            if raw is None or pd.isna(raw):
                raise PipelineError(
                    f"Official Track B actual is missing {code} {target_year}"
                )
            values[code] = float(raw)
        total = sum(values.values())
        shares = pd.DataFrame(
            [
                {"code": code, "share": value / total}
                for code, value in values.items()
            ]
        )
    return {
        str(row.code): float(row.share) for row in shares.itertuples(index=False)
    }


def _year_complete(
    employment: pd.DataFrame, codes: tuple[str, ...], year: int
) -> bool:
    year_rows = employment[employment["year"] == year]
    lookup = {
        str(row.code): row.employed_thousands
        for row in year_rows.itertuples(index=False)
    }
    for code in codes:
        raw = lookup.get(code)
        if raw is None or pd.isna(raw):
            return False
    return True


def _summary_row(
    *,
    track: str,
    model: str,
    horizon: int | None,
    code: str | None,
    group: pd.DataFrame,
) -> dict[str, object]:
    available = group.loc[~group["mase_guarded"], "mase"]
    mean_mase = None if available.empty else float(available.mean())
    return {
        "track": track,
        "model": model,
        "horizon": horizon,
        "code": code,
        "n_scored": int(len(group)),
        "mae_pp": float(group["abs_error_pp"].mean()),
        "mean_mase": mean_mase,
    }


def _empty_cases() -> pd.DataFrame:
    return pd.DataFrame(
        columns=[
            "track",
            "origin",
            "horizon",
            "target_year",
            "model",
            "code",
            "forecast_share",
            "actual_share",
            "abs_error_pp",
            "mase",
            "mase_guarded",
            "crosses_break",
        ]
    )


def _empty_unavailable() -> pd.DataFrame:
    return pd.DataFrame(
        columns=["track", "origin", "horizon", "target_year", "reason"]
    )


def published_total(employment: pd.DataFrame, year: int) -> float:
    """Return the published TOTAL employment for a year."""
    match = employment[
        (employment["code"] == TOTAL) & (employment["year"] == year)
    ]
    if match.empty:
        raise PipelineError(f"Official TOTAL employment is missing for {year}")
    raw = match.iloc[0]["employed_thousands"]
    if raw is None or pd.isna(raw):
        raise PipelineError(f"Official TOTAL employment is missing for {year}")
    return float(raw)
