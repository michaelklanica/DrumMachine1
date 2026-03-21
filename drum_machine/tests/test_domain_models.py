import pytest

from drum_machine.domain.defaults import default_empty_pattern, default_project
from drum_machine.domain.models import ChainEntry, PatternChain, Project
from drum_machine.domain.validation import ValidationError, validate_project


def test_create_default_project() -> None:
    project = default_project()

    assert project.version == 2
    assert project.current_pattern_id in project.patterns


def test_create_pattern_valid_length() -> None:
    pattern = default_empty_pattern(length=32)
    assert pattern.length == 32


def test_reject_invalid_pattern_lengths() -> None:
    with pytest.raises(ValueError):
        default_empty_pattern(length=0)

    with pytest.raises(ValueError):
        default_empty_pattern(length=65)


def test_chain_validation_rejects_missing_pattern() -> None:
    project = default_project()
    project.chain = PatternChain(entries=[ChainEntry(pattern_id="missing", repeats=1)])

    with pytest.raises(ValidationError):
        validate_project(project)


def test_step_probability_and_project_groove_validation() -> None:
    project = default_project()
    pid = project.current_pattern_id
    project.patterns[pid].tracks["kick"].steps[0].probability = 1.2
    with pytest.raises(ValidationError):
        validate_project(project)

    project.patterns[pid].tracks["kick"].steps[0].probability = 0.5
    project.groove.swing = 0.6
    with pytest.raises(ValidationError):
        validate_project(project)
