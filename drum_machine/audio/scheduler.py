from __future__ import annotations

import heapq
import logging
import random
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from drum_machine.app.sequencer import Sequencer

logger = logging.getLogger(__name__)


@dataclass(order=True)
class TriggerEvent:
    time: float
    drum_id: str = field(compare=False)
    velocity: float = field(compare=False)
    accent: bool = field(compare=False)
    pattern_id: str | None = field(default=None, compare=False)
    step_index: int | None = field(default=None, compare=False)


@dataclass(frozen=True)
class SchedulerDiagnostics:
    scheduled_step_count: int
    emitted_event_count: int
    max_schedule_lag_seconds: float
    last_schedule_lag_seconds: float
    lookahead_seconds: float
    wake_interval_seconds: float
    next_step_time: float
    is_running: bool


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

    def clear(self) -> None:
        self._events.clear()

    def __len__(self) -> int:
        return len(self._events)


class StepScheduler:
    def __init__(
        self,
        sequencer: Sequencer,
        event_sink: Callable[[TriggerEvent], None],
        lookahead_seconds: float = 0.075,
        wake_interval_seconds: float = 0.008,
        clock: Callable[[], float] | None = None,
        rng: random.Random | None = None,
    ) -> None:
        self.sequencer = sequencer
        self.event_sink = event_sink
        self.lookahead_seconds = lookahead_seconds
        self.wake_interval_seconds = wake_interval_seconds
        self._clock = clock or time.monotonic
        self._rng = rng or random.Random()
        self._next_step_time = 0.0
        self._playback_start_clock = 0.0
        self._thread: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._lock = threading.RLock()
        self._scheduled_step_count = 0
        self._emitted_event_count = 0
        self._last_schedule_lag_seconds = 0.0
        self._max_schedule_lag_seconds = 0.0
        self._lag_warning_count = 0
        self._last_emitted_step_time = -1.0

    def seed(self, start_time: float = 0.0) -> None:
        with self._lock:
            self._next_step_time = start_time

    def set_random_seed(self, seed: int) -> None:
        self._rng.seed(seed)

    def _compute_swing_offset(self, step_index: int, step_duration: float) -> float:
        groove = self.sequencer.project.groove
        if groove.swing <= 0.0 or step_index % 2 == 0:
            return 0.0
        return groove.swing * step_duration

    def _compute_timing_humanize_offset(self, step_duration: float) -> float:
        groove = self.sequencer.project.groove
        if groove.timing_humanize <= 0.0:
            return 0.0
        max_seconds = groove.timing_humanize * 0.010
        bounded = min(max_seconds, step_duration * 0.2)
        return self._rng.uniform(-bounded, bounded)

    def _humanize_velocity(self, velocity: float) -> float:
        groove = self.sequencer.project.groove
        if groove.velocity_humanize <= 0.0:
            return velocity
        max_delta = groove.velocity_humanize * 0.15
        jitter = self._rng.uniform(-max_delta, max_delta)
        return min(1.0, max(0.0, velocity + jitter))

    def _step_time_with_groove(self, step_time: float, step_index: int, step_duration: float) -> float:
        candidate = step_time + self._compute_swing_offset(step_index, step_duration)
        candidate += self._compute_timing_humanize_offset(step_duration)
        if self._last_emitted_step_time >= 0.0 and candidate < self._last_emitted_step_time:
            candidate = self._last_emitted_step_time + 1e-6
        return candidate

    def _emit_step_events(self, step_time: float) -> None:
        pattern_id, step_index = self.sequencer.get_transport_position()
        step_duration = self.sequencer.transport.step_duration_seconds
        grooved_step_time = self._step_time_with_groove(step_time, step_index, step_duration)
        self._last_emitted_step_time = grooved_step_time

        for step_event in self.sequencer.get_current_step_events():
            if step_event.probability <= 0.0:
                continue
            if step_event.probability < 1.0 and self._rng.random() > step_event.probability:
                continue
            self.event_sink(
                TriggerEvent(
                    time=grooved_step_time,
                    drum_id=step_event.drum_id,
                    velocity=self._humanize_velocity(step_event.velocity),
                    accent=step_event.accent,
                    pattern_id=pattern_id,
                    step_index=step_index,
                )
            )
            self._emitted_event_count += 1

    def schedule_until(self, end_time: float) -> None:
        while True:
            with self._lock:
                if self._next_step_time > end_time:
                    return
                step_time = self._next_step_time
                step_duration = self.sequencer.transport.step_duration_seconds
                self._next_step_time += step_duration
            self._emit_step_events(step_time)
            self.sequencer.advance_step()
            self._scheduled_step_count += 1

    def set_bpm(self, bpm: float) -> None:
        self.sequencer.transport.set_bpm(bpm)

    def reset(self) -> None:
        self.sequencer.reset_playback_position()
        self.seed(0.0)
        self._scheduled_step_count = 0
        self._emitted_event_count = 0
        self._last_schedule_lag_seconds = 0.0
        self._max_schedule_lag_seconds = 0.0
        self._lag_warning_count = 0
        self._last_emitted_step_time = -1.0

    def set_project(self, sequencer: Sequencer) -> None:
        was_playing = self.sequencer.transport.state.is_playing
        if was_playing:
            self.stop()
        with self._lock:
            self.sequencer = sequencer
            self.reset()
        if was_playing:
            self.start()

    def start(self) -> None:
        with self._lock:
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
            lag = max(0.0, playback_now - self._next_step_time)
            self._last_schedule_lag_seconds = lag
            self._max_schedule_lag_seconds = max(self._max_schedule_lag_seconds, lag)
            if lag > 0.05:
                self._lag_warning_count += 1
                if self._lag_warning_count == 1 or self._lag_warning_count % 32 == 0:
                    logger.warning("Scheduler lag detected: %.4fs behind clock.", lag)
            self.schedule_until(playback_now + self.lookahead_seconds)
            self._stop_event.wait(self.wake_interval_seconds)

    def stop(self) -> None:
        self._stop_event.set()
        with self._lock:
            thread = self._thread
            self._thread = None
        if thread:
            thread.join(timeout=1.0)
        self.sequencer.transport.stop()

    def diagnostics(self) -> SchedulerDiagnostics:
        with self._lock:
            is_running = self._thread is not None and self._thread.is_alive()
            return SchedulerDiagnostics(
                scheduled_step_count=self._scheduled_step_count,
                emitted_event_count=self._emitted_event_count,
                max_schedule_lag_seconds=self._max_schedule_lag_seconds,
                last_schedule_lag_seconds=self._last_schedule_lag_seconds,
                lookahead_seconds=self.lookahead_seconds,
                wake_interval_seconds=self.wake_interval_seconds,
                next_step_time=self._next_step_time,
                is_running=is_running,
            )
