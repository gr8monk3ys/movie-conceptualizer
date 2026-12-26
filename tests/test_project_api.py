"""The project API from upload to storyboard, over a real database and the real workflow.

API modules are imported inside the fixture, and this file sorts after
test_jobs_admin.py, per the ordering contract in CLAUDE.md.
"""

from __future__ import annotations

from pathlib import Path

import pytest

EXAMPLE_SCRIPT = Path(__file__).parent.parent / "examples" / "sample_screenplay.fountain"


@pytest.fixture
def client(tmp_path):
    from fastapi.testclient import TestClient

    from movie_conceptualizer.api.dependencies import ProjectStore, RealWorkflow
    from movie_conceptualizer.api.main import app
    from movie_conceptualizer.api.routes import generation, projects, scripts
    from movie_conceptualizer.storage import Database

    store = ProjectStore()
    store._db = Database(str(tmp_path / "api.db"))
    workflow = RealWorkflow()
    overrides = {}
    for module in (generation, projects, scripts):
        overrides[module.get_project_store] = lambda: store
        overrides[module.require_auth_if_enabled] = lambda: None
    for module in (generation, scripts):
        overrides[module.get_workflow] = lambda: workflow
    app.dependency_overrides.update(overrides)
    try:
        yield TestClient(app, raise_server_exceptions=False)
    finally:
        for key in overrides:
            app.dependency_overrides.pop(key, None)


@pytest.fixture
def project(client) -> str:
    """A project with the sample screenplay uploaded; returns its URL."""
    created = client.post("/api/v1/projects", json={"title": "Sample"})
    assert created.status_code == 201
    url = f"/api/v1/projects/{created.json()['id']}"
    uploaded = client.post(f"{url}/script", json={"content": EXAMPLE_SCRIPT.read_text()})
    assert uploaded.status_code == 201
    return url


def test_api_information(client) -> None:
    response = client.get("/api/v1")
    assert response.status_code == 200
    assert response.json()["version"] == "1"


def test_read_the_script_back(client, project: str) -> None:
    response = client.get(f"{project}/script")
    assert response.status_code == 200, response.text
    assert response.json()["scene_count"] == 6


@pytest.mark.parametrize("force", [False, True])
def test_parse_again(client, project: str, force: bool) -> None:
    response = client.post(f"{project}/script/parse", json={"force_reparse": force})
    assert response.status_code == 200, response.text
    assert response.json()["scene_count"] == 6


def test_generate_one_step_at_a_time(client, project: str, provider) -> None:
    analysis = client.post(f"{project}/analyze")
    assert analysis.status_code == 200, analysis.text
    assert len(analysis.json()["analyses"]) == 6

    shots = client.post(f"{project}/shots")
    assert shots.status_code == 200, shots.text
    assert shots.json()["total_shots"] == 6

    storyboard = client.post(f"{project}/storyboard")
    assert storyboard.status_code == 200, storyboard.text
    assert len(storyboard.json()["prompts"]) == 6


def test_generate_everything(client, project: str, provider) -> None:
    response = client.post(f"{project}/generate")
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "completed"


@pytest.mark.parametrize("step", ["analyze", "shots", "generate"])
def test_a_missing_key_is_named(client, project: str, monkeypatch, step: str) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("MOVIECON_LLM_PROVIDER", raising=False)

    response = client.post(f"{project}/{step}")

    assert response.status_code == 503
    assert "ANTHROPIC_API_KEY" in response.json()["detail"]


def test_shot_requests_reach_the_designer(client, project: str, provider) -> None:
    response = client.post(f"{project}/shots", json={"style": "film noir", "shots_per_scene": 3})

    assert response.status_code == 200, response.text
    asked = str(provider[-1]["messages"])
    assert "film noir" in asked
    assert "Aim for 3 shots" in asked
