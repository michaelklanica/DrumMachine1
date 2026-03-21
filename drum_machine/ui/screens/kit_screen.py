from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Static

from drum_machine.app.controller import SequencerController, TRACK_ORDER
from drum_machine.domain.kit_params import DRUM_LABELS, get_param_spec
from drum_machine.ui.widgets.drum_selector import DrumSelector
from drum_machine.ui.widgets.kit_help_bar import KitHelpBar
from drum_machine.ui.widgets.param_editor import ParamEditor


class KitScreen(Screen[None]):
    BINDINGS = [
        Binding("up", "drum_up", show=False),
        Binding("down", "drum_down", show=False),
        Binding("ctrl+up", "param_up", show=False),
        Binding("ctrl+down", "param_down", show=False),
        Binding("k", "param_up", show=False),
        Binding("j", "param_down", show=False),
        Binding("w", "param_up", show=False),
        Binding("s", "param_down", show=False),
        Binding("left", "decrease", show=False),
        Binding("right", "increase", show=False),
        Binding("minus", "decrease", show=False),
        Binding("equals", "increase", show=False),
        Binding("shift+left", "decrease_coarse", show=False),
        Binding("shift+right", "increase_coarse", show=False),
        Binding("underscore", "decrease_coarse", show=False),
        Binding("plus", "increase_coarse", show=False),
        Binding("tab", "next_drum", show=False),
        Binding("shift+tab", "previous_drum", show=False),
        Binding("]", "next_drum", show=False),
        Binding("[", "previous_drum", show=False),
        Binding("r", "reset_param", show=False),
        Binding("R", "reset_drum", show=False),
        Binding("space", "preview", show=False),
        Binding("escape", "back", show=False),
        Binding("enter", "back", show=False),
        Binding("h", "toggle_help", show=False),
        Binding("question_mark", "toggle_help", show=False),
        Binding("q", "quit", show=False),
    ]

    def __init__(self, controller: SequencerController) -> None:
        super().__init__()
        self.controller = controller
        self.selected_drum_index = 0
        self.selected_param_index = 0
        self.show_help = True

    @property
    def selected_drum(self) -> str:
        return TRACK_ORDER[self.selected_drum_index]

    @property
    def drum_entries(self) -> list[tuple[str, str]]:
        return [(drum_id, DRUM_LABELS[drum_id]) for drum_id in TRACK_ORDER]

    def compose(self) -> ComposeResult:
        self.header = Static()
        self.hint = Static("Kit editor: edit drum synth parameters used by future hits.")
        self.drum_selector = DrumSelector()
        self.param_editor = ParamEditor()
        self.help_bar = KitHelpBar()
        with Vertical():
            yield self.header
            yield self.hint
            yield self.drum_selector
            yield self.param_editor
            yield self.help_bar

    def on_mount(self) -> None:
        self.set_interval(0.05, self.refresh_view)
        self.refresh_view()

    def refresh_view(self) -> None:
        snapshot = self.controller.transport_snapshot()
        state = "PLAY" if snapshot.is_playing else "STOP"
        self.header.update(
            f"{snapshot.project_name} | Pattern {snapshot.pattern_id} ({snapshot.pattern_name}) | "
            f"{state} | Drum {DRUM_LABELS[self.selected_drum]}"
        )

        params = self.controller.get_selected_drum_params(self.selected_drum)
        if params:
            self.selected_param_index = min(self.selected_param_index, len(params) - 1)
        else:
            self.selected_param_index = 0
        selected_label = params[self.selected_param_index][1] if params else "N/A"
        selected_value = params[self.selected_param_index][2] if params else 0.0
        self.hint.update(
            "Kit editor: edit drum synth parameters used by future hits. "
            f"Selected param: {selected_label}={selected_value:.3f}"
        )

        self.drum_selector.update_selector(self.drum_entries, self.selected_drum)
        self.param_editor.update_params(params, self.selected_param_index)
        self.help_bar.display = self.show_help

    def _current_param_name(self) -> str:
        params = self.controller.get_selected_drum_params(self.selected_drum)
        return params[self.selected_param_index][0]

    def action_param_up(self) -> None:
        self.selected_param_index = max(0, self.selected_param_index - 1)
        self.refresh_view()

    def action_param_down(self) -> None:
        params = self.controller.get_selected_drum_params(self.selected_drum)
        self.selected_param_index = min(len(params) - 1, self.selected_param_index + 1)
        self.refresh_view()

    def action_drum_up(self) -> None:
        self._switch_drum(-1)

    def action_drum_down(self) -> None:
        self._switch_drum(1)

    def _adjust_selected_param(self, direction: float, coarse: bool = False) -> None:
        drum_id = self.selected_drum
        param_name = self._current_param_name()
        spec = get_param_spec(drum_id, param_name)
        step = spec.coarse_step if coarse else spec.fine_step
        self.controller.adjust_drum_param(drum_id, param_name, step * direction)
        self.refresh_view()

    def action_decrease(self) -> None:
        self._adjust_selected_param(-1.0)

    def action_increase(self) -> None:
        self._adjust_selected_param(1.0)

    def action_decrease_coarse(self) -> None:
        self._adjust_selected_param(-1.0, coarse=True)

    def action_increase_coarse(self) -> None:
        self._adjust_selected_param(1.0, coarse=True)

    def _switch_drum(self, direction: int) -> None:
        self.selected_drum_index = (self.selected_drum_index + direction) % len(TRACK_ORDER)
        self.selected_param_index = 0
        self.refresh_view()

    def action_next_drum(self) -> None:
        self._switch_drum(1)

    def action_previous_drum(self) -> None:
        self._switch_drum(-1)

    def action_reset_param(self) -> None:
        self.controller.reset_drum_param(self.selected_drum, self._current_param_name())
        self.refresh_view()

    def action_reset_drum(self) -> None:
        self.controller.reset_drum_to_defaults(self.selected_drum)
        self.refresh_view()

    def action_preview(self) -> None:
        self.controller.preview_drum(self.selected_drum)

    def action_back(self) -> None:
        self.app.pop_screen()

    def action_toggle_help(self) -> None:
        self.show_help = not self.show_help
        self.help_bar.display = self.show_help

    def action_quit(self) -> None:
        self.controller.shutdown()
        self.app.exit()
