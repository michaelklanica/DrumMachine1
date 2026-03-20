from pathlib import Path

from drum_machine.domain.models import Pattern, PatternChain, Project
from drum_machine.io.project_store import load_project, save_project


def test_json_save_load_roundtrip(tmp_path: Path) -> None:
    project = Project(
        name="Roundtrip",
        patterns=[Pattern(id="A1", length_steps=16)],
        chain=PatternChain(order=["A1"]),
    )
    output = tmp_path / "roundtrip.json"

    save_project(project, output)
    loaded = load_project(output)

    assert loaded == project
