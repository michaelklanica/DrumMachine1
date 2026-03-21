from __future__ import annotations

import numpy as np

from drum_machine.audio.voice_base import Voice
from drum_machine.domain.models import CymbalParams


class CymbalVoice(Voice):
    def __init__(
        self,
        params: CymbalParams,
        velocity: float,
        accent: bool,
        sample_rate: int,
        accent_multiplier: float = 1.2,
    ) -> None:
        self._sample_index = 0

        duration = max(0.18, 0.2 + float(params.decay) * 1.9)
        self._duration_samples = max(1, int(sample_rate * duration))
        t = np.arange(self._duration_samples) / sample_rate

        freqs = np.array([1850.0, 2310.0, 2960.0, 3530.0, 4210.0, 4970.0, 5810.0, 7210.0])
        phases = np.array([0.0, 0.7, 1.1, 1.7, 2.2, 2.8, 0.3, 1.5])
        metallic = np.sum(np.sin(2.0 * np.pi * freqs[:, None] * t + phases[:, None]), axis=0) / len(
            freqs
        )

        rng = np.random.default_rng(7100)
        noise = rng.normal(0.0, 0.8, size=self._duration_samples)
        raw = metallic * 0.7 + noise * 0.45

        tone = float(params.tone)
        bright = raw - np.concatenate(([0.0], raw[:-1])) * (0.96 - 0.22 * tone)
        env = np.exp(-t / max(0.05, 0.14 + float(params.decay) * 1.1))

        signal = bright * env
        self._signal = np.tanh(signal * 1.35).astype(np.float32)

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
