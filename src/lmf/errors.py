"""Stop-and-report errors for the data pipeline."""

from __future__ import annotations


class PipelineError(Exception):
    """Raised when a required file, column, or setting is missing or invalid."""
