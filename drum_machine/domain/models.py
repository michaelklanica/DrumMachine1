from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class StepEvent:
    active: bool = False
    velocity: float = 1.0
    accent: bool = False
    probability: float = 1.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.velocity <= 1.0:
            raise ValueError("velocity must be in range 0.0..1.0")
        if not 0.0 <= self.probability <= 1.0:
            raise ValueError("probability must be in range 0.0..1.0")


@dataclass
class GrooveSettings:
    swing: float = 0.0
    timing_humanize: float = 0.0
    velocity_humanize: float = 0.0

    def __post_init__(self) -> None:
        if not 0.0 <= self.swing <= 0.5:
            raise ValueError("swing must be in range 0.0..0.5")
        if not 0.0 <= self.timing_humanize <= 1.0:
            raise ValueError("timing_humanize must be in range 0.0..1.0")
        if not 0.0 <= self.velocity_humanize <= 1.0:
            raise ValueError("velocity_humanize must be in range 0.0..1.0")


@dataclass
class TrackPattern:
    drum_id: str
    steps: list[StepEvent] = field(default_factory=list)
    muted: bool = False


@dataclass
class Pattern:
    pattern_id: str
    name: str
    length: int
    tracks: dict[str, TrackPattern] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not 1 <= self.length <= 64:
            raise ValueError("pattern length must be between 1 and 64")


@dataclass
class ChainEntry:
    pattern_id: str
    repeats: int = 1

    def __post_init__(self) -> None:
        if self.repeats < 1:
            raise ValueError("repeats must be >= 1")


@dataclass
class PatternChain:
    entries: list[ChainEntry] = field(default_factory=list)


@dataclass
class KickParams:
    pitch: float = 55.0
    decay: float = 0.30
    drive: float = 0.20
    level: float = 0.90


@dataclass
class SnareParams:
    tone: float = 0.5
    noise_mix: float = 0.6
    snap: float = 0.5
    decay: float = 0.25
    level: float = 0.85


@dataclass
class ClapParams:
    tone: float = 0.5
    decay: float = 0.30
    width: float = 0.5
    level: float = 0.8


@dataclass
class ClosedHatParams:
    tone: float = 0.7
    decay: float = 0.10
    level: float = 0.70


@dataclass
class OpenHatParams:
    tone: float = 0.7
    decay: float = 0.35
    level: float = 0.75


@dataclass
class CymbalParams:
    tone: float = 0.6
    decay: float = 0.60
    level: float = 0.75


@dataclass
class TomParams:
    pitch: float = 130.0
    decay: float = 0.40
    tone: float = 0.55
    level: float = 0.80


@dataclass
class Kit:
    kick: KickParams = field(default_factory=KickParams)
    snare: SnareParams = field(default_factory=SnareParams)
    clap: ClapParams = field(default_factory=ClapParams)
    closed_hat: ClosedHatParams = field(default_factory=ClosedHatParams)
    open_hat: OpenHatParams = field(default_factory=OpenHatParams)
    cymbal: CymbalParams = field(default_factory=CymbalParams)
    tom: TomParams = field(default_factory=TomParams)


@dataclass
class Project:
    version: int
    name: str
    bpm: float
    current_pattern_id: str
    patterns: dict[str, Pattern]
    chain: PatternChain
    kit: Kit
    groove: GrooveSettings = field(default_factory=GrooveSettings)
