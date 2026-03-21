from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Static

from drum_machine.app.controller import SequencerController
from drum_machine.ui.screens.prompt_screen import TextPromptScreen
from drum_machine.ui.widgets.chain_list import ChainList


class ChainScreen(Screen[None]):
    BINDINGS = [
        Binding("up", "cursor_up", show=False),
        Binding("down", "cursor_down", show=False),
        Binding("a", "add_entry", show=False),
        Binding("x", "remove_entry", show=False),
        Binding("delete", "remove_entry", show=False),
        Binding("plus", "increase_repeats", show=False),
        Binding("minus", "decrease_repeats", show=False),
        Binding("u", "move_up", show=False),
        Binding("j", "move_down", show=False),
        Binding("escape", "back", show=False),
        Binding("enter", "back", show=False),
        Binding("q", "quit", show=False),
    ]

    def __init__(self, controller: SequencerController) -> None:
        super().__init__()
        self.controller = controller
        self.selected_index = 0

    def compose(self) -> ComposeResult:
        self.header = Static("Chain Editor")
        self.chain_list = ChainList()
        self.help = Static("Arrows: Select  A: Add  X: Remove  U/J: Move  +/-: Repeats  Enter/Esc: Back")
        self.message = Static("")
        with Vertical():
            yield self.header
            yield self.chain_list
            yield self.help
            yield self.message

    def on_mount(self) -> None:
        self.refresh_view()

    def refresh_view(self) -> None:
        entries = self.controller.list_chain_entries()
        if entries:
            self.selected_index = max(0, min(self.selected_index, len(entries) - 1))
        else:
            self.selected_index = 0
        self.chain_list.update_entries(entries, self.controller.project.patterns, self.selected_index)

    def _set_message(self, text: str) -> None:
        self.message.update(text)

    def action_cursor_up(self) -> None:
        self.selected_index = max(0, self.selected_index - 1)
        self.refresh_view()

    def action_cursor_down(self) -> None:
        self.selected_index = min(len(self.controller.list_chain_entries()) - 1, self.selected_index + 1)
        self.refresh_view()

    def action_add_entry(self) -> None:
        options = self.controller.list_patterns()
        pattern_hint = ", ".join(f"{pattern.pattern_id}:{pattern.name}" for pattern in options)

        def apply_pattern(value: str | None) -> None:
            if value is None:
                return
            pattern_id = value.strip()
            try:
                self.controller.add_chain_entry(pattern_id=pattern_id, repeats=1)
            except Exception as exc:
                self._set_message(f"Add failed: {exc}")
                return
            self.selected_index = len(self.controller.list_chain_entries()) - 1
            self._set_message(f"Added chain entry for {pattern_id}.")
            self.refresh_view()

        self.app.push_screen(TextPromptScreen(f"Pattern ID to add ({pattern_hint}):"), apply_pattern)

    def action_remove_entry(self) -> None:
        try:
            self.controller.remove_chain_entry(self.selected_index)
        except Exception as exc:
            self._set_message(f"Remove blocked: {exc}")
            return
        self._set_message("Removed chain entry.")
        self.refresh_view()

    def action_move_up(self) -> None:
        if self.selected_index == 0:
            return
        self.controller.move_chain_entry(self.selected_index, self.selected_index - 1)
        self.selected_index -= 1
        self.refresh_view()

    def action_move_down(self) -> None:
        if self.selected_index >= len(self.controller.list_chain_entries()) - 1:
            return
        self.controller.move_chain_entry(self.selected_index, self.selected_index + 1)
        self.selected_index += 1
        self.refresh_view()

    def action_increase_repeats(self) -> None:
        entry = self.controller.list_chain_entries()[self.selected_index]
        self.controller.set_chain_repeats(self.selected_index, entry.repeats + 1)
        self.refresh_view()

    def action_decrease_repeats(self) -> None:
        entry = self.controller.list_chain_entries()[self.selected_index]
        try:
            self.controller.set_chain_repeats(self.selected_index, entry.repeats - 1)
        except Exception as exc:
            self._set_message(f"Repeat update blocked: {exc}")
            return
        self.refresh_view()

    def action_back(self) -> None:
        self.app.pop_screen()

    def action_quit(self) -> None:
        self.controller.shutdown()
        self.app.exit()
