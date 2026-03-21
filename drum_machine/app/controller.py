from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
import threading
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
from drum_machine.domain.models import ChainEntry, Kit, Pattern, Project, StepEvent
from drum_machine.domain.validation import validate_project
from drum_machine.io.project_store import load_project, save_project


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
    groove: GrooveSnapshot
    chain_entries: tuple[ChainEntry, ...]


@dataclass(frozen=True)
class ProjectSummary:
    name: str
    path: str | None
    dirty: bool
    pattern_count: int
    chain_entry_count: int


@dataclass(frozen=True)
class GrooveSnapshot:
    swing: float
    timing_humanize: float
    velocity_humanize: float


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
        self._current_project_path: str | None = None
        self._dirty = False
        self._lock = threading.RLock()
        self._engine: object | None = None

    @classmethod
    def create_default(cls, with_audio: bool = True) -> SequencerController:
        project = default_project("Phase 8 Workflow Demo")
        pattern_b = default_empty_pattern(pattern_id="B1", name="Pattern B1", length=32)
        project.patterns[pattern_b.pattern_id] = pattern_b
        project.patterns[project.current_pattern_id].tracks["kick"].steps[0].active = True
        project.patterns[project.current_pattern_id].tracks["snare"].steps[4].active = True

        sequencer = Sequencer(project)

        if with_audio:
            from drum_machine.audio.engine import AudioEngine

            engine = AudioEngine(project)
            scheduler = StepScheduler(sequencer, event_sink=engine.enqueue_event)
            controller = cls(
                project=project,
                scheduler=scheduler,
                on_start_audio=engine.start,
                on_stop_audio=lambda: (scheduler.stop(), engine.stop(), engine.reset()),
            )
            controller._engine = engine
            return controller

        scheduler = StepScheduler(sequencer, event_sink=lambda _: None)
        return cls(project=project, scheduler=scheduler)

    def shutdown(self) -> None:
        if self._on_stop_audio:
            self._on_stop_audio()
            return
        self.scheduler.stop()

    def _stop_transport_for_state_change(self) -> None:
        if self.sequencer.transport.state.is_playing:
            if self._on_stop_audio:
                self._on_stop_audio()
            else:
                self.scheduler.stop()

    def _rebind_project(self, project: Project) -> None:
        with self._lock:
            validate_project(project)
            self.project = project
            sequencer = Sequencer(project)
            self.scheduler.set_project(sequencer)
            self.sequencer = sequencer
            if self._engine is not None:
                self._engine.project = project
                self._engine.reset()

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
            groove=self.get_groove_settings(),
            chain_entries=tuple(self.project.chain.entries),
        )

    def get_project_summary(self) -> ProjectSummary:
        return ProjectSummary(
            name=self.project.name,
            path=self._current_project_path,
            dirty=self._dirty,
            pattern_count=len(self.project.patterns),
            chain_entry_count=len(self.project.chain.entries),
        )

    def mark_dirty(self) -> None:
        self._dirty = True

    def clear_dirty(self) -> None:
        self._dirty = False

    def get_current_project_path(self) -> str | None:
        return self._current_project_path

    @property
    def current_pattern(self) -> Pattern:
        return self.project.patterns[self.project.current_pattern_id]

    def get_step(self, drum_id: str, step_index: int) -> StepEvent:
        return self.current_pattern.tracks[drum_id].steps[step_index]

    def toggle_step(self, drum_id: str, step_index: int) -> None:
        self.sequencer.toggle_step(self.project.current_pattern_id, drum_id, step_index)
        self.mark_dirty()

    def toggle_accent(self, drum_id: str, step_index: int) -> None:
        self.sequencer.toggle_step_accent(self.project.current_pattern_id, drum_id, step_index)
        self.mark_dirty()

    def adjust_velocity(self, drum_id: str, step_index: int, delta: float) -> None:
        step = self.get_step(drum_id, step_index)
        next_velocity = min(1.0, max(0.0, step.velocity + delta))
        self.sequencer.set_step_velocity(self.project.current_pattern_id, drum_id, step_index, next_velocity)
        self.mark_dirty()

    def toggle_track_mute(self, drum_id: str) -> None:
        track = self.current_pattern.tracks[drum_id]
        self.sequencer.mute_track(self.project.current_pattern_id, drum_id, not track.muted)
        self.mark_dirty()

    def set_step_probability(self, drum_id: str, step_index: int, probability: float) -> None:
        clamped = min(1.0, max(0.0, probability))
        self.sequencer.set_step_probability(self.project.current_pattern_id, drum_id, step_index, clamped)
        self.mark_dirty()

    def adjust_step_probability(self, drum_id: str, step_index: int, delta: float) -> None:
        current = self.get_step(drum_id, step_index).probability
        self.set_step_probability(drum_id, step_index, current + delta)

    def set_swing(self, value: float) -> float:
        self.project.groove.swing = min(0.5, max(0.0, value))
        self.mark_dirty()
        return self.project.groove.swing

    def set_timing_humanize(self, value: float) -> float:
        self.project.groove.timing_humanize = min(1.0, max(0.0, value))
        self.mark_dirty()
        return self.project.groove.timing_humanize

    def set_velocity_humanize(self, value: float) -> float:
        self.project.groove.velocity_humanize = min(1.0, max(0.0, value))
        self.mark_dirty()
        return self.project.groove.velocity_humanize

    def get_groove_settings(self) -> GrooveSnapshot:
        return GrooveSnapshot(
            swing=self.project.groove.swing,
            timing_humanize=self.project.groove.timing_humanize,
            velocity_humanize=self.project.groove.velocity_humanize,
        )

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
        result = set_param_value(self.project.kit, drum_id, param_name, value)
        self.mark_dirty()
        return result

    def adjust_drum_param(self, drum_id: str, param_name: str, delta: float) -> float:
        current = get_param_value(self.project.kit, drum_id, param_name)
        next_value = clamp_param_value(drum_id, param_name, current + delta)
        return self.set_drum_param(drum_id, param_name, next_value)

    def reset_drum_param(self, drum_id: str, param_name: str) -> float:
        result = reset_param_value(self.project.kit, drum_id, param_name)
        self.mark_dirty()
        return result

    def reset_drum_to_defaults(self, drum_id: str) -> None:
        reset_drum_params(self.project.kit, drum_id)
        self.mark_dirty()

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

    def new_project(self, name: str | None = None) -> None:
        self._stop_transport_for_state_change()
        next_project = default_project(name or "New Project")
        self._rebind_project(next_project)
        self._current_project_path = None
        self.clear_dirty()

    def save_project(self, path: str) -> str:
        output = save_project(self.project, Path(path))
        self._current_project_path = str(output)
        self.clear_dirty()
        return self._current_project_path

    def load_project(self, path: str) -> None:
        self._stop_transport_for_state_change()
        loaded = load_project(Path(path))
        self._rebind_project(loaded)
        self._current_project_path = str(Path(path))
        self.clear_dirty()

    def list_patterns(self) -> list[Pattern]:
        return list(self.project.patterns.values())

    def _next_pattern_number(self) -> int:
        max_value = 0
        for pattern_id in self.project.patterns:
            if pattern_id.startswith("P") and pattern_id[1:].isdigit():
                max_value = max(max_value, int(pattern_id[1:]))
        return max_value + 1

    def _make_pattern_id(self) -> str:
        candidate = f"P{self._next_pattern_number()}"
        while candidate in self.project.patterns:
            candidate = f"P{int(candidate[1:]) + 1}"
        return candidate

    def create_pattern(self, name: str | None = None, length: int | None = None) -> Pattern:
        next_id = self._make_pattern_id()
        pattern = default_empty_pattern(
            pattern_id=next_id,
            name=name or f"Pattern {next_id}",
            length=length or self.current_pattern.length,
        )
        self.project.patterns[next_id] = pattern
        self.project.current_pattern_id = next_id
        self.sequencer.set_current_pattern(next_id)
        self.mark_dirty()
        return pattern

    def duplicate_pattern(self, pattern_id: str) -> Pattern:
        source = self.project.patterns.get(pattern_id)
        if source is None:
            raise ValueError(f"unknown pattern '{pattern_id}'")
        duplicate_id = self._make_pattern_id()
        duplicate = default_empty_pattern(duplicate_id, f"{source.name} Copy", source.length)
        for drum_id, track in source.tracks.items():
            for i, step in enumerate(track.steps):
                duplicate.tracks[drum_id].steps[i] = deepcopy(step)
            duplicate.tracks[drum_id].muted = track.muted
        self.project.patterns[duplicate_id] = duplicate
        self.mark_dirty()
        return duplicate

    def rename_pattern(self, pattern_id: str, new_name: str) -> None:
        cleaned = new_name.strip()
        if not cleaned:
            raise ValueError("pattern name cannot be empty")
        pattern = self.project.patterns.get(pattern_id)
        if pattern is None:
            raise ValueError(f"unknown pattern '{pattern_id}'")
        pattern.name = cleaned
        self.mark_dirty()

    def delete_pattern(self, pattern_id: str) -> None:
        if pattern_id not in self.project.patterns:
            raise ValueError(f"unknown pattern '{pattern_id}'")
        if len(self.project.patterns) == 1:
            raise ValueError("cannot delete the last remaining pattern")
        if any(entry.pattern_id == pattern_id for entry in self.project.chain.entries):
            raise ValueError("cannot delete pattern while referenced by chain")

        deleting_current = pattern_id == self.project.current_pattern_id
        del self.project.patterns[pattern_id]
        if deleting_current:
            replacement = next(iter(self.project.patterns.keys()))
            self.project.current_pattern_id = replacement
            self.sequencer.set_current_pattern(replacement)
        self.mark_dirty()

    def set_current_pattern(self, pattern_id: str) -> None:
        if pattern_id not in self.project.patterns:
            raise ValueError(f"unknown pattern '{pattern_id}'")
        self._stop_transport_for_state_change()
        self.sequencer.set_current_pattern(pattern_id)
        self.mark_dirty()

    def list_chain_entries(self) -> list[ChainEntry]:
        return list(self.project.chain.entries)

    def add_chain_entry(self, pattern_id: str, repeats: int = 1, index: int | None = None) -> None:
        if pattern_id not in self.project.patterns:
            raise ValueError(f"unknown pattern '{pattern_id}'")
        if repeats < 1:
            raise ValueError("repeats must be >= 1")
        entry = ChainEntry(pattern_id=pattern_id, repeats=repeats)
        if index is None:
            self.project.chain.entries.append(entry)
        else:
            if not 0 <= index <= len(self.project.chain.entries):
                raise IndexError("chain index out of range")
            self.project.chain.entries.insert(index, entry)
        self.mark_dirty()

    def remove_chain_entry(self, index: int) -> None:
        if not 0 <= index < len(self.project.chain.entries):
            raise IndexError("chain index out of range")
        if len(self.project.chain.entries) == 1:
            raise ValueError("cannot remove last chain entry")
        self.project.chain.entries.pop(index)
        self.mark_dirty()

    def move_chain_entry(self, old_index: int, new_index: int) -> None:
        entries = self.project.chain.entries
        if not 0 <= old_index < len(entries):
            raise IndexError("old_index out of range")
        if not 0 <= new_index < len(entries):
            raise IndexError("new_index out of range")
        entry = entries.pop(old_index)
        entries.insert(new_index, entry)
        self.mark_dirty()

    def set_chain_repeats(self, index: int, repeats: int) -> None:
        if repeats < 1:
            raise ValueError("repeats must be >= 1")
        if not 0 <= index < len(self.project.chain.entries):
            raise IndexError("chain index out of range")
        self.project.chain.entries[index].repeats = repeats
        self.mark_dirty()

    def diagnostics(self) -> dict[str, object]:
        payload: dict[str, object] = {
            "transport": self.transport_snapshot(),
            "scheduler": self.scheduler.diagnostics(),
        }
        if self._engine is not None:
            payload["audio"] = self._engine.diagnostics()
        return payload
