from __future__ import annotations

from drum_machine.domain.defaults import SUPPORTED_DRUM_IDS
from drum_machine.domain.models import Pattern, Project


class ValidationError(ValueError):
    """Raised when project validation fails."""



def validate_pattern(pattern: Pattern) -> None:
    if not 1 <= pattern.length <= 64:
        raise ValidationError("pattern length must be between 1 and 64")

    if set(pattern.tracks.keys()) != set(SUPPORTED_DRUM_IDS):
        raise ValidationError("pattern track count/ids must match supported drums")

    for drum_id in SUPPORTED_DRUM_IDS:
        track = pattern.tracks[drum_id]
        if len(track.steps) != pattern.length:
            raise ValidationError(f"track '{drum_id}' must contain exactly {pattern.length} steps")
        for step in track.steps:
            if not 0.0 <= step.velocity <= 1.0:
                raise ValidationError("velocity must be in range 0.0..1.0")
            if not 0.0 <= step.probability <= 1.0:
                raise ValidationError("probability must be in range 0.0..1.0")



def validate_project(project: Project) -> None:
    if project.version is None:
        raise ValidationError("version is required")
    if project.bpm <= 0:
        raise ValidationError("bpm must be > 0")
    if project.current_pattern_id not in project.patterns:
        raise ValidationError("current_pattern_id must reference an existing pattern")

    for pattern in project.patterns.values():
        validate_pattern(pattern)

    for entry in project.chain.entries:
        if entry.pattern_id not in project.patterns:
            raise ValidationError(f"chain references missing pattern '{entry.pattern_id}'")
        if entry.repeats < 1:
            raise ValidationError("chain repeats must be >= 1")

    if not 0.0 <= project.groove.swing <= 0.5:
        raise ValidationError("project swing must be in range 0.0..0.5")
    if not 0.0 <= project.groove.timing_humanize <= 1.0:
        raise ValidationError("project timing_humanize must be in range 0.0..1.0")
    if not 0.0 <= project.groove.velocity_humanize <= 1.0:
        raise ValidationError("project velocity_humanize must be in range 0.0..1.0")
