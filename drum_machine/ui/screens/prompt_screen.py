from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Static


class TextPromptScreen(ModalScreen[str | None]):
    BINDINGS = [
        Binding("escape", "cancel", "Cancel"),
    ]

    def __init__(self, title: str, placeholder: str = "", initial_value: str = "") -> None:
        super().__init__()
        self._title = title
        self._placeholder = placeholder
        self._initial_value = initial_value

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Static(self._title)
            self.input = Input(value=self._initial_value, placeholder=self._placeholder)
            yield self.input
            yield Static("Enter: confirm | Esc: cancel")

    def on_mount(self) -> None:
        self.input.focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        self.dismiss(event.value)

    def action_cancel(self) -> None:
        self.dismiss(None)
