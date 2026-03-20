from textual.app import App

from drum_machine.ui.screens.main_screen import MainScreen


class DrumMachineApp(App[None]):
    TITLE = "DrumMachine1"
    SUB_TITLE = "Synth-first terminal groovebox scaffold"

    def on_mount(self) -> None:
        self.push_screen(MainScreen())
