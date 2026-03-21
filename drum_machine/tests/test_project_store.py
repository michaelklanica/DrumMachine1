from pathlib import Path

from drum_machine.domain.defaults import default_project
from drum_machine.io.project_store import load_project, save_project


def test_json_save_load_roundtrip(tmp_path: Path) -> None:
    project = default_project("Roundtrip")
    output = tmp_path / "roundtrip.json"

    save_project(project, output)
    loaded = load_project(output)

    assert loaded == project
