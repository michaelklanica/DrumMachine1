from __future__ import annotations

import numpy as np

from drum_machine.audio.voice_base import Voice
from drum_machine.domain.models import ClapParams


class ClapVoice(Voice):
    def __init__(
        self,
        params: ClapParams,
        velocity: float,
        accent: bool,
        sample_rate: int,
        accent_multiplier: float = 1.2,
    ) -> None:
        self._sample_index = 0
        decay = float(params.decay)
        duration = max(0.06, 0.08 + decay * 1.1)
        self._duration_samples = max(1, int(sample_rate * duration))
        t = np.arange(self._duration_samples) / sample_rate

        width = float(params.width)
        spacing = 0.006 + width * 0.018
        sigma = 0.0016
        centers = np.array([0.0, spacing, spacing * 2.0, spacing * 3.2])

        burst_env = np.zeros_like(t)
        for idx, c in enumerate(centers):
            amp = 1.0 - idx * 0.12
            burst_env += amp * np.exp(-0.5 * ((t - c) / sigma) ** 2)

        tail_env = np.exp(-t / max(0.03, 0.07 + decay * 0.85))

        rng = np.random.default_rng(5200)
        noise = rng.normal(0.0, 1.0, size=self._duration_samples)
        bright = noise - np.concatenate(([0.0], noise[:-1])) * (0.90 - 0.25 * float(params.tone))

        signal = bright * (burst_env * 0.95 + tail_env * 0.55)
        self._signal = np.tanh(signal * 1.5).astype(np.float32)

        gain = float(params.level) * velocity * (accent_multiplier if accent else 1.0)
        self._signal *= gain

    @property
    def finished(self) -> bool:
        return self._sample_index >= self._duration_samples

    def render(self, frames: int) -> np.ndarray:
        if self.finished:
            return np.zeros(frames, dtype=np.float32)

        end = min(self._sample_index + frames, self._duration_samples)
        out = self._signal[self._sample_index : end]
        self._sample_index = end

        if len(out) < frames:
            out = np.pad(out, (0, frames - len(out)))
        return out.astype(np.float32)
