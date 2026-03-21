from __future__ import annotations

from drum_machine.audio.scheduler import ScheduledEvent
from drum_machine.audio.synths.clap import ClapVoice
from drum_machine.audio.synths.cymbal import CymbalVoice
from drum_machine.audio.synths.hats import ClosedHatVoice, OpenHatVoice
from drum_machine.audio.synths.kick import KickVoice
from drum_machine.audio.synths.snare import SnareVoice
from drum_machine.audio.synths.tom import TomVoice
from drum_machine.audio.voice_base import Voice
from drum_machine.domain.models import Project


def create_voice(event: ScheduledEvent, project: Project, sample_rate: int) -> Voice | None:
    if event.drum_id == "kick":
        return KickVoice(
            project.kit.kick, velocity=event.velocity, accent=event.accent, sample_rate=sample_rate
        )
    if event.drum_id == "snare":
        return SnareVoice(
            project.kit.snare, velocity=event.velocity, accent=event.accent, sample_rate=sample_rate
        )
    if event.drum_id == "clap":
        return ClapVoice(
            project.kit.clap, velocity=event.velocity, accent=event.accent, sample_rate=sample_rate
        )
    if event.drum_id == "closed_hat":
        return ClosedHatVoice(
            project.kit.closed_hat,
            velocity=event.velocity,
            accent=event.accent,
            sample_rate=sample_rate,
        )
    if event.drum_id == "open_hat":
        return OpenHatVoice(
            project.kit.open_hat,
            velocity=event.velocity,
            accent=event.accent,
            sample_rate=sample_rate,
        )
    if event.drum_id == "cymbal":
        return CymbalVoice(
            project.kit.cymbal,
            velocity=event.velocity,
            accent=event.accent,
            sample_rate=sample_rate,
        )
    if event.drum_id == "tom":
        return TomVoice(
            project.kit.tom, velocity=event.velocity, accent=event.accent, sample_rate=sample_rate
        )
    return None
