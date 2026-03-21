from __future__ import annotations

from dataclasses import dataclass

from drum_machine.domain.defaults import SUPPORTED_DRUM_IDS
from drum_machine.domain.models import Kit


@dataclass(frozen=True)
class ParamSpec:
    field_name: str
    label: str
    minimum: float
    maximum: float
    fine_step: float
    coarse_step: float
    default: float


DRUM_LABELS: dict[str, str] = {
    "kick": "KICK",
    "snare": "SNARE",
    "clap": "CLAP",
    "closed_hat": "CHAT",
    "open_hat": "OHAT",
    "cymbal": "CYMB",
    "tom": "TOM",
}

DRUM_PARAM_SPECS: dict[str, list[ParamSpec]] = {
    "kick": [
        ParamSpec("pitch", "Pitch", 30.0, 120.0, 1.0, 5.0, 55.0),
        ParamSpec("decay", "Decay", 0.05, 1.20, 0.01, 0.05, 0.30),
        ParamSpec("drive", "Drive", 0.00, 1.00, 0.01, 0.05, 0.20),
        ParamSpec("level", "Level", 0.00, 1.20, 0.01, 0.05, 0.90),
    ],
    "snare": [
        ParamSpec("tone", "Tone", 0.00, 1.00, 0.01, 0.05, 0.50),
        ParamSpec("noise_mix", "Noise", 0.00, 1.00, 0.01, 0.05, 0.60),
        ParamSpec("snap", "Snap", 0.00, 1.00, 0.01, 0.05, 0.50),
        ParamSpec("decay", "Decay", 0.05, 1.20, 0.01, 0.05, 0.25),
        ParamSpec("level", "Level", 0.00, 1.20, 0.01, 0.05, 0.85),
    ],
    "clap": [
        ParamSpec("tone", "Tone", 0.00, 1.00, 0.01, 0.05, 0.50),
        ParamSpec("decay", "Decay", 0.05, 1.50, 0.01, 0.05, 0.30),
        ParamSpec("width", "Width", 0.00, 1.00, 0.01, 0.05, 0.50),
        ParamSpec("level", "Level", 0.00, 1.20, 0.01, 0.05, 0.80),
    ],
    "closed_hat": [
        ParamSpec("tone", "Tone", 0.00, 1.00, 0.01, 0.05, 0.70),
        ParamSpec("decay", "Decay", 0.02, 0.60, 0.01, 0.05, 0.10),
        ParamSpec("level", "Level", 0.00, 1.20, 0.01, 0.05, 0.70),
    ],
    "open_hat": [
        ParamSpec("tone", "Tone", 0.00, 1.00, 0.01, 0.05, 0.70),
        ParamSpec("decay", "Decay", 0.05, 2.00, 0.01, 0.05, 0.35),
        ParamSpec("level", "Level", 0.00, 1.20, 0.01, 0.05, 0.75),
    ],
    "cymbal": [
        ParamSpec("tone", "Tone", 0.00, 1.00, 0.01, 0.05, 0.60),
        ParamSpec("decay", "Decay", 0.05, 3.00, 0.01, 0.05, 0.60),
        ParamSpec("level", "Level", 0.00, 1.20, 0.01, 0.05, 0.75),
    ],
    "tom": [
        ParamSpec("pitch", "Pitch", 60.0, 280.0, 1.0, 5.0, 130.0),
        ParamSpec("decay", "Decay", 0.05, 1.50, 0.01, 0.05, 0.40),
        ParamSpec("tone", "Tone", 0.00, 1.00, 0.01, 0.05, 0.55),
        ParamSpec("level", "Level", 0.00, 1.20, 0.01, 0.05, 0.80),
    ],
}


def _require_supported_drum(drum_id: str) -> None:
    if drum_id not in SUPPORTED_DRUM_IDS:
        raise KeyError(f"unsupported drum id: {drum_id}")


def param_specs_for_drum(drum_id: str) -> list[ParamSpec]:
    _require_supported_drum(drum_id)
    return DRUM_PARAM_SPECS[drum_id]


def get_param_spec(drum_id: str, field_name: str) -> ParamSpec:
    for spec in param_specs_for_drum(drum_id):
        if spec.field_name == field_name:
            return spec
    raise KeyError(f"unsupported parameter '{field_name}' for drum '{drum_id}'")


def get_drum_params(kit: Kit, drum_id: str) -> object:
    _require_supported_drum(drum_id)
    return getattr(kit, drum_id)


def get_param_value(kit: Kit, drum_id: str, field_name: str) -> float:
    params = get_drum_params(kit, drum_id)
    return float(getattr(params, field_name))


def clamp_param_value(drum_id: str, field_name: str, value: float) -> float:
    spec = get_param_spec(drum_id, field_name)
    return min(spec.maximum, max(spec.minimum, value))


def set_param_value(kit: Kit, drum_id: str, field_name: str, value: float) -> float:
    spec = get_param_spec(drum_id, field_name)
    params = get_drum_params(kit, drum_id)
    clamped = min(spec.maximum, max(spec.minimum, float(value)))
    setattr(params, field_name, clamped)
    return clamped


def reset_param_value(kit: Kit, drum_id: str, field_name: str) -> float:
    spec = get_param_spec(drum_id, field_name)
    return set_param_value(kit, drum_id, field_name, spec.default)


def reset_drum_params(kit: Kit, drum_id: str) -> None:
    for spec in param_specs_for_drum(drum_id):
        set_param_value(kit, drum_id, spec.field_name, spec.default)
