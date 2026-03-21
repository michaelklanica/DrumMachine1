from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from drum_machine.app.sequencer import Sequencer
from drum_machine.audio.scheduler import StepScheduler, TriggerEvent
from drum_machine.domain.defaults import SUPPORTED_DRUM_IDS, default_empty_pattern, default_project
from drum_machine.domain.kit_params import (
    DRUM_LABELS,
    clamp_param_value,
    get_drum_params,
    get_param_value,
    param_specs_for_drum,
    reset_drum_params,
    reset_param_value,
    set_param_value,
)
from drum_machine.domain.models import Kit, Pattern, Project, StepEvent


TRACK_ORDER = tuple(SUPPORTED_DRUM_IDS)


@dataclass(frozen=True)
class TransportSnapshot:
    project_name: str
    bpm: float
    is_playing: bool
    pattern_id: str
    pattern_name: str
    pattern_length: int
    current_step_index: int


class SequencerController:
    def __init__(
        self,
        project: Project,
        scheduler: StepScheduler,
        on_start_audio: Callable[[], None] | None = None,
        on_stop_audio: Callable[[], None] | None = None,
    ) -> None:
        self.project = project
        self.sequencer = scheduler.sequencer
        self.scheduler = scheduler
        self._on_start_audio = on_start_audio
        self._on_stop_audio = on_stop_audio

    @classmethod
    def create_default(cls, with_audio: bool = True) -> SequencerController:
        project = default_project("Phase 6 Textual Sequencer")
        pattern_b = default_empty_pattern(pattern_id="B1", name="Pattern B1", length=32)
        project.patterns[pattern_b.pattern_id] = pattern_b
        project.patterns[project.current_pattern_id].tracks["kick"].steps[0].active = True
        project.patterns[project.current_pattern_id].tracks["snare"].steps[4].active = True

        sequencer = Sequencer(project)

        if with_audio:
            from drum_machine.audio.engine import AudioEngine

            engine = AudioEngine(project)
            scheduler = StepScheduler(sequencer, event_sink=engine.enqueue_event)
            return cls(
                project=project,
                scheduler=scheduler,
                on_start_audio=engine.start,
                on_stop_audio=lambda: (scheduler.stop(), engine.stop()),
            )

        scheduler = StepScheduler(sequencer, event_sink=lambda _: None)
        return cls(project=project, scheduler=scheduler)

    def shutdown(self) -> None:
        if self._on_stop_audio:
            self._on_stop_audio()
            return
        self.scheduler.stop()

    def transport_snapshot(self) -> TransportSnapshot:
        state = self.sequencer.transport.state
        pattern = self.current_pattern
        return TransportSnapshot(
            project_name=self.project.name,
            bpm=state.bpm,
            is_playing=state.is_playing,
            pattern_id=pattern.pattern_id,
            pattern_name=pattern.name,
            pattern_length=pattern.length,
            current_step_index=state.current_step_index,
        )

    @property
    def current_pattern(self) -> Pattern:
        return self.project.patterns[self.project.current_pattern_id]

    def get_step(self, drum_id: str, step_index: int) -> StepEvent:
        return self.current_pattern.tracks[drum_id].steps[step_index]

    def toggle_step(self, drum_id: str, step_index: int) -> None:
        self.sequencer.toggle_step(self.project.current_pattern_id, drum_id, step_index)

    def toggle_accent(self, drum_id: str, step_index: int) -> None:
        self.sequencer.toggle_step_accent(self.project.current_pattern_id, drum_id, step_index)

    def adjust_velocity(self, drum_id: str, step_index: int, delta: float) -> None:
        step = self.get_step(drum_id, step_index)
        next_velocity = min(1.0, max(0.0, step.velocity + delta))
        self.sequencer.set_step_velocity(self.project.current_pattern_id, drum_id, step_index, next_velocity)

    def toggle_track_mute(self, drum_id: str) -> None:
        track = self.current_pattern.tracks[drum_id]
        self.sequencer.mute_track(self.project.current_pattern_id, drum_id, not track.muted)

    def get_current_kit(self) -> Kit:
        return self.project.kit

    def get_drum_labels(self) -> dict[str, str]:
        return DRUM_LABELS

    def get_selected_drum_params(self, drum_id: str) -> list[tuple[str, str, float]]:
        return [
            (spec.field_name, spec.label, get_param_value(self.project.kit, drum_id, spec.field_name))
            for spec in param_specs_for_drum(drum_id)
        ]

    def set_drum_param(self, drum_id: str, param_name: str, value: float) -> float:
        return set_param_value(self.project.kit, drum_id, param_name, value)

    def adjust_drum_param(self, drum_id: str, param_name: str, delta: float) -> float:
        current = get_param_value(self.project.kit, drum_id, param_name)
        next_value = clamp_param_value(drum_id, param_name, current + delta)
        return self.set_drum_param(drum_id, param_name, next_value)

    def reset_drum_param(self, drum_id: str, param_name: str) -> float:
        return reset_param_value(self.project.kit, drum_id, param_name)

    def reset_drum_to_defaults(self, drum_id: str) -> None:
        reset_drum_params(self.project.kit, drum_id)

    def get_drum_param_object(self, drum_id: str) -> object:
        return get_drum_params(self.project.kit, drum_id)


    def preview_drum(self, drum_id: str, velocity: float = 1.0, accent: bool = False) -> None:
        if drum_id not in TRACK_ORDER:
            raise KeyError(f"unsupported drum id: {drum_id}")
        if self._on_start_audio:
            self._on_start_audio()
        self.scheduler.event_sink(
            TriggerEvent(time=0.0, drum_id=drum_id, velocity=velocity, accent=accent)
        )

    def play_stop_toggle(self) -> None:
        if self.sequencer.transport.state.is_playing:
            if self._on_stop_audio:
                self._on_stop_audio()
            else:
                self.scheduler.stop()
            return
        if self._on_start_audio:
            self._on_start_audio()
        self.scheduler.start()

    def _switch_pattern(self, direction: int) -> None:
        pattern_ids = list(self.project.patterns.keys())
        current_idx = pattern_ids.index(self.project.current_pattern_id)
        next_idx = (current_idx + direction) % len(pattern_ids)
        self.sequencer.set_current_pattern(pattern_ids[next_idx])

    def next_pattern(self) -> None:
        self._switch_pattern(1)

    def previous_pattern(self) -> None:
        self._switch_pattern(-1)
