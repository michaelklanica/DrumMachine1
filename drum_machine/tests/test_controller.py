from drum_machine.app.controller import SequencerController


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
