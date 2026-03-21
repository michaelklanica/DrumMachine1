from __future__ import annotations

import threading
from dataclasses import dataclass, replace

from drum_machine.app.transport import Transport
from drum_machine.domain.models import Pattern, Project, StepEvent
from drum_machine.domain.validation import validate_project


@dataclass(frozen=True)
class StepTrigger:
    drum_id: str
    velocity: float
    accent: bool
    probability: float


class Sequencer:
    def __init__(self, project: Project, transport: Transport | None = None) -> None:
        validate_project(project)
        self.project = project
        self.transport = transport or Transport(bpm=project.bpm)
        self.transport.state.current_pattern_id = project.current_pattern_id
        self._lock = threading.RLock()

    def set_current_pattern(self, pattern_id: str) -> None:
        with self._lock:
            if pattern_id not in self.project.patterns:
                raise ValueError(f"unknown pattern '{pattern_id}'")
            self.project.current_pattern_id = pattern_id
            self.transport.state.current_pattern_id = pattern_id
            self.transport.state.current_step_index = 0

    def _pattern(self, pattern_id: str) -> Pattern:
        try:
            return self.project.patterns[pattern_id]
        except KeyError as exc:
            raise ValueError(f"unknown pattern '{pattern_id}'") from exc

    def toggle_step(self, pattern_id: str, drum_id: str, step_index: int) -> None:
        with self._lock:
            step = self._get_step(pattern_id, drum_id, step_index)
            step.active = not step.active

    def set_step_velocity(self, pattern_id: str, drum_id: str, step_index: int, velocity: float) -> None:
        if not 0.0 <= velocity <= 1.0:
            raise ValueError("velocity must be in range 0.0..1.0")
        with self._lock:
            step = self._get_step(pattern_id, drum_id, step_index)
            step.velocity = velocity

    def toggle_step_accent(self, pattern_id: str, drum_id: str, step_index: int) -> None:
        with self._lock:
            step = self._get_step(pattern_id, drum_id, step_index)
            step.accent = not step.accent

    def mute_track(self, pattern_id: str, drum_id: str, muted: bool) -> None:
        with self._lock:
            pattern = self._pattern(pattern_id)
            pattern.tracks[drum_id].muted = muted

    def set_pattern_length(self, pattern_id: str, new_length: int) -> None:
        if not 1 <= new_length <= 64:
            raise ValueError("pattern length must be between 1 and 64")
        with self._lock:
            pattern = self._pattern(pattern_id)
            old_length = pattern.length
            for track in pattern.tracks.values():
                if new_length > old_length:
                    track.steps.extend(StepEvent() for _ in range(new_length - old_length))
                elif new_length < old_length:
                    track.steps = track.steps[:new_length]
            pattern.length = new_length
            if (
                self.transport.state.current_pattern_id == pattern_id
                and self.transport.state.current_step_index >= new_length
            ):
                self.transport.state.current_step_index = max(0, new_length - 1)

    def _get_step(self, pattern_id: str, drum_id: str, step_index: int) -> StepEvent:
        pattern = self._pattern(pattern_id)
        if not 0 <= step_index < pattern.length:
            raise IndexError("step_index out of range")
        return pattern.tracks[drum_id].steps[step_index]

    def get_step_events(self, pattern_id: str, step_index: int) -> list[StepTrigger]:
        with self._lock:
            pattern = self._pattern(pattern_id)
            if not 0 <= step_index < pattern.length:
                return []

            triggers: list[StepTrigger] = []
            for drum_id, track in pattern.tracks.items():
                if track.muted:
                    continue
                step = track.steps[step_index]
                if step.active:
                    snapshot = replace(step)
                    triggers.append(
                        StepTrigger(
                            drum_id=drum_id,
                            velocity=snapshot.velocity,
                            accent=snapshot.accent,
                            probability=snapshot.probability,
                        )
                    )
            return triggers

    def set_step_probability(self, pattern_id: str, drum_id: str, step_index: int, probability: float) -> None:
        if not 0.0 <= probability <= 1.0:
            raise ValueError("probability must be in range 0.0..1.0")
        with self._lock:
            step = self._get_step(pattern_id, drum_id, step_index)
            step.probability = probability

    def get_current_step_events(self) -> list[StepTrigger]:
        with self._lock:
            pattern_id = self.transport.state.current_pattern_id
            step_index = self.transport.state.current_step_index
            return self.get_step_events(pattern_id, step_index)

    def get_transport_position(self) -> tuple[str, int]:
        with self._lock:
            return self.transport.state.current_pattern_id, self.transport.state.current_step_index

    def reset_playback_position(self) -> None:
        with self._lock:
            self.transport.state.current_step_index = 0
            self.transport.state.chain_index = 0
            self.transport.state.chain_repeat_index = 0
            chain = self.project.chain.entries
            if chain:
                self.set_current_pattern(chain[0].pattern_id)

    def advance_step(self) -> tuple[str, int]:
        with self._lock:
            chain = self.project.chain.entries
            if not chain:
                raise ValueError("chain must contain at least one entry")

            current_pattern = self.project.patterns[self.transport.state.current_pattern_id]
            next_step = self.transport.state.current_step_index + 1
            if next_step < current_pattern.length:
                self.transport.state.current_step_index = next_step
                return self.transport.state.current_pattern_id, next_step

            self.transport.state.current_step_index = 0
            chain_entry = chain[self.transport.state.chain_index]
            if self.transport.state.chain_repeat_index + 1 < chain_entry.repeats:
                self.transport.state.chain_repeat_index += 1
                return self.transport.state.current_pattern_id, 0

            self.transport.state.chain_repeat_index = 0
            self.transport.state.chain_index = (self.transport.state.chain_index + 1) % len(chain)
            next_pattern_id = chain[self.transport.state.chain_index].pattern_id
            self.set_current_pattern(next_pattern_id)
            return next_pattern_id, 0

    def get_next_step_time(self, now_seconds: float) -> float:
        return now_seconds + self.transport.step_duration_seconds
