from pathlib import Path

import pytest

from drum_machine.app.controller import SequencerController
from drum_machine.app.sequencer import Sequencer
from drum_machine.audio.scheduler import StepScheduler, TriggerEvent
from drum_machine.domain.defaults import default_project
from drum_machine.domain.models import ChainEntry


def test_toggle_step_updates_pattern_data() -> None:
    controller = SequencerController.create_default(with_audio=False)
    pattern_id = controller.project.current_pattern_id

    step_before = controller.project.patterns[pattern_id].tracks["kick"].steps[1].active
    controller.toggle_step("kick", 1)
    step_after = controller.project.patterns[pattern_id].tracks["kick"].steps[1].active

    assert step_before is not step_after


def test_pattern_switching_changes_current_pattern() -> None:
    controller = SequencerController.create_default(with_audio=False)
    first_id = controller.project.current_pattern_id

    controller.next_pattern()
    assert controller.project.current_pattern_id != first_id

    controller.previous_pattern()
    assert controller.project.current_pattern_id == first_id


def test_play_stop_commands_change_transport_state() -> None:
    controller = SequencerController.create_default(with_audio=False)

    controller.play_stop_toggle()
    assert controller.sequencer.transport.state.is_playing is True

    controller.play_stop_toggle()
    assert controller.sequencer.transport.state.is_playing is False


def test_set_drum_param_clamps_and_updates_project_kit() -> None:
    controller = SequencerController.create_default(with_audio=False)

    value = controller.set_drum_param("kick", "pitch", 999.0)

    assert value == 120.0
    assert controller.project.kit.kick.pitch == 120.0


def test_reset_selected_param_restores_default() -> None:
    controller = SequencerController.create_default(with_audio=False)
    controller.set_drum_param("snare", "snap", 0.95)

    restored = controller.reset_drum_param("snare", "snap")

    assert restored == 0.5
    assert controller.project.kit.snare.snap == 0.5


def test_reset_selected_drum_restores_defaults() -> None:
    controller = SequencerController.create_default(with_audio=False)
    controller.set_drum_param("tom", "pitch", 240.0)
    controller.set_drum_param("tom", "decay", 1.2)

    controller.reset_drum_to_defaults("tom")

    assert controller.project.kit.tom.pitch == 130.0
    assert controller.project.kit.tom.decay == 0.40


def test_preview_starts_audio_and_emits_trigger_event() -> None:
    project = default_project("Preview Test")
    sequencer = Sequencer(project)
    captured_events: list[TriggerEvent] = []
    scheduler = StepScheduler(sequencer, event_sink=captured_events.append)
    audio_starts = {"count": 0}

    controller = SequencerController(
        project=project,
        scheduler=scheduler,
        on_start_audio=lambda: audio_starts.__setitem__("count", audio_starts["count"] + 1),
    )

    controller.preview_drum("snare", velocity=0.7, accent=True)

    assert audio_starts["count"] == 1
    assert len(captured_events) == 1
    assert captured_events[0].drum_id == "snare"
    assert captured_events[0].velocity == 0.7
    assert captured_events[0].accent is True


def test_new_project_initializes_valid_state() -> None:
    controller = SequencerController.create_default(with_audio=False)
    controller.new_project("Fresh")

    assert controller.project.name == "Fresh"
    assert len(controller.project.patterns) == 1
    assert controller.project.current_pattern_id in controller.project.patterns
    assert len(controller.project.chain.entries) == 1
    assert controller.get_current_project_path() is None


def test_create_duplicate_rename_pattern_flow() -> None:
    controller = SequencerController.create_default(with_audio=False)
    created = controller.create_pattern(name="Custom", length=24)

    assert created.pattern_id in controller.project.patterns
    assert created.length == 24

    duplicate = controller.duplicate_pattern(created.pattern_id)
    assert duplicate.pattern_id != created.pattern_id
    assert duplicate.tracks["kick"].steps[0].active == created.tracks["kick"].steps[0].active

    controller.rename_pattern(duplicate.pattern_id, "Renamed")
    assert controller.project.patterns[duplicate.pattern_id].name == "Renamed"


def test_delete_pattern_is_blocked_when_last_or_chain_referenced() -> None:
    controller = SequencerController.create_default(with_audio=False)

    with pytest.raises(ValueError):
        controller.delete_pattern("A1")

    created = controller.create_pattern(name="Disposable")
    controller.project.chain.entries.append(ChainEntry(pattern_id=created.pattern_id, repeats=1))

    with pytest.raises(ValueError):
        controller.delete_pattern(created.pattern_id)


def test_set_current_pattern_updates_selection() -> None:
    controller = SequencerController.create_default(with_audio=False)
    target = "B1"
    controller.set_current_pattern(target)

    assert controller.project.current_pattern_id == target
    assert controller.sequencer.transport.state.current_pattern_id == target


def test_chain_entry_crud_and_move_and_repeats() -> None:
    controller = SequencerController.create_default(with_audio=False)

    controller.add_chain_entry("B1", repeats=2)
    assert controller.list_chain_entries()[-1].pattern_id == "B1"

    controller.move_chain_entry(1, 0)
    assert controller.list_chain_entries()[0].pattern_id == "B1"

    controller.set_chain_repeats(0, 3)
    assert controller.list_chain_entries()[0].repeats == 3

    with pytest.raises(ValueError):
        controller.set_chain_repeats(0, 0)

    controller.remove_chain_entry(1)
    assert len(controller.list_chain_entries()) == 1


def test_save_load_roundtrip_through_controller(tmp_path: Path) -> None:
    controller = SequencerController.create_default(with_audio=False)
    controller.create_pattern(name="SavedPattern")
    controller.add_chain_entry(controller.project.current_pattern_id, repeats=2)
    controller.set_drum_param("kick", "drive", 0.72)

    output = tmp_path / "controller-roundtrip.json"
    controller.save_project(str(output))

    loaded_controller = SequencerController.create_default(with_audio=False)
    loaded_controller.load_project(str(output))

    assert loaded_controller.project.name == controller.project.name
    assert loaded_controller.project.patterns.keys() == controller.project.patterns.keys()
    assert loaded_controller.project.chain.entries == controller.project.chain.entries
    assert loaded_controller.project.kit.kick.drive == 0.72


def test_new_project_while_playing_stops_transport_safely() -> None:
    controller = SequencerController.create_default(with_audio=False)
    controller.play_stop_toggle()
    assert controller.sequencer.transport.state.is_playing is True

    controller.new_project("Stopped")

    assert controller.sequencer.transport.state.is_playing is False
    assert controller.project.name == "Stopped"


def test_controller_exposes_diagnostics_payload() -> None:
    controller = SequencerController.create_default(with_audio=False)
    payload = controller.diagnostics()
    assert "transport" in payload
    assert "scheduler" in payload


def test_groove_and_probability_controls_clamp_and_update_state() -> None:
    controller = SequencerController.create_default(with_audio=False)

    controller.set_swing(0.9)
    controller.set_timing_humanize(-0.2)
    controller.set_velocity_humanize(1.5)
    controller.set_step_probability("kick", 0, 2.0)

    groove = controller.get_groove_settings()
    assert groove.swing == 0.5
    assert groove.timing_humanize == 0.0
    assert groove.velocity_humanize == 1.0
    assert controller.get_step("kick", 0).probability == 1.0

    controller.adjust_step_probability("kick", 0, -0.7)
    assert controller.get_step("kick", 0).probability == pytest.approx(0.3)
