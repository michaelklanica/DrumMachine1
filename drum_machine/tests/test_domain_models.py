import pytest

from drum_machine.domain.models import Pattern, PatternChain, Project, StepEvent, TrackPattern


def test_project_objects_can_be_created() -> None:
    event = StepEvent(step=0, velocity=1.0)
    track = TrackPattern(voice="kick", steps=[event])
    pattern = Pattern(id="A1", length_steps=16, tracks={"kick": track})
    project = Project(name="Test Project", patterns=[pattern], chain=PatternChain(order=["A1"]))

    assert project.name == "Test Project"
    assert project.patterns[0].tracks["kick"].steps[0].step == 0


def test_pattern_length_validation() -> None:
    with pytest.raises(ValueError):
        Pattern(id="A1", length_steps=128)


def test_chain_references_valid_pattern_ids() -> None:
    pattern = Pattern(id="A1", length_steps=16)

    with pytest.raises(ValueError):
        Project(name="Bad Chain", patterns=[pattern], chain=PatternChain(order=["B2"]))
