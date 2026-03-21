from __future__ import annotations

import heapq
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from drum_machine.app.sequencer import Sequencer


@dataclass(order=True)
class TriggerEvent:
    time: float
    drum_id: str = field(compare=False)
    velocity: float = field(compare=False)
    accent: bool = field(compare=False)
    pattern_id: str | None = field(default=None, compare=False)
    step_index: int | None = field(default=None, compare=False)


class EventQueue:
    def __init__(self) -> None:
        self._events: list[TriggerEvent] = []

    def push(self, event: TriggerEvent) -> None:
        heapq.heappush(self._events, event)

    def pop_due(self, end_time: float) -> list[TriggerEvent]:
        due: list[TriggerEvent] = []
        while self._events and self._events[0].time <= end_time:
            due.append(heapq.heappop(self._events))
        return due

    def __len__(self) -> int:
        return len(self._events)


class StepScheduler:
    def __init__(
        self,
        sequencer: Sequencer,
        event_sink: Callable[[TriggerEvent], None],
        lookahead_seconds: float = 0.075,
        wake_interval_seconds: float = 0.01,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.sequencer = sequencer
        self.event_sink = event_sink
        self.lookahead_seconds = lookahead_seconds
        self.wake_interval_seconds = wake_interval_seconds
        self._clock = clock or time.monotonic
        self._next_step_time = 0.0
        self._playback_start_clock = 0.0
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()

    def seed(self, start_time: float = 0.0) -> None:
        self._next_step_time = start_time

    def _emit_step_events(self, step_time: float) -> None:
        pattern_id = self.sequencer.transport.state.current_pattern_id
        step_index = self.sequencer.transport.state.current_step_index
        for step_event in self.sequencer.get_current_step_events():
            self.event_sink(
                TriggerEvent(
                    time=step_time,
                    drum_id=step_event.drum_id,
                    velocity=step_event.velocity,
                    accent=step_event.accent,
                    pattern_id=pattern_id,
                    step_index=step_index,
                )
            )

    def schedule_until(self, end_time: float) -> None:
        while self._next_step_time <= end_time:
            self._emit_step_events(self._next_step_time)
            self.sequencer.advance_step()
            self._next_step_time += self.sequencer.transport.step_duration_seconds

    def set_bpm(self, bpm: float) -> None:
        self.sequencer.transport.set_bpm(bpm)

    def reset(self) -> None:
        self.sequencer.reset_playback_position()
        self.seed(0.0)

    def set_project(self, sequencer: Sequencer) -> None:
        was_playing = self.sequencer.transport.state.is_playing
        if was_playing:
            self.stop()
        self.sequencer = sequencer
        self.reset()
        if was_playing:
            self.start()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self.reset()
        self._playback_start_clock = self._clock()
        self._stop_event.clear()
        self.sequencer.transport.start()
        self._thread = threading.Thread(target=self._run, daemon=True, name="step-scheduler")
        self._thread.start()

    def _run(self) -> None:
        while not self._stop_event.is_set():
            playback_now = self._clock() - self._playback_start_clock
            self.schedule_until(playback_now + self.lookahead_seconds)
            self._stop_event.wait(self.wake_interval_seconds)

    def stop(self) -> None:
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1.0)
            self._thread = None
        self.sequencer.transport.stop()
