"""Tests for the CLI skeleton."""

import pytest
from typer.testing import CliRunner

from lmf.cli import COMMANDS, app

runner = CliRunner()


def test_help_lists_pipeline_commands() -> None:
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    for name in COMMANDS:
        assert name in result.output
        assert "not yet available" in result.output.lower()


@pytest.mark.parametrize("command", COMMANDS)
def test_unimplemented_command_fails(command: str) -> None:
    result = runner.invoke(app, [command])
    assert result.exit_code == 1
    combined = f"{result.output}{result.stderr}"
    assert f"The '{command}' command is not yet available." in combined


def test_unknown_command_points_to_help() -> None:
    result = runner.invoke(app, ["not-a-command"])
    assert result.exit_code == 2
    combined = f"{result.output}{result.stderr}"
    assert "not-a-command" in combined
    assert "--help" in combined
