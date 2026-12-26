"""The pre-vis scripts, run on what the CLI and the API really write."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).parent.parent / "scripts"

CLI_FRAME = {
    "shot_id": "1A",
    "scene_number": 1,
    "image_prompt": "A dim room, wide shot.",
    "composition_description": "Centered.",
    "negative_prompt": "text",
}
API_FRAME = {
    "shot_number": "1A",
    "scene_number": 1,
    "prompt": "A dim room, wide shot.",
    "composition_notes": "Centered.",
    "negative_prompt": "text",
}


def _run(script: str, *args: str | Path) -> str:
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / script), *map(str, args)],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    return done.stdout


@pytest.mark.parametrize(
    "storyboard",
    [
        pytest.param([CLI_FRAME], id="moviecon-pipeline"),
        pytest.param({"frames": [CLI_FRAME]}, id="moviecon-storyboard"),
        pytest.param({"format": "json", "data": {"frames": [API_FRAME]}}, id="api-export"),
    ],
)
def test_prompt_pack_to_dry_run(tmp_path: Path, storyboard: object) -> None:
    source = tmp_path / "storyboard.json"
    source.write_text(json.dumps(storyboard))
    pack = tmp_path / "prompts.json"
    _run(
        "build_previs_prompt_pack.py",
        *("--storyboard", source, "--out-json", pack, "--out-csv", tmp_path / "prompts.csv"),
    )

    (item,) = json.loads(pack.read_text())["items"]
    assert item["shot_number"] == "1A"
    assert item["prompt"] == "A dim room, wide shot."
    assert item["composition_notes"] == "Centered."

    out = _run(
        "generate_previs_images.py",
        *("--prompts", pack, "--manifest", tmp_path / "new" / "manifest.json", "--dry-run"),
    )
    assert "A dim room" in out
    assert (tmp_path / "new" / "manifest.json").exists()
