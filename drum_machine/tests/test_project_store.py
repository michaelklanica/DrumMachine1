from pathlib import Path
import json

import pytest

from drum_machine.app.controller import SequencerController
from drum_machine.domain.defaults import default_project
from drum_machine.io.project_store import load_project, save_project


def test_json_save_load_roundtrip(tmp_path: Path) -> None:
    project = default_project("Roundtrip")
    output = tmp_path / "roundtrip.json"

    save_project(project, output)
    loaded = load_project(output)

    assert loaded == project


def test_malformed_json_raises_clean_error(tmp_path: Path) -> None:
    bad = tmp_path / "bad.json"
    bad.write_text("{not valid json", encoding="utf-8")

    with pytest.raises(Exception):
        load_project(bad)


def test_failed_load_does_not_overwrite_controller_state(tmp_path: Path) -> None:
    controller = SequencerController.create_default(with_audio=False)
    original_name = controller.project.name
    original_pattern_ids = set(controller.project.patterns.keys())

    missing = tmp_path / "missing.json"
    with pytest.raises(Exception):
        controller.load_project(str(missing))

    assert controller.project.name == original_name
    assert set(controller.project.patterns.keys()) == original_pattern_ids


def test_v1_projects_migrate_probability_and_groove_defaults(tmp_path: Path) -> None:
    project = default_project("Legacy")
    legacy = json.loads(json.dumps(project, default=lambda o: o.__dict__))
    legacy["version"] = 1
    legacy.pop("groove", None)
    for pattern in legacy["patterns"].values():
        for track in pattern["tracks"].values():
            for step in track["steps"]:
                step.pop("probability", None)

    path = tmp_path / "legacy.json"
    path.write_text(json.dumps(legacy), encoding="utf-8")
    loaded = load_project(path)

    first = loaded.patterns[loaded.current_pattern_id].tracks["kick"].steps[0]
    assert loaded.version == 2
    assert first.probability == 1.0
    assert loaded.groove.swing == 0.0
    assert loaded.groove.timing_humanize == 0.0
    assert loaded.groove.velocity_humanize == 0.0
