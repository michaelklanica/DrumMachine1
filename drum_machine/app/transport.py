from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TransportState:
    is_playing: bool = False
    tempo_bpm: float = 120.0
    current_step: int = 0


class StepScheduler:
    """Scheduler placeholder for 1/16-grid step advancement."""

    def __init__(self, state: TransportState | None = None) -> None:
        self.state = state or TransportState()

    def start(self) -> None:
        self.state.is_playing = True

    def stop(self) -> None:
        self.state.is_playing = False
        self.state.current_step = 0

    def tick(self, length_steps: int) -> int:
        if length_steps < 1:
            raise ValueError("length_steps must be positive")
        self.state.current_step = (self.state.current_step + 1) % length_steps
        return self.state.current_step
