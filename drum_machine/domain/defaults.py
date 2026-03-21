from __future__ import annotations

from drum_machine.domain.models import (
    ChainEntry,
    GrooveSettings,
    Kit,
    Pattern,
    PatternChain,
    Project,
    StepEvent,
    TrackPattern,
)

SUPPORTED_DRUM_IDS = ["kick", "snare", "clap", "closed_hat", "open_hat", "cymbal", "tom"]


def default_kit() -> Kit:
    return Kit()


def default_empty_pattern(pattern_id: str = "A1", name: str = "Pattern A1", length: int = 16) -> Pattern:
    if not 1 <= length <= 64:
        raise ValueError("pattern length must be between 1 and 64")
    tracks: dict[str, TrackPattern] = {}
    for drum_id in SUPPORTED_DRUM_IDS:
        tracks[drum_id] = TrackPattern(drum_id=drum_id, steps=[StepEvent() for _ in range(length)])
    return Pattern(pattern_id=pattern_id, name=name, length=length, tracks=tracks)


def default_project(name: str = "New Project") -> Project:
    pattern = default_empty_pattern()
    return Project(
        version=2,
        name=name,
        bpm=120.0,
        current_pattern_id=pattern.pattern_id,
        patterns={pattern.pattern_id: pattern},
        chain=PatternChain(entries=[ChainEntry(pattern_id=pattern.pattern_id)]),
        kit=default_kit(),
        groove=GrooveSettings(),
    )
