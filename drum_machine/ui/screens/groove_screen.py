from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Static

from drum_machine.app.controller import SequencerController


class GrooveScreen(Screen[None]):
    BINDINGS = [
        Binding("up", "param_up", show=False),
        Binding("down", "param_down", show=False),
        Binding("left", "decrease", show=False),
        Binding("right", "increase", show=False),
        Binding("minus", "decrease", show=False),
        Binding("equals", "increase", show=False),
        Binding("escape", "back", show=False),
        Binding("enter", "back", show=False),
        Binding("q", "quit", show=False),
    ]

    PARAMS = ("swing", "timing_humanize", "velocity_humanize")
    LABELS = {
        "swing": "Swing (0.0 - 0.5)",
        "timing_humanize": "Timing Humanize (0.0 - 1.0 => up to 10ms)",
        "velocity_humanize": "Velocity Humanize (0.0 - 1.0)",
    }

    def __init__(self, controller: SequencerController) -> None:
        super().__init__()
        self.controller = controller
        self.selected_index = 0

    def compose(self) -> ComposeResult:
        self.header = Static("Groove Settings")
        self.body = Static("")
        self.help = Static("Up/Down: Select  Left/Right: Adjust  Enter/Esc: Back")
        with Vertical():
            yield self.header
            yield self.body
            yield self.help

    def on_mount(self) -> None:
        self.refresh_view()

    def refresh_view(self) -> None:
        groove = self.controller.get_groove_settings()
        lines = []
        for idx, key in enumerate(self.PARAMS):
            selected = ">" if idx == self.selected_index else " "
            value = getattr(groove, key)
            lines.append(f"{selected} {self.LABELS[key]}: {value:.3f}")
        lines.append("")
        lines.append("Disabled defaults are deterministic: swing=0, timing=0, velocity=0.")
        self.body.update("\n".join(lines))

    def action_param_up(self) -> None:
        self.selected_index = max(0, self.selected_index - 1)
        self.refresh_view()

    def action_param_down(self) -> None:
        self.selected_index = min(len(self.PARAMS) - 1, self.selected_index + 1)
        self.refresh_view()

    def action_decrease(self) -> None:
        self._adjust(-1.0)

    def action_increase(self) -> None:
        self._adjust(1.0)

    def _adjust(self, direction: float) -> None:
        key = self.PARAMS[self.selected_index]
        groove = self.controller.get_groove_settings()
        if key == "swing":
            self.controller.set_swing(groove.swing + (0.02 * direction))
        elif key == "timing_humanize":
            self.controller.set_timing_humanize(groove.timing_humanize + (0.05 * direction))
        else:
            self.controller.set_velocity_humanize(groove.velocity_humanize + (0.05 * direction))
        self.refresh_view()

    def action_back(self) -> None:
        self.app.pop_screen()

    def action_quit(self) -> None:
        self.controller.shutdown()
        self.app.exit()
