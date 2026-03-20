from __future__ import annotations

import numpy as np
import sounddevice as sd


class AudioEngine:
    """Minimal audio engine skeleton for future sequencer integration."""

    def __init__(self, sample_rate: int = 48_000, block_size: int = 512) -> None:
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.stream: sd.OutputStream | None = None

    def start(self) -> None:
        if self.stream is not None:
            return
        self.stream = sd.OutputStream(
            samplerate=self.sample_rate, channels=1, blocksize=self.block_size
        )
        self.stream.start()

    def stop(self) -> None:
        if self.stream is None:
            return
        self.stream.stop()
        self.stream.close()
        self.stream = None

    def render_silence(self, duration_seconds: float) -> np.ndarray:
        frame_count = max(0, int(duration_seconds * self.sample_rate))
        return np.zeros(frame_count, dtype=np.float32)
