"""What the agents really send to the model providers, and what they do with the reply.

The `provider` fixture (tests/conftest.py) stands in for the provider, so the
real LangChain clients build the requests and parse the answers.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from movie_conceptualizer.cli import app

EXAMPLE_SCRIPT = Path(__file__).parent.parent / "examples" / "sample_screenplay.fountain"

runner = CliRunner()


def test_pipeline_command_runs_end_to_end(provider: list[dict[str, Any]], tmp_path: Path) -> None:
    result = runner.invoke(app, ["pipeline", str(EXAMPLE_SCRIPT), "-o", str(tmp_path)])

    assert result.exit_code == 0, result.output
    assert len(json.loads((tmp_path / "analysis.json").read_text())) == 6
    assert len(json.loads((tmp_path / "shots.json").read_text())) == 6
    assert len(json.loads((tmp_path / "storyboard.json").read_text())) == 6


def test_requests_leave_out_what_current_models_reject(
    provider: list[dict[str, Any]], tmp_path: Path
) -> None:
    result = runner.invoke(app, ["analyze", str(EXAMPLE_SCRIPT)])

    assert result.exit_code == 0, result.output
    for body in provider:
        assert body["model"] == "claude-sonnet-5-6"
        assert "temperature" not in body
        assert "tool_choice" not in body


def test_temperature_is_sent_when_asked_for(provider: list[dict[str, Any]]) -> None:
    from movie_conceptualizer.agents import ScriptAnalyzerAgent
    from movie_conceptualizer.parsers import load_script

    agent = ScriptAnalyzerAgent(model_name="claude-sonnet-4-6", temperature=0.2)
    agent.analyze_scene(load_script(str(EXAMPLE_SCRIPT)).scenes[0])

    assert provider[0]["temperature"] == 0.2


@pytest.mark.parametrize("command", ["analyze", "shots", "storyboard", "pipeline"])
def test_commands_follow_the_provider_setting(
    provider: list[dict[str, Any]],
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    command: str,
) -> None:
    monkeypatch.setenv("MOVIECON_LLM_PROVIDER", "openai")

    result = runner.invoke(app, [command, str(EXAMPLE_SCRIPT), "-o", str(tmp_path / "out")])

    assert result.exit_code == 0, result.output
    assert {body["model"] for body in provider} == {"gpt-6-luna"}


def test_commands_follow_the_model_setting(
    provider: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MOVIECON_LLM_MODEL", "claude-opus-5-6")

    result = runner.invoke(app, ["analyze", str(EXAMPLE_SCRIPT)])

    assert result.exit_code == 0, result.output
    assert {body["model"] for body in provider} == {"claude-opus-5-6"}


@pytest.mark.parametrize("command", ["analyze", "shots", "storyboard", "pipeline"])
def test_a_missing_key_is_reported_and_fails(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, command: str
) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("MOVIECON_LLM_PROVIDER", raising=False)

    result = runner.invoke(app, [command, str(EXAMPLE_SCRIPT), "-o", str(tmp_path / "out")])

    assert result.exit_code == 1
    assert isinstance(result.exception, SystemExit)
    assert "ANTHROPIC_API_KEY" in result.output
    assert "Complete" not in result.output
