from __future__ import annotations

import numpy as np

from drum_machine.audio.voice_base import Voice
from drum_machine.domain.models import ClosedHatParams, OpenHatParams


class _BaseHatVoice(Voice):
    def __init__(self, signal: np.ndarray) -> None:
        self._sample_index = 0
        self._signal = signal.astype(np.float32)
        self._duration_samples = len(signal)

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


def _hat_signal(
    sample_rate: int, tone: float, decay: float, duration: float, seed: int
) -> np.ndarray:
    n = max(1, int(sample_rate * duration))
    t = np.arange(n) / sample_rate

    freqs = np.array([3100.0, 4210.0, 5560.0, 7020.0, 9030.0])
    phases = np.array([0.0, 0.5, 1.2, 2.0, 2.7])
    metallic = np.sum(
        np.sign(np.sin(2.0 * np.pi * freqs[:, None] * t + phases[:, None])), axis=0
    ) / len(freqs)

    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, 1.0, size=n)

    bright = metallic + 0.35 * noise
    high = bright - np.concatenate(([0.0], bright[:-1])) * (0.95 - 0.2 * tone)

    env = np.exp(-t / max(0.01, decay))
    return np.tanh(high * env * 1.6)


class ClosedHatVoice(_BaseHatVoice):
    def __init__(
        self,
        params: ClosedHatParams,
        velocity: float,
        accent: bool,
        sample_rate: int,
        accent_multiplier: float = 1.2,
    ) -> None:
        tone = float(params.tone)
        decay = max(0.015, 0.02 + float(params.decay) * 0.16)
        duration = max(0.04, 0.03 + float(params.decay) * 0.25)
        signal = _hat_signal(sample_rate, tone=tone, decay=decay, duration=duration, seed=6110)
        gain = float(params.level) * velocity * (accent_multiplier if accent else 1.0)
        super().__init__(signal * gain)


class OpenHatVoice(_BaseHatVoice):
    def __init__(
        self,
        params: OpenHatParams,
        velocity: float,
        accent: bool,
        sample_rate: int,
        accent_multiplier: float = 1.2,
    ) -> None:
        tone = float(params.tone)
        decay = max(0.06, 0.08 + float(params.decay) * 0.75)
        duration = max(0.12, 0.12 + float(params.decay) * 0.95)
        signal = _hat_signal(sample_rate, tone=tone, decay=decay, duration=duration, seed=6120)
        gain = float(params.level) * velocity * (accent_multiplier if accent else 1.0)
        super().__init__(signal * gain)
