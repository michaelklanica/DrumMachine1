from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import Any

from drum_machine.domain.models import (
    ChainEntry,
    ClapParams,
    ClosedHatParams,
    CymbalParams,
    KickParams,
    Kit,
    OpenHatParams,
    Pattern,
    PatternChain,
    Project,
    SnareParams,
    StepEvent,
    TomParams,
    TrackPattern,
)
from drum_machine.domain.validation import validate_project

CURRENT_PROJECT_VERSION = 1


def _migrate_to_current(data: dict[str, Any]) -> dict[str, Any]:
    version = data.get("version")
    if version is None:
        raise ValueError("project JSON must include a version")
    if version > CURRENT_PROJECT_VERSION:
        raise ValueError(f"unsupported project version: {version}")

    migrated = dict(data)
    while migrated["version"] < CURRENT_PROJECT_VERSION:
        # Placeholder for future migration handlers.
        migrated["version"] += 1
    return migrated


def _project_to_dict(project: Project) -> dict[str, Any]:
    return asdict(project)


def _project_from_dict(data: dict[str, Any]) -> Project:
    patterns: dict[str, Pattern] = {}
    for pattern_id, p in data["patterns"].items():
        tracks: dict[str, TrackPattern] = {}
        for drum_id, t in p["tracks"].items():
            steps = [StepEvent(**s) for s in t["steps"]]
            tracks[drum_id] = TrackPattern(drum_id=t["drum_id"], steps=steps, muted=t.get("muted", False))
        patterns[pattern_id] = Pattern(
            pattern_id=p["pattern_id"],
            name=p["name"],
            length=p["length"],
            tracks=tracks,
        )

    kit_data = data["kit"]
    kit = Kit(
        kick=KickParams(**kit_data["kick"]),
        snare=SnareParams(**kit_data["snare"]),
        clap=ClapParams(**kit_data["clap"]),
        closed_hat=ClosedHatParams(**kit_data["closed_hat"]),
        open_hat=OpenHatParams(**kit_data["open_hat"]),
        cymbal=CymbalParams(**kit_data["cymbal"]),
        tom=TomParams(**kit_data["tom"]),
    )

    project = Project(
        version=data["version"],
        name=data["name"],
        bpm=data["bpm"],
        current_pattern_id=data["current_pattern_id"],
        patterns=patterns,
        chain=PatternChain(entries=[ChainEntry(**entry) for entry in data["chain"]["entries"]]),
        kit=kit,
    )
    validate_project(project)
    return project


def save_project(project: Project, path: str | Path) -> Path:
    validate_project(project)
    output_path = Path(path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(_project_to_dict(project), indent=2, sort_keys=True), encoding="utf-8")
    return output_path


def load_project(path: str | Path) -> Project:
    input_path = Path(path)
    raw_data = json.loads(input_path.read_text(encoding="utf-8"))
    migrated = _migrate_to_current(raw_data)
    return _project_from_dict(migrated)
