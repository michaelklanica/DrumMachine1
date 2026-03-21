from __future__ import annotations

import numpy as np

from drum_machine.audio.voice_base import Voice
from drum_machine.domain.models import SnareParams


class SnareVoice(Voice):
    def __init__(
        self,
        params: SnareParams,
        velocity: float,
        accent: bool,
        sample_rate: int,
        accent_multiplier: float = 1.2,
    ) -> None:
        self._sample_index = 0
        duration = max(0.04, 0.05 + float(params.decay) * 1.2)
        self._duration_samples = max(1, int(sample_rate * duration))
        t = np.arange(self._duration_samples) / sample_rate

        tone = float(params.tone)
        noise_mix = float(params.noise_mix)
        snap = float(params.snap)

        tone_freq = 150.0 + 220.0 * tone
        tone_env = np.exp(-t / max(0.01, 0.03 + params.decay * 0.45))
        tonal = np.sin(2.0 * np.pi * tone_freq * t) * tone_env

        rng = np.random.default_rng(4100)
        noise = rng.normal(0.0, 1.0, size=self._duration_samples)
        high_noise = noise - np.concatenate(([0.0], noise[:-1])) * 0.98
        noise_env = np.exp(-t / max(0.01, 0.02 + params.decay * 0.7))
        noise_body = high_noise * noise_env

        snap_env = np.exp(-t / (0.002 + 0.02 * snap))
        snap_body = high_noise * snap_env * (0.4 + 0.8 * snap)

        body = tonal * (1.0 - noise_mix) + noise_body * noise_mix + snap_body
        self._signal = np.tanh(body * 1.8).astype(np.float32)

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
