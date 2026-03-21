from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Static

from drum_machine.app.controller import SequencerController
from drum_machine.ui.screens.prompt_screen import TextPromptScreen
from drum_machine.ui.widgets.pattern_list import PatternList


class PatternScreen(Screen[None]):
    BINDINGS = [
        Binding("up", "cursor_up", show=False),
        Binding("down", "cursor_down", show=False),
        Binding("n", "new_pattern", show=False),
        Binding("d", "duplicate_pattern", show=False),
        Binding("r", "rename_pattern", show=False),
        Binding("x", "delete_pattern", show=False),
        Binding("delete", "delete_pattern", show=False),
        Binding("enter", "activate_pattern", show=False),
        Binding("escape", "back", show=False),
        Binding("q", "quit", show=False),
    ]

    def __init__(self, controller: SequencerController) -> None:
        super().__init__()
        self.controller = controller
        self.selected_index = 0

    def compose(self) -> ComposeResult:
        self.header = Static("Pattern Manager")
        self.patterns = PatternList()
        self.help = Static("Arrows: Select  Enter: Activate  N: New  D: Duplicate  R: Rename  X: Delete")
        self.message = Static("")
        with Vertical():
            yield self.header
            yield self.patterns
            yield self.help
            yield self.message

    def on_mount(self) -> None:
        self.refresh_view()

    def refresh_view(self) -> None:
        all_patterns = self.controller.list_patterns()
        if all_patterns:
            self.selected_index = max(0, min(self.selected_index, len(all_patterns) - 1))
        else:
            self.selected_index = 0
        self.patterns.update_patterns(all_patterns, self.selected_index, self.controller.project.current_pattern_id)

    def _selected_pattern_id(self) -> str:
        return self.controller.list_patterns()[self.selected_index].pattern_id

    def _set_message(self, text: str) -> None:
        self.message.update(text)

    def action_cursor_up(self) -> None:
        self.selected_index = max(0, self.selected_index - 1)
        self.refresh_view()

    def action_cursor_down(self) -> None:
        self.selected_index = min(len(self.controller.list_patterns()) - 1, self.selected_index + 1)
        self.refresh_view()

    def action_new_pattern(self) -> None:
        self.controller.create_pattern()
        self.selected_index = len(self.controller.list_patterns()) - 1
        self._set_message("Created pattern.")
        self.refresh_view()

    def action_duplicate_pattern(self) -> None:
        duplicate = self.controller.duplicate_pattern(self._selected_pattern_id())
        ids = [pattern.pattern_id for pattern in self.controller.list_patterns()]
        self.selected_index = ids.index(duplicate.pattern_id)
        self._set_message("Duplicated pattern.")
        self.refresh_view()

    def action_rename_pattern(self) -> None:
        pattern = self.controller.list_patterns()[self.selected_index]

        def apply_name(value: str | None) -> None:
            if value is None:
                return
            try:
                self.controller.rename_pattern(pattern.pattern_id, value)
            except Exception as exc:
                self._set_message(f"Rename failed: {exc}")
                return
            self._set_message("Renamed pattern.")
            self.refresh_view()

        self.app.push_screen(TextPromptScreen("New pattern name:", initial_value=pattern.name), apply_name)

    def action_delete_pattern(self) -> None:
        try:
            self.controller.delete_pattern(self._selected_pattern_id())
        except Exception as exc:
            self._set_message(f"Delete blocked: {exc}")
            return
        self._set_message("Deleted pattern.")
        self.refresh_view()

    def action_activate_pattern(self) -> None:
        self.controller.set_current_pattern(self._selected_pattern_id())
        self._set_message("Current pattern updated.")
        self.refresh_view()

    def action_back(self) -> None:
        self.app.pop_screen()

    def action_quit(self) -> None:
        self.controller.shutdown()
        self.app.exit()
