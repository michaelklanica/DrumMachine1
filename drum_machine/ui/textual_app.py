from __future__ import annotations

from textual.app import App

from drum_machine.app.controller import SequencerController
from drum_machine.ui.screens.sequencer_screen import SequencerScreen


class DrumMachineTextualApp(App[None]):
    TITLE = "DrumMachine1"
    SUB_TITLE = "Phase 8 Project + Pattern + Chain Workflow"

    def __init__(self, controller: SequencerController) -> None:
        super().__init__()
        self.controller = controller

    def on_mount(self) -> None:
        self.push_screen(SequencerScreen(self.controller))

    def on_unmount(self) -> None:
        self.controller.shutdown()
