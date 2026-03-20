from textual.containers import Center
from textual.screen import Screen

from drum_machine.ui.widgets.status_panel import StatusPanel


class MainScreen(Screen[None]):
    def compose(self):
        with Center():
            yield StatusPanel()
