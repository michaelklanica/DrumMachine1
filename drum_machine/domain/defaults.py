DRUM_VOICES = ["kick", "snare", "clap", "closed_hat", "open_hat", "cymbal", "tom"]

DEFAULT_KIT_VOICE_PARAMS = {
    "kick": {"frequency": 55.0, "decay": 0.25, "attack": 0.001, "drive": 0.1, "level": 1.0},
    "snare": {"tone": 180.0, "noise": 0.65, "decay": 0.2, "level": 0.9},
    "clap": {"noise": 0.8, "decay": 0.18, "spread": 0.03, "level": 0.85},
    "closed_hat": {"tone": 7500.0, "decay": 0.06, "level": 0.7},
    "open_hat": {"tone": 6500.0, "decay": 0.22, "level": 0.75},
    "cymbal": {"tone": 5200.0, "decay": 0.5, "level": 0.8},
    "tom": {"frequency": 120.0, "decay": 0.3, "level": 0.85},
}
