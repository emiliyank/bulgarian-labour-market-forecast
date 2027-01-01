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
    "models",
    "forecast_scenarios",
    "shortage_index",
)
REQUIRED_DATA_KEYS = ("raw", "reference", "processed", "output")
PLACEHOLDER_KEYS = ("models", "forecast_scenarios", "shortage_index")


class ConfigError(Exception):
    """Raised when configuration cannot be loaded."""


@dataclass(frozen=True, slots=True)
class DataPaths:
    raw: Path
    reference: Path
    processed: Path
    output: Path


@dataclass(frozen=True, slots=True)
class Config:
    seed: int
    data: DataPaths
    models: dict[str, object] | None
    forecast_scenarios: dict[str, object] | None
    shortage_index: dict[str, object] | None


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
    placeholders = {
        key: _load_placeholder(loaded[key], key) for key in PLACEHOLDER_KEYS
    }
    return Config(
        seed=seed,
        data=data,
        models=placeholders["models"],
        forecast_scenarios=placeholders["forecast_scenarios"],
        shortage_index=placeholders["shortage_index"],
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


def _load_placeholder(value: object, key: str) -> dict[str, object] | None:
    if value is None:
        return None
    if isinstance(value, dict):
        return value
    type_name = type(value).__name__
    raise ConfigError(
        f"Invalid type for configuration key {key}: "
        f"expected mapping or null, got {type_name}"
    )
