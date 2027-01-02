"""Typed loader for the project configuration file."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

DEFAULT_CONFIG_NAME = "config.yaml"
REQUIRED_TOP_LEVEL = (
    "seed",
    "data",
    "sources",
    "pipeline",
    "models",
    "forecast_scenarios",
    "shortage_index",
)
REQUIRED_DATA_KEYS = ("raw", "reference", "processed", "output")
REQUIRED_SOURCES_KEYS = ("eurostat", "clssi", "cedefop_dir")
REQUIRED_URL_KEYS = ("url",)
REQUIRED_PIPELINE_KEYS = (
    "occupation_codes",
    "cedefop_country",
    "cedefop_small_persons",
    "cedefop_sum_tolerance_thousands",
    "eurostat_small_thousands",
    "jump_pct",
    "http_timeout_seconds",
    "eurostat_updated",
    "expected_total",
)
EXPECTED_OCCUPATION_COUNT = 40
REQUIRED_FORECAST_KEYS = (
    "origin_year",
    "outlook_years",
    "scenario_year",
    "n_draws",
    "interval_low",
    "interval_high",
    "low_annual_gap",
    "high_annual_gap",
    "low_assumption",
    "high_assumption",
)
REQUIRED_SHORTAGE_KEYS = (
    "growth_start_year",
    "growth_end_year",
    "replacement_start_year",
    "replacement_end_year",
    "min_components",
    "n_confidence_runs",
    "confidence_high",
    "confidence_medium",
    "openings_rel_tolerance",
    "survey_path",
    "education_year",
)
EXPECTED_OUTLOOK_YEARS = (2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033, 2034, 2035)
REQUIRED_MODELS_KEYS = (
    "candidates",
    "damped_phi",
    "origins",
    "horizons",
    "selection_horizons",
    "break_years",
    "share_sum_tolerance",
    "mase_guard",
    "track_a_chosen",
    "track_b_chosen",
)
ALLOWED_CANDIDATES = ("naive", "linear_trend", "damped_trend", "average")
ALLOWED_ORIGINS = (2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024)
ALLOWED_HORIZONS = (1, 2, 3, 4, 5)
ALLOWED_SELECTION_HORIZONS = (3, 4, 5)
ALLOWED_BREAK_YEARS = (2011, 2019, 2021, 2024)
ALLOWED_MASE_GUARD = "unavailable"


class ConfigError(Exception):
    """Raised when configuration cannot be loaded."""


@dataclass(frozen=True, slots=True)
class DataPaths:
    raw: Path
    reference: Path
    processed: Path
    output: Path


@dataclass(frozen=True, slots=True)
class SourceSettings:
    eurostat_url: str
    clssi_url: str
    cedefop_dir: Path


@dataclass(frozen=True, slots=True)
class PipelineSettings:
    occupation_codes: tuple[str, ...]
    cedefop_country: str
    cedefop_small_persons: int
    cedefop_sum_tolerance_thousands: float
    eurostat_small_thousands: float
    jump_pct: float
    http_timeout_seconds: float
    eurostat_updated: str
    expected_total: dict[int, float]


@dataclass(frozen=True, slots=True)
class ModelSettings:
    candidates: tuple[str, ...]
    damped_phi: float
    origins: tuple[int, ...]
    horizons: tuple[int, ...]
    selection_horizons: tuple[int, ...]
    break_years: tuple[int, ...]
    share_sum_tolerance: float
    mase_guard: str
    track_a_chosen: str | None
    track_b_chosen: str | None


@dataclass(frozen=True, slots=True)
class ForecastScenarioSettings:
    origin_year: int
    outlook_years: tuple[int, ...]
    scenario_year: int
    n_draws: int
    interval_low: float
    interval_high: float
    low_annual_gap: float
    high_annual_gap: float
    low_assumption: str
    high_assumption: str


@dataclass(frozen=True, slots=True)
class ShortageIndexSettings:
    growth_start_year: int
    growth_end_year: int
    replacement_start_year: int
    replacement_end_year: int
    min_components: int
    n_confidence_runs: int
    confidence_high: float
    confidence_medium: float
    openings_rel_tolerance: float
    survey_path: Path
    education_year: int


@dataclass(frozen=True, slots=True)
class Config:
    seed: int
    data: DataPaths
    sources: SourceSettings
    pipeline: PipelineSettings
    models: ModelSettings
    forecast_scenarios: ForecastScenarioSettings
    shortage_index: ShortageIndexSettings


def load_config(path: Path | None = None) -> Config:
    """Load and validate config.yaml. Raise ConfigError on any problem."""
    config_path = Path(path) if path is not None else Path(DEFAULT_CONFIG_NAME)
    display_name = config_path.name

    if not config_path.exists():
        raise ConfigError(f"Configuration file not found: {display_name}")

    try:
        raw_text = config_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise ConfigError(
            f"Configuration file is unreadable: {display_name} ({exc})"
        ) from exc
    except UnicodeDecodeError as exc:
        raise ConfigError(
            f"Configuration file is unreadable: {display_name} ({exc})"
        ) from exc

    try:
        loaded = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        mark = getattr(exc, "problem_mark", None)
        if mark is not None:
            line = mark.line + 1
            column = mark.column + 1
            problem = getattr(exc, "problem", None) or str(exc)
            raise ConfigError(
                "Invalid YAML in "
                f"{display_name} at line {line}, column {column}: {problem}"
            ) from exc
        raise ConfigError(f"Invalid YAML in {display_name}: {exc}") from exc

    if not isinstance(loaded, dict):
        raise ConfigError(
            f"Invalid configuration in {display_name}: expected a mapping"
        )

    _reject_unknown_keys(loaded, REQUIRED_TOP_LEVEL, prefix="")
    for key in REQUIRED_TOP_LEVEL:
        if key not in loaded:
            raise ConfigError(f"Missing required configuration key: {key}")

    seed = _require_int(loaded["seed"], "seed")
    data = _load_data_paths(loaded["data"], config_path.parent)
    sources = _load_sources(loaded["sources"], config_path.parent)
    pipeline = _load_pipeline(loaded["pipeline"])
    models = _load_models(loaded["models"])
    forecast_scenarios = _load_forecast_scenarios(loaded["forecast_scenarios"])
    shortage_index = _load_shortage_index(
        loaded["shortage_index"], config_path.parent
    )
    return Config(
        seed=seed,
        data=data,
        sources=sources,
        pipeline=pipeline,
        models=models,
        forecast_scenarios=forecast_scenarios,
        shortage_index=shortage_index,
    )


def _reject_unknown_keys(
    mapping: dict[Any, Any], allowed: tuple[str, ...], prefix: str
) -> None:
    for key in mapping:
        name = f"{prefix}{key}"
        if key not in allowed:
            raise ConfigError(f"Unknown configuration key: {name}")


def _require_int(value: object, key: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        type_name = type(value).__name__
        raise ConfigError(
            f"Invalid type for configuration key {key}: expected int, got {type_name}"
        )
    return value


def _require_number(value: object, key: str) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        type_name = type(value).__name__
        raise ConfigError(
            f"Invalid type for configuration key {key}: "
            f"expected number, got {type_name}"
        )
    return float(value)


def _require_str(value: object, key: str) -> str:
    if not isinstance(value, str) or not value.strip():
        type_name = type(value).__name__
        raise ConfigError(
            f"Invalid type for configuration key {key}: "
            f"expected non-empty string, got {type_name}"
        )
    return value


def _load_data_paths(value: object, base_dir: Path) -> DataPaths:
    if not isinstance(value, dict):
        type_name = type(value).__name__
        raise ConfigError(
            "Invalid type for configuration key data: "
            f"expected mapping, got {type_name}"
        )
    _reject_unknown_keys(value, REQUIRED_DATA_KEYS, prefix="data.")
    resolved: dict[str, Path] = {}
    for key in REQUIRED_DATA_KEYS:
        field = f"data.{key}"
        if key not in value:
            raise ConfigError(f"Missing required configuration key: {field}")
        resolved[key] = _require_path(value[key], field, base_dir)
    return DataPaths(
        raw=resolved["raw"],
        reference=resolved["reference"],
        processed=resolved["processed"],
        output=resolved["output"],
    )


def _load_sources(value: object, base_dir: Path) -> SourceSettings:
    if not isinstance(value, dict):
        type_name = type(value).__name__
        raise ConfigError(
            "Invalid type for configuration key sources: "
            f"expected mapping, got {type_name}"
        )
    _reject_unknown_keys(value, REQUIRED_SOURCES_KEYS, prefix="sources.")
    for key in REQUIRED_SOURCES_KEYS:
        if key not in value:
            raise ConfigError(f"Missing required configuration key: sources.{key}")
    return SourceSettings(
        eurostat_url=_load_url(value["eurostat"], "sources.eurostat"),
        clssi_url=_load_url(value["clssi"], "sources.clssi"),
        cedefop_dir=_require_path(
            value["cedefop_dir"], "sources.cedefop_dir", base_dir
        ),
    )


def _load_url(value: object, key: str) -> str:
    if not isinstance(value, dict):
        type_name = type(value).__name__
        raise ConfigError(
            f"Invalid type for configuration key {key}: "
            f"expected mapping, got {type_name}"
        )
    _reject_unknown_keys(value, REQUIRED_URL_KEYS, prefix=f"{key}.")
    if "url" not in value:
        raise ConfigError(f"Missing required configuration key: {key}.url")
    return _require_str(value["url"], f"{key}.url")


def _load_pipeline(value: object) -> PipelineSettings:
    if not isinstance(value, dict):
        type_name = type(value).__name__
        raise ConfigError(
            "Invalid type for configuration key pipeline: "
            f"expected mapping, got {type_name}"
        )
    _reject_unknown_keys(value, REQUIRED_PIPELINE_KEYS, prefix="pipeline.")
    for key in REQUIRED_PIPELINE_KEYS:
        if key not in value:
            raise ConfigError(f"Missing required configuration key: pipeline.{key}")
    codes = _load_occupation_codes(value["occupation_codes"])
    expected_total = _load_expected_total(value["expected_total"])
    return PipelineSettings(
        occupation_codes=codes,
        cedefop_country=_require_str(
            value["cedefop_country"], "pipeline.cedefop_country"
        ),
        cedefop_small_persons=_require_int(
            value["cedefop_small_persons"], "pipeline.cedefop_small_persons"
        ),
        cedefop_sum_tolerance_thousands=_require_number(
            value["cedefop_sum_tolerance_thousands"],
            "pipeline.cedefop_sum_tolerance_thousands",
        ),
        eurostat_small_thousands=_require_number(
            value["eurostat_small_thousands"], "pipeline.eurostat_small_thousands"
        ),
        jump_pct=_require_number(value["jump_pct"], "pipeline.jump_pct"),
        http_timeout_seconds=_require_number(
            value["http_timeout_seconds"], "pipeline.http_timeout_seconds"
        ),
        eurostat_updated=_require_str(
            value["eurostat_updated"], "pipeline.eurostat_updated"
        ),
        expected_total=expected_total,
    )


def _load_occupation_codes(value: object) -> tuple[str, ...]:
    if not isinstance(value, list):
        type_name = type(value).__name__
        raise ConfigError(
            "Invalid type for configuration key pipeline.occupation_codes: "
            f"expected list, got {type_name}"
        )
    codes: list[str] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, str | int):
            raise ConfigError(
                "Invalid type for configuration key pipeline.occupation_codes: "
                "expected occupation code strings"
            )
        codes.append(str(item))
    if len(codes) != EXPECTED_OCCUPATION_COUNT:
        raise ConfigError(
            "Invalid configuration key pipeline.occupation_codes: "
            f"expected {EXPECTED_OCCUPATION_COUNT} codes, got {len(codes)}"
        )
    if len(set(codes)) != len(codes):
        raise ConfigError(
            "Invalid configuration key pipeline.occupation_codes: duplicate codes"
        )
    return tuple(codes)


def _load_expected_total(value: object) -> dict[int, float]:
    if not isinstance(value, dict):
        type_name = type(value).__name__
        raise ConfigError(
            "Invalid type for configuration key pipeline.expected_total: "
            f"expected mapping, got {type_name}"
        )
    expected: dict[int, float] = {}
    for year, total in value.items():
        if isinstance(year, bool) or not isinstance(year, int | str):
            raise ConfigError(
                "Invalid type for configuration key pipeline.expected_total: "
                "expected year keys"
            )
        try:
            year_int = int(year)
        except (TypeError, ValueError) as exc:
            raise ConfigError(
                "Invalid type for configuration key pipeline.expected_total: "
                "expected year keys"
            ) from exc
        expected[year_int] = _require_number(
            total, f"pipeline.expected_total.{year_int}"
        )
    if not expected:
        raise ConfigError(
            "Invalid configuration key pipeline.expected_total: expected year values"
        )
    return expected


def _require_path(value: object, key: str, base_dir: Path) -> Path:
    if not isinstance(value, str) or not value.strip():
        type_name = type(value).__name__
        raise ConfigError(
            f"Invalid type for configuration key {key}: "
            f"expected non-empty string, got {type_name}"
        )
    path = Path(value)
    if not path.is_absolute():
        path = (base_dir / path).resolve()
    return path


def _require_mapping(value: object, key: str) -> dict[Any, Any]:
    if not isinstance(value, dict):
        type_name = type(value).__name__
        raise ConfigError(
            f"Invalid type for configuration key {key}: "
            f"expected mapping, got {type_name}"
        )
    return value


def _load_forecast_scenarios(value: object) -> ForecastScenarioSettings:
    mapping = _require_mapping(value, "forecast_scenarios")
    _reject_unknown_keys(mapping, REQUIRED_FORECAST_KEYS, prefix="forecast_scenarios.")
    for key in REQUIRED_FORECAST_KEYS:
        if key not in mapping:
            raise ConfigError(
                f"Missing required configuration key: forecast_scenarios.{key}"
            )
    origin_year = _require_int(
        mapping["origin_year"], "forecast_scenarios.origin_year"
    )
    if origin_year != 2025:
        raise ConfigError(
            "Invalid configuration key forecast_scenarios.origin_year: expected 2025"
        )
    outlook_years = _load_exact_int_list(
        mapping["outlook_years"],
        "forecast_scenarios.outlook_years",
        EXPECTED_OUTLOOK_YEARS,
    )
    scenario_year = _require_int(
        mapping["scenario_year"], "forecast_scenarios.scenario_year"
    )
    if scenario_year != 2035:
        raise ConfigError(
            "Invalid configuration key forecast_scenarios.scenario_year: expected 2035"
        )
    n_draws = _require_int(mapping["n_draws"], "forecast_scenarios.n_draws")
    if n_draws <= 0:
        raise ConfigError(
            "Invalid configuration key forecast_scenarios.n_draws: "
            "expected a positive integer"
        )
    interval_low = _require_number(
        mapping["interval_low"], "forecast_scenarios.interval_low"
    )
    interval_high = _require_number(
        mapping["interval_high"], "forecast_scenarios.interval_high"
    )
    if not 0 < interval_low < interval_high < 1:
        raise ConfigError(
            "Invalid configuration key forecast_scenarios.interval_low: "
            "expected 0 < interval_low < interval_high < 1"
        )
    low_annual_gap = _require_number(
        mapping["low_annual_gap"], "forecast_scenarios.low_annual_gap"
    )
    high_annual_gap = _require_number(
        mapping["high_annual_gap"], "forecast_scenarios.high_annual_gap"
    )
    if low_annual_gap <= 0 or high_annual_gap <= 0:
        raise ConfigError(
            "Invalid configuration key forecast_scenarios.low_annual_gap: "
            "expected positive annual gaps"
        )
    return ForecastScenarioSettings(
        origin_year=origin_year,
        outlook_years=outlook_years,
        scenario_year=scenario_year,
        n_draws=n_draws,
        interval_low=interval_low,
        interval_high=interval_high,
        low_annual_gap=low_annual_gap,
        high_annual_gap=high_annual_gap,
        low_assumption=_require_str(
            mapping["low_assumption"], "forecast_scenarios.low_assumption"
        ),
        high_assumption=_require_str(
            mapping["high_assumption"], "forecast_scenarios.high_assumption"
        ),
    )


def _load_shortage_index(value: object, base_dir: Path) -> ShortageIndexSettings:
    mapping = _require_mapping(value, "shortage_index")
    _reject_unknown_keys(mapping, REQUIRED_SHORTAGE_KEYS, prefix="shortage_index.")
    for key in REQUIRED_SHORTAGE_KEYS:
        if key not in mapping:
            raise ConfigError(
                f"Missing required configuration key: shortage_index.{key}"
            )
    min_components = _require_int(
        mapping["min_components"], "shortage_index.min_components"
    )
    if min_components < 2:
        raise ConfigError(
            "Invalid configuration key shortage_index.min_components: "
            "expected an integer of at least 2"
        )
    n_confidence_runs = _require_int(
        mapping["n_confidence_runs"], "shortage_index.n_confidence_runs"
    )
    if n_confidence_runs <= 0:
        raise ConfigError(
            "Invalid configuration key shortage_index.n_confidence_runs: "
            "expected a positive integer"
        )
    confidence_high = _require_number(
        mapping["confidence_high"], "shortage_index.confidence_high"
    )
    confidence_medium = _require_number(
        mapping["confidence_medium"], "shortage_index.confidence_medium"
    )
    if not 0 < confidence_medium < confidence_high <= 1:
        raise ConfigError(
            "Invalid configuration key shortage_index.confidence_high: "
            "expected 0 < confidence_medium < confidence_high <= 1"
        )
    openings_rel_tolerance = _require_number(
        mapping["openings_rel_tolerance"],
        "shortage_index.openings_rel_tolerance",
    )
    if openings_rel_tolerance <= 0:
        raise ConfigError(
            "Invalid configuration key shortage_index.openings_rel_tolerance: "
            "expected a positive number"
        )
    return ShortageIndexSettings(
        growth_start_year=_require_int(
            mapping["growth_start_year"], "shortage_index.growth_start_year"
        ),
        growth_end_year=_require_int(
            mapping["growth_end_year"], "shortage_index.growth_end_year"
        ),
        replacement_start_year=_require_int(
            mapping["replacement_start_year"],
            "shortage_index.replacement_start_year",
        ),
        replacement_end_year=_require_int(
            mapping["replacement_end_year"], "shortage_index.replacement_end_year"
        ),
        min_components=min_components,
        n_confidence_runs=n_confidence_runs,
        confidence_high=confidence_high,
        confidence_medium=confidence_medium,
        openings_rel_tolerance=openings_rel_tolerance,
        survey_path=_require_path(
            mapping["survey_path"], "shortage_index.survey_path", base_dir
        ),
        education_year=_require_int(
            mapping["education_year"], "shortage_index.education_year"
        ),
    )


def _load_models(value: object) -> ModelSettings:
    if not isinstance(value, dict):
        type_name = type(value).__name__
        raise ConfigError(
            "Invalid type for configuration key models: "
            f"expected mapping, got {type_name}"
        )
    _reject_unknown_keys(value, REQUIRED_MODELS_KEYS, prefix="models.")
    for key in REQUIRED_MODELS_KEYS:
        if key not in value:
            raise ConfigError(f"Missing required configuration key: models.{key}")
    candidates = _load_exact_str_list(
        value["candidates"], "models.candidates", ALLOWED_CANDIDATES
    )
    damped_phi = _require_number(value["damped_phi"], "models.damped_phi")
    if damped_phi <= 0 or damped_phi > 1:
        raise ConfigError(
            "Invalid configuration key models.damped_phi: expected a number in (0, 1]"
        )
    origins = _load_exact_int_list(value["origins"], "models.origins", ALLOWED_ORIGINS)
    horizons = _load_exact_int_list(
        value["horizons"], "models.horizons", ALLOWED_HORIZONS
    )
    selection_horizons = _load_exact_int_list(
        value["selection_horizons"],
        "models.selection_horizons",
        ALLOWED_SELECTION_HORIZONS,
    )
    break_years = _load_exact_int_list(
        value["break_years"], "models.break_years", ALLOWED_BREAK_YEARS
    )
    share_sum_tolerance = _require_number(
        value["share_sum_tolerance"], "models.share_sum_tolerance"
    )
    if share_sum_tolerance <= 0:
        raise ConfigError(
            "Invalid configuration key models.share_sum_tolerance: "
            "expected a positive number"
        )
    mase_guard = _require_str(value["mase_guard"], "models.mase_guard")
    if mase_guard != ALLOWED_MASE_GUARD:
        raise ConfigError(
            "Invalid configuration key models.mase_guard: "
            f"expected {ALLOWED_MASE_GUARD}"
        )
    return ModelSettings(
        candidates=candidates,
        damped_phi=damped_phi,
        origins=origins,
        horizons=horizons,
        selection_horizons=selection_horizons,
        break_years=break_years,
        share_sum_tolerance=share_sum_tolerance,
        mase_guard=mase_guard,
        track_a_chosen=_load_chosen_model(
            value["track_a_chosen"], "models.track_a_chosen", candidates
        ),
        track_b_chosen=_load_chosen_model(
            value["track_b_chosen"], "models.track_b_chosen", candidates
        ),
    )


def _load_exact_str_list(
    value: object, key: str, expected: tuple[str, ...]
) -> tuple[str, ...]:
    if not isinstance(value, list):
        type_name = type(value).__name__
        raise ConfigError(
            f"Invalid type for configuration key {key}: expected list, got {type_name}"
        )
    items: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ConfigError(
                f"Invalid type for configuration key {key}: expected string values"
            )
        items.append(item)
    loaded = tuple(items)
    if loaded != expected:
        raise ConfigError(
            f"Invalid configuration key {key}: expected {list(expected)}"
        )
    return loaded


def _load_exact_int_list(
    value: object, key: str, expected: tuple[int, ...]
) -> tuple[int, ...]:
    if not isinstance(value, list):
        type_name = type(value).__name__
        raise ConfigError(
            f"Invalid type for configuration key {key}: expected list, got {type_name}"
        )
    items: list[int] = []
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int):
            raise ConfigError(
                f"Invalid type for configuration key {key}: expected integer values"
            )
        items.append(item)
    loaded = tuple(items)
    if loaded != expected:
        raise ConfigError(
            f"Invalid configuration key {key}: expected {list(expected)}"
        )
    return loaded


def _load_chosen_model(
    value: object, key: str, candidates: tuple[str, ...]
) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or value not in candidates:
        raise ConfigError(
            f"Invalid configuration key {key}: expected null or one candidate name"
        )
    return value
