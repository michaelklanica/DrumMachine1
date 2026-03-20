from __future__ import annotations

import json
from pathlib import Path

from drum_machine.domain.models import Project


def save_project(project: Project, path: str | Path) -> Path:
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(project.model_payload(), indent=2), encoding="utf-8")
    return output_path


def load_project(path: str | Path) -> Project:
    input_path = Path(path)
    data = json.loads(input_path.read_text(encoding="utf-8"))
    return Project.model_validate(data)
