from __future__ import annotations

import numpy as np

from drum_machine.audio.voice_base import Voice
from drum_machine.domain.models import KickParams


class KickVoice(Voice):
    def __init__(
        self,
        params: KickParams,
        velocity: float,
        accent: bool,
        sample_rate: int,
        accent_multiplier: float = 1.2,
    ) -> None:
        self.sample_rate = sample_rate
        self._sample_index = 0
        self._phase = 0.0

        self.pitch = float(params.pitch)
        self.decay = float(params.decay)
        self.drive = float(params.drive)
        self._duration_samples = max(1, int(sample_rate * max(0.02, self.decay * 2.5)))
        self._amp_scale = float(params.level) * velocity * (accent_multiplier if accent else 1.0)

    @property
    def finished(self) -> bool:
        return self._sample_index >= self._duration_samples

    def render(self, frames: int) -> np.ndarray:
        if self.finished:
            return np.zeros(frames, dtype=np.float32)

        end = min(self._sample_index + frames, self._duration_samples)
        idx = np.arange(self._sample_index, end)

        t = idx / self.sample_rate
        amp_env = np.exp(-t / max(0.001, self.decay))
        pitch_env = np.exp(-t / 0.03)
        freq = self.pitch * (1.0 + 1.6 * pitch_env)
        phase_inc = (2.0 * np.pi * freq) / self.sample_rate

        phase = self._phase + np.cumsum(phase_inc)
        waveform = np.sin(phase) * amp_env
        drive = max(0.0, self.drive)
        saturated = np.tanh(waveform * (1.0 + drive * 6.0))
        out = saturated * self._amp_scale

        self._phase = float(phase[-1]) if len(phase) else self._phase
        self._sample_index = end

        if len(out) < frames:
            out = np.pad(out, (0, frames - len(out)))

        return out.astype(np.float32)
