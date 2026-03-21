from __future__ import annotations

import numpy as np

from drum_machine.audio.voice_base import Voice


class VoiceMixer:
    def __init__(self) -> None:
        self._voices: list[Voice] = []

    def add_voice(self, voice: Voice) -> None:
        self._voices.append(voice)

    def render(self, frames: int) -> np.ndarray:
        mix = np.zeros(frames, dtype=np.float32)
        alive: list[Voice] = []
        for voice in self._voices:
            mix += voice.render(frames)
            if not voice.finished:
                alive.append(voice)
        self._voices = alive
        return mix

    def clear(self) -> None:
        self._voices.clear()

    @property
    def active_voice_count(self) -> int:
        return len(self._voices)
