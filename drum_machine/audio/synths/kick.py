from __future__ import annotations

import numpy as np


def synth_kick(
    sample_rate: int = 48_000,
    frequency: float = 55.0,
    decay: float = 0.25,
    attack: float = 0.001,
    level: float = 1.0,
) -> np.ndarray:
    """Generate a simple decaying sine kick placeholder."""
    duration = max(decay * 1.5, 0.05)
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    envelope = np.exp(-t / max(decay, 1e-6))
    attack_samples = max(1, int(sample_rate * attack))
    envelope[:attack_samples] *= np.linspace(0.0, 1.0, attack_samples)
    waveform = np.sin(2 * np.pi * frequency * t)
    signal = (waveform * envelope * level).astype(np.float32)
    return np.clip(signal, -1.0, 1.0)
