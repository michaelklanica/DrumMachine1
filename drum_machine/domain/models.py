from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator, model_validator

from drum_machine.domain.defaults import DEFAULT_KIT_VOICE_PARAMS


class StepEvent(BaseModel):
    step: int = Field(ge=0)
    velocity: float = Field(default=1.0, ge=0.0, le=1.0)
    probability: float = Field(default=1.0, ge=0.0, le=1.0)


class TrackPattern(BaseModel):
    voice: str
    steps: list[StepEvent] = Field(default_factory=list)


class Pattern(BaseModel):
    id: str
    length_steps: int = Field(default=16)
    tracks: dict[str, TrackPattern] = Field(default_factory=dict)

    @field_validator("length_steps")
    @classmethod
    def validate_length_steps(cls, value: int) -> int:
        if value < 1 or value > 64:
            raise ValueError("length_steps must be between 1 and 64")
        return value


class PatternChain(BaseModel):
    order: list[str] = Field(default_factory=list)


class Kit(BaseModel):
    name: str = "Default Kit"
    voice_params: dict[str, dict[str, float]] = Field(
        default_factory=lambda: {k: v.copy() for k, v in DEFAULT_KIT_VOICE_PARAMS.items()}
    )


class Project(BaseModel):
    name: str
    tempo_bpm: float = Field(default=120.0, ge=20.0, le=300.0)
    swing: float = Field(default=0.0, ge=0.0, le=0.75)
    kit: Kit = Field(default_factory=Kit)
    patterns: list[Pattern] = Field(default_factory=list)
    chain: PatternChain = Field(default_factory=PatternChain)

    @model_validator(mode="after")
    def validate_chain_pattern_ids(self) -> Project:
        valid_ids = {pattern.id for pattern in self.patterns}
        invalid = [pattern_id for pattern_id in self.chain.order if pattern_id not in valid_ids]
        if invalid:
            raise ValueError(f"chain references unknown pattern IDs: {invalid}")
        return self

    def get_pattern_map(self) -> dict[str, Pattern]:
        return {pattern.id: pattern for pattern in self.patterns}

    def model_payload(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
