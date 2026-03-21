import asyncio

from drum_machine.app.controller import SequencerController
from drum_machine.ui.screens.chain_screen import ChainScreen
from drum_machine.ui.screens.groove_screen import GrooveScreen
from drum_machine.ui.screens.kit_screen import KitScreen
from drum_machine.ui.screens.pattern_screen import PatternScreen
from drum_machine.ui.screens.project_screen import ProjectScreen
from drum_machine.ui.screens.sequencer_screen import SequencerScreen
from drum_machine.ui.textual_app import DrumMachineTextualApp
from drum_machine.ui.widgets.step_grid import StepGrid


def test_sequencer_screen_keyboard_flow() -> None:
    async def run() -> None:
        controller = SequencerController.create_default(with_audio=False)
        app = DrumMachineTextualApp(controller)

        async with app.run_test() as pilot:
            screen = app.screen
            assert isinstance(screen, SequencerScreen)
            assert screen.step_grid.cursor_row == 0
            assert screen.step_grid.cursor_col == 0
            assert "Selected kick:01" in str(screen.selection_info.content)

            await pilot.press("right")
            assert screen.step_grid.cursor_col == 1
            assert "Selected kick:02" in str(screen.selection_info.content)

            was_active = controller.get_step("kick", 1).active
            await pilot.press("space")
            assert controller.get_step("kick", 1).active is (not was_active)
            feedback = str(screen.feedback_line.content)
            assert "enabled" in feedback or "cleared" in feedback

            await pilot.press("p")
            assert controller.sequencer.transport.state.is_playing is True
            assert "PLAY" in str(screen.transport_bar.content)

            await pilot.press("]")
            assert controller.project.current_pattern_id == "B1"
            assert "Pattern B1" in str(screen.feedback_line.content)

            await pilot.press("p")
            assert controller.sequencer.transport.state.is_playing is False

            await pilot.press("q")

    asyncio.run(run())


def test_kit_screen_navigation_and_parameter_editing() -> None:
    async def run() -> None:
        controller = SequencerController.create_default(with_audio=False)
        app = DrumMachineTextualApp(controller)

        async with app.run_test() as pilot:
            assert isinstance(app.screen, SequencerScreen)

            await pilot.press("k")
            assert isinstance(app.screen, KitScreen)
            kit_screen = app.screen

            initial_pitch = controller.project.kit.kick.pitch
            await pilot.press("right")
            assert controller.project.kit.kick.pitch > initial_pitch

            await pilot.press("shift+right")
            assert controller.project.kit.kick.pitch >= initial_pitch + 6.0

            await pilot.press("tab")
            assert kit_screen.selected_drum == "snare"

            await pilot.press("j")
            await pilot.press("equals")
            assert controller.project.kit.snare.noise_mix > 0.6

            await pilot.press("up")
            assert kit_screen.selected_drum == "kick"
            await pilot.press("down")
            assert kit_screen.selected_drum == "snare"

            await pilot.press("ctrl+down")
            await pilot.press("r")
            assert controller.project.kit.snare.noise_mix == 0.6

            await pilot.press("j")
            snap_before = controller.project.kit.snare.snap
            await pilot.press("minus")
            assert controller.project.kit.snare.snap < snap_before

            await pilot.press("R")
            assert controller.project.kit.snare.tone == 0.5
            assert controller.project.kit.snare.level == 0.85

            await pilot.press("enter")
            assert isinstance(app.screen, SequencerScreen)

            await pilot.press("q")

    asyncio.run(run())


def test_project_pattern_chain_screens_render_and_update_state() -> None:
    async def run() -> None:
        controller = SequencerController.create_default(with_audio=False)
        app = DrumMachineTextualApp(controller)

        async with app.run_test() as pilot:
            await pilot.press("g")
            assert isinstance(app.screen, GrooveScreen)
            await pilot.press("escape")

            await pilot.press("G")
            assert isinstance(app.screen, ProjectScreen)
            await pilot.press("escape")

            await pilot.press("o")
            assert isinstance(app.screen, PatternScreen)
            before_count = len(controller.project.patterns)
            await pilot.press("n")
            assert len(controller.project.patterns) == before_count + 1
            await pilot.press("enter")
            await pilot.press("escape")

            await pilot.press("c")
            assert isinstance(app.screen, ChainScreen)
            before_repeats = controller.project.chain.entries[0].repeats
            await pilot.press("plus")
            assert controller.project.chain.entries[0].repeats == before_repeats + 1
            await pilot.press("minus")
            assert controller.project.chain.entries[0].repeats == before_repeats
            await pilot.press("escape")

            assert isinstance(app.screen, SequencerScreen)
            await pilot.press("q")

    asyncio.run(run())


def test_repeated_screen_switches_keep_ui_stable() -> None:
    async def run() -> None:
        controller = SequencerController.create_default(with_audio=False)
        app = DrumMachineTextualApp(controller)
        async with app.run_test() as pilot:
            for _ in range(3):
                await pilot.press("o")
                assert isinstance(app.screen, PatternScreen)
                await pilot.press("escape")
                await pilot.press("c")
                assert isinstance(app.screen, ChainScreen)
                await pilot.press("escape")
                await pilot.press("G")
                assert isinstance(app.screen, ProjectScreen)
                await pilot.press("escape")
            assert isinstance(app.screen, SequencerScreen)
            await pilot.press("q")

    asyncio.run(run())


def test_step_probability_and_groove_controls_edit_state() -> None:
    async def run() -> None:
        controller = SequencerController.create_default(with_audio=False)
        app = DrumMachineTextualApp(controller)
        async with app.run_test() as pilot:
            await pilot.press("period")
            assert controller.get_step("kick", 0).probability == 1.0
            await pilot.press("comma")
            assert controller.get_step("kick", 0).probability == 0.9

            await pilot.press("g")
            assert isinstance(app.screen, GrooveScreen)
            await pilot.press("right")
            assert controller.project.groove.swing == 0.02
            await pilot.press("down")
            await pilot.press("right")
            assert controller.project.groove.timing_humanize == 0.05
            await pilot.press("escape")
            await pilot.press("q")

    asyncio.run(run())


def test_step_grid_render_encodes_active_accent_selected_and_probability() -> None:
    controller = SequencerController.create_default(with_audio=False)
    grid = StepGrid(controller)
    step_0 = controller.get_step("kick", 0)
    step_1 = controller.get_step("kick", 1)
    step_0.active = True
    step_0.accent = True
    step_1.active = False
    step_1.probability = 0.5
    grid.cursor_row = 0
    grid.cursor_col = 0
    rendered = grid.render_grid()
    assert "A" in rendered
    assert "◦" in rendered
    assert "[A]" in rendered
