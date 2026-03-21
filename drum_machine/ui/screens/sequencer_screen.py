from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Static

from drum_machine.app.controller import SequencerController
from drum_machine.ui.widgets.help_bar import HelpBar
from drum_machine.ui.widgets.step_grid import StepGrid
from drum_machine.ui.screens.chain_screen import ChainScreen
from drum_machine.ui.screens.groove_screen import GrooveScreen
from drum_machine.ui.screens.kit_screen import KitScreen
from drum_machine.ui.screens.pattern_screen import PatternScreen
from drum_machine.ui.screens.project_screen import ProjectScreen
from drum_machine.ui.widgets.transport_bar import TransportBar


class SequencerScreen(Screen[None]):
    BINDINGS = [
        Binding("left", "cursor_left", show=False),
        Binding("right", "cursor_right", show=False),
        Binding("up", "cursor_up", show=False),
        Binding("down", "cursor_down", show=False),
        Binding("space", "toggle_step", show=False),
        Binding("enter", "play_stop", show=False),
        Binding("p", "play_stop", show=False),
        Binding("[", "previous_pattern", show=False),
        Binding("]", "next_pattern", show=False),
        Binding("a", "toggle_accent", show=False),
        Binding("plus", "velocity_up", show=False),
        Binding("minus", "velocity_down", show=False),
        Binding("m", "toggle_mute", show=False),
        Binding("less_than", "page_left", show=False),
        Binding("greater_than", "page_right", show=False),
        Binding("k", "open_kit", show=False),
        Binding("g", "open_groove", show=False),
        Binding("G", "open_project", show=False),
        Binding("o", "open_patterns", show=False),
        Binding("c", "open_chain", show=False),
        Binding("comma", "probability_down", show=False),
        Binding("period", "probability_up", show=False),
        Binding("h", "toggle_help", show=False),
        Binding("question_mark", "toggle_help", show=False),
        Binding("q", "quit", show=False),
    ]

    def __init__(self, controller: SequencerController) -> None:
        super().__init__()
        self.controller = controller
        self.show_help = True
        self.status_message = ""
        self._last_transport_signature: tuple[object, ...] | None = None

    def compose(self) -> ComposeResult:
        self.transport_bar = TransportBar()
        self.step_grid = StepGrid(self.controller)
        self.selection_info = Static("", id="selection-info")
        self.feedback_line = Static("", id="feedback-line")
        self.help_bar = HelpBar()
        with Vertical():
            yield self.transport_bar
            yield self.step_grid
            yield self.selection_info
            yield self.feedback_line
            yield self.help_bar

    def on_mount(self) -> None:
        self.set_interval(0.08, self.refresh_from_controller)
        self.refresh_from_controller()

    def refresh_from_controller(self) -> None:
        snapshot = self.controller.transport_snapshot()
        summary = self.controller.get_project_summary()
        signature = (
            snapshot.pattern_id,
            snapshot.pattern_length,
            snapshot.current_step_index,
            snapshot.is_playing,
            snapshot.bpm,
            summary.dirty,
            self.step_grid.page_start,
            self.step_grid.cursor_row,
            self.step_grid.cursor_col,
        )
        self.transport_bar.update_from_snapshot(snapshot, summary, self.step_grid.page_start, self.step_grid.PAGE_SIZE)
        if signature != self._last_transport_signature:
            self.step_grid.refresh_grid()
            self._last_transport_signature = signature
        self._refresh_selection_info()
        self.help_bar.display = self.show_help
        self.feedback_line.update(self.status_message)

    def _refresh_selection_info(self) -> None:
        step = self.controller.get_step(self.step_grid.selected_drum, self.step_grid.selected_step)
        muted = self.controller.current_pattern.tracks[self.step_grid.selected_drum].muted
        state = "ACTIVE" if step.active else "inactive"
        accent = "ACCENT" if step.accent else "normal"
        muted_text = "MUTED" if muted else "unmuted"
        self.selection_info.update(
            f"Selected {self.step_grid.selected_drum}:{self.step_grid.selected_step + 1:02d} "
            f"| {state} | {accent} | Vel {step.velocity:.2f} | Prob {step.probability:.2f} | {muted_text}"
        )

    def _set_status(self, message: str) -> None:
        self.status_message = message

    def action_cursor_left(self) -> None:
        self.step_grid.move_cursor(0, -1)
        self.refresh_from_controller()

    def action_cursor_right(self) -> None:
        self.step_grid.move_cursor(0, 1)
        self.refresh_from_controller()

    def action_cursor_up(self) -> None:
        self.step_grid.move_cursor(-1, 0)
        self.refresh_from_controller()

    def action_cursor_down(self) -> None:
        self.step_grid.move_cursor(1, 0)
        self.refresh_from_controller()

    def action_toggle_step(self) -> None:
        self.controller.toggle_step(self.step_grid.selected_drum, self.step_grid.selected_step)
        step = self.controller.get_step(self.step_grid.selected_drum, self.step_grid.selected_step)
        self._set_status(
            f"{self.step_grid.selected_drum}:{self.step_grid.selected_step + 1:02d} "
            f"{'enabled' if step.active else 'cleared'}"
        )
        self.refresh_from_controller()

    def action_play_stop(self) -> None:
        self.controller.play_stop_toggle()
        state = self.controller.transport_snapshot().is_playing
        self._set_status("Transport playing." if state else "Transport stopped.")
        self.refresh_from_controller()

    def action_previous_pattern(self) -> None:
        self.controller.previous_pattern()
        self.step_grid.cursor_col = 0
        self.step_grid.page_start = 0
        self._set_status(f"Pattern {self.controller.project.current_pattern_id}")
        self.refresh_from_controller()

    def action_next_pattern(self) -> None:
        self.controller.next_pattern()
        self.step_grid.cursor_col = 0
        self.step_grid.page_start = 0
        self._set_status(f"Pattern {self.controller.project.current_pattern_id}")
        self.refresh_from_controller()

    def action_toggle_accent(self) -> None:
        self.controller.toggle_accent(self.step_grid.selected_drum, self.step_grid.selected_step)
        step = self.controller.get_step(self.step_grid.selected_drum, self.step_grid.selected_step)
        self._set_status(
            f"{self.step_grid.selected_drum}:{self.step_grid.selected_step + 1:02d} "
            f"accent {'on' if step.accent else 'off'}"
        )
        self.refresh_from_controller()

    def action_velocity_up(self) -> None:
        self.controller.adjust_velocity(self.step_grid.selected_drum, self.step_grid.selected_step, 0.05)
        velocity = self.controller.get_step(self.step_grid.selected_drum, self.step_grid.selected_step).velocity
        self._set_status(f"Velocity {velocity:.2f}")
        self.refresh_from_controller()

    def action_velocity_down(self) -> None:
        self.controller.adjust_velocity(self.step_grid.selected_drum, self.step_grid.selected_step, -0.05)
        velocity = self.controller.get_step(self.step_grid.selected_drum, self.step_grid.selected_step).velocity
        self._set_status(f"Velocity {velocity:.2f}")
        self.refresh_from_controller()

    def action_toggle_mute(self) -> None:
        self.controller.toggle_track_mute(self.step_grid.selected_drum)
        muted = self.controller.current_pattern.tracks[self.step_grid.selected_drum].muted
        self._set_status(f"{self.step_grid.selected_drum} {'muted' if muted else 'unmuted'}")
        self.refresh_from_controller()

    def action_page_left(self) -> None:
        self.step_grid.page_shift(-1)
        self._set_status(f"Page {self.step_grid.page_start // self.step_grid.PAGE_SIZE + 1}")
        self.refresh_from_controller()

    def action_page_right(self) -> None:
        self.step_grid.page_shift(1)
        self._set_status(f"Page {self.step_grid.page_start // self.step_grid.PAGE_SIZE + 1}")
        self.refresh_from_controller()


    def action_open_kit(self) -> None:
        self.app.push_screen(KitScreen(self.controller))

    def action_open_project(self) -> None:
        self.app.push_screen(ProjectScreen(self.controller))

    def action_open_groove(self) -> None:
        self.app.push_screen(GrooveScreen(self.controller))

    def action_open_patterns(self) -> None:
        self.app.push_screen(PatternScreen(self.controller))

    def action_open_chain(self) -> None:
        self.app.push_screen(ChainScreen(self.controller))

    def action_probability_down(self) -> None:
        self.controller.adjust_step_probability(self.step_grid.selected_drum, self.step_grid.selected_step, -0.1)
        probability = self.controller.get_step(self.step_grid.selected_drum, self.step_grid.selected_step).probability
        self._set_status(f"Probability {probability:.2f}")
        self.refresh_from_controller()

    def action_probability_up(self) -> None:
        self.controller.adjust_step_probability(self.step_grid.selected_drum, self.step_grid.selected_step, 0.1)
        probability = self.controller.get_step(self.step_grid.selected_drum, self.step_grid.selected_step).probability
        self._set_status(f"Probability {probability:.2f}")
        self.refresh_from_controller()

    def action_toggle_help(self) -> None:
        self.show_help = not self.show_help
        self.help_bar.display = self.show_help

    def action_quit(self) -> None:
        self.controller.shutdown()
        self.app.exit()
