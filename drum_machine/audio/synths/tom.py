from __future__ import annotations

import numpy as np

from drum_machine.audio.voice_base import Voice
from drum_machine.domain.models import TomParams


class TomVoice(Voice):
    def __init__(
        self,
        params: TomParams,
        velocity: float,
        accent: bool,
        sample_rate: int,
        accent_multiplier: float = 1.2,
    ) -> None:
        self._sample_index = 0

        pitch = float(params.pitch)
        tone = float(params.tone)
        decay = float(params.decay)

        duration = max(0.08, 0.08 + decay * 1.3)
        self._duration_samples = max(1, int(sample_rate * duration))
        t = np.arange(self._duration_samples) / sample_rate

        amp_env = np.exp(-t / max(0.03, 0.05 + decay * 0.8))
        pitch_env = np.exp(-t / 0.06)
        inst_freq = pitch * (1.0 + 0.28 * pitch_env)
        phase = 2.0 * np.pi * np.cumsum(inst_freq) / sample_rate

        body = np.sin(phase)
        harmonic = np.sin(phase * 2.0 + 0.4) * (0.18 + 0.42 * tone)

        rng = np.random.default_rng(8200)
        click_noise = rng.normal(0.0, 1.0, size=self._duration_samples)
        attack = np.exp(-t / 0.007)
        click = (click_noise - np.concatenate(([0.0], click_noise[:-1])) * 0.96) * attack * 0.3

        signal = (body + harmonic) * amp_env + click
        self._signal = np.tanh(signal * 1.4).astype(np.float32)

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
