from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from drum_machine.app.sequencer import Sequencer
from drum_machine.domain.models import StepEvent


@dataclass(order=True)
class ScheduledEvent:
    time_seconds: float
    drum_id: str = field(compare=False)
    velocity: float = field(compare=False)
    accent: bool = field(compare=False)


class EventQueue:
    def __init__(self) -> None:
        self._events: list[ScheduledEvent] = []

    def push(self, event: ScheduledEvent) -> None:
        heapq.heappush(self._events, event)

    def pop_due(self, end_time: float) -> list[ScheduledEvent]:
        due: list[ScheduledEvent] = []
        while self._events and self._events[0].time_seconds <= end_time:
            due.append(heapq.heappop(self._events))
        return due

    def __len__(self) -> int:
        return len(self._events)


class StepScheduler:
    def __init__(self, sequencer: Sequencer, event_queue: EventQueue) -> None:
        self.sequencer = sequencer
        self.event_queue = event_queue
        self._next_step_time = 0.0

    def seed(self, start_time: float = 0.0) -> None:
        self._next_step_time = start_time

    def schedule_until(self, end_time: float) -> None:
        while self._next_step_time <= end_time:
            triggers = self.sequencer.get_current_step_triggers()
            for drum_id, step in triggers:
                self.event_queue.push(
                    ScheduledEvent(
                        time_seconds=self._next_step_time,
                        drum_id=drum_id,
                        velocity=step.velocity,
                        accent=step.accent,
                    )
                )
            self.sequencer.advance_step()
            self._next_step_time += self.sequencer.transport.step_duration_seconds
