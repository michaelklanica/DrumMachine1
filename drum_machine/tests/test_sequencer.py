from drum_machine.app.sequencer import Sequencer
from drum_machine.app.transport import Transport
from drum_machine.domain.defaults import default_project


def test_step_duration_at_bpm() -> None:
    transport = Transport(bpm=120.0)
    assert transport.step_duration_seconds == 0.125


def test_advance_through_16_step_pattern() -> None:
    project = default_project()
    seq = Sequencer(project)

    for _ in range(15):
        seq.advance_step()
    assert seq.transport.state.current_step_index == 15

    seq.advance_step()
    assert seq.transport.state.current_step_index == 0


def test_variable_pattern_length_advancement() -> None:
    project = default_project()
    seq = Sequencer(project)
    seq.set_pattern_length(project.current_pattern_id, 7)

    for _ in range(7):
        seq.advance_step()
    assert seq.transport.state.current_step_index == 0


def test_resize_expands_and_truncates() -> None:
    project = default_project()
    seq = Sequencer(project)
    pid = project.current_pattern_id

    seq.set_pattern_length(pid, 20)
    assert len(project.patterns[pid].tracks["kick"].steps) == 20

    seq.set_pattern_length(pid, 8)
    assert len(project.patterns[pid].tracks["kick"].steps) == 8


def test_chain_repeats_and_loops() -> None:
    project = default_project()
    project.patterns["B1"] = project.patterns["A1"].__class__(
        pattern_id="B1",
        name="Pattern B1",
        length=4,
        tracks={k: v.__class__(drum_id=v.drum_id, steps=v.steps[:4], muted=v.muted) for k, v in project.patterns["A1"].tracks.items()},
    )
    project.chain.entries[0].repeats = 2
    project.chain.entries.append(project.chain.entries[0].__class__(pattern_id="B1", repeats=1))

    seq = Sequencer(project)
    seq.set_pattern_length("A1", 2)
    # consume two loops of A1 (2 steps each)
    for _ in range(4):
        seq.advance_step()
    assert seq.transport.state.current_pattern_id == "B1"

    # after B1 completes once, loop back to A1
    for _ in range(4):
        seq.advance_step()
    assert seq.transport.state.current_pattern_id == "A1"


def test_step_edit_operations() -> None:
    project = default_project()
    seq = Sequencer(project)
    pid = project.current_pattern_id

    seq.toggle_step(pid, "kick", 0)
    seq.set_step_velocity(pid, "kick", 0, 0.3)
    seq.toggle_step_accent(pid, "kick", 0)
    seq.mute_track(pid, "kick", True)

    step = project.patterns[pid].tracks["kick"].steps[0]
    assert step.active is True
    assert step.velocity == 0.3
    assert step.accent is True
    assert project.patterns[pid].tracks["kick"].muted is True
