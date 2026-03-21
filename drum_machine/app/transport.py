from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TransportState:
    is_playing: bool = False
    bpm: float = 120.0
    current_pattern_id: str = "A1"
    current_step_index: int = 0
    chain_index: int = 0
    chain_repeat_index: int = 0


class Transport:
    def __init__(self, bpm: float = 120.0) -> None:
        if bpm <= 0:
            raise ValueError("bpm must be > 0")
        self.state = TransportState(bpm=bpm)

    @property
    def step_duration_seconds(self) -> float:
        return (60.0 / self.state.bpm) / 4.0

    def set_bpm(self, bpm: float) -> None:
        if bpm <= 0:
            raise ValueError("bpm must be > 0")
        self.state.bpm = bpm

    def reset(self) -> None:
        self.state.current_step_index = 0
        self.state.chain_index = 0
        self.state.chain_repeat_index = 0

    def start(self) -> None:
        self.state.is_playing = True

    def stop(self) -> None:
        self.state.is_playing = False
