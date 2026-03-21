from pathlib import Path

from drum_machine.app.controller import SequencerController
from drum_machine.app.sequencer import Sequencer
from drum_machine.audio.scheduler import StepScheduler, TriggerEvent
from drum_machine.domain.defaults import default_project
from drum_machine.io.project_store import load_project, save_project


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


def test_edited_kit_persists_through_save_load_roundtrip(tmp_path: Path) -> None:
    controller = SequencerController.create_default(with_audio=False)
    controller.set_drum_param("kick", "drive", 0.72)
    controller.set_drum_param("open_hat", "decay", 1.11)

    output = tmp_path / "edited-kit.json"
    save_project(controller.project, output)
    loaded = load_project(output)

    assert loaded.kit.kick.drive == 0.72
    assert loaded.kit.open_hat.decay == 1.11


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
