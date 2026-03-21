import asyncio

from drum_machine.app.controller import SequencerController
from drum_machine.ui.textual_app import DrumMachineTextualApp


def test_sequencer_screen_keyboard_flow() -> None:
    async def run() -> None:
        controller = SequencerController.create_default(with_audio=False)
        app = DrumMachineTextualApp(controller)

        async with app.run_test() as pilot:
            screen = app.screen
            assert screen.step_grid.cursor_row == 0
            assert screen.step_grid.cursor_col == 0

            await pilot.press("right")
            assert screen.step_grid.cursor_col == 1

            was_active = controller.get_step("kick", 1).active
            await pilot.press("space")
            assert controller.get_step("kick", 1).active is (not was_active)

            await pilot.press("p")
            assert controller.sequencer.transport.state.is_playing is True

            await pilot.press("]")
            assert controller.project.current_pattern_id == "B1"

            await pilot.press("p")
            assert controller.sequencer.transport.state.is_playing is False

            await pilot.press("q")

    asyncio.run(run())
