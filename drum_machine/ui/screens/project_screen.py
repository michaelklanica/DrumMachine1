from __future__ import annotations

from pathlib import Path

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Vertical
from textual.screen import Screen
from textual.widgets import Static

from drum_machine.app.controller import SequencerController
from drum_machine.ui.screens.prompt_screen import TextPromptScreen
from drum_machine.ui.widgets.project_status import ProjectStatus


class ProjectScreen(Screen[None]):
    BINDINGS = [
        Binding("n", "new_project", show=False),
        Binding("s", "save_project", show=False),
        Binding("l", "load_project", show=False),
        Binding("escape", "back", show=False),
        Binding("enter", "back", show=False),
        Binding("q", "quit", show=False),
    ]

    def __init__(self, controller: SequencerController) -> None:
        super().__init__()
        self.controller = controller

    def compose(self) -> ComposeResult:
        self.header = Static("Project Manager")
        self.project_status = ProjectStatus()
        self.help = Static("N: New  S: Save  L: Load  Enter/Esc: Back")
        self.message = Static("")
        with Vertical():
            yield self.header
            yield self.project_status
            yield self.help
            yield self.message

    def on_mount(self) -> None:
        self.refresh_view()

    def refresh_view(self) -> None:
        self.project_status.update_from_summary(self.controller.get_project_summary())

    def _set_message(self, text: str) -> None:
        self.message.update(text)

    def action_new_project(self) -> None:
        def apply_name(value: str | None) -> None:
            if value is None:
                return
            self.controller.new_project(value.strip() or None)
            self._set_message("Created new project.")
            self.refresh_view()

        self.app.push_screen(TextPromptScreen("New project name (blank for default):"), apply_name)

    def action_save_project(self) -> None:
        current = self.controller.get_current_project_path() or "projects/session.json"

        def apply_path(value: str | None) -> None:
            if value is None:
                return
            try:
                saved = self.controller.save_project(value)
            except Exception as exc:  # pragma: no cover - user feedback path
                self._set_message(f"Save failed: {exc}")
                return
            self._set_message(f"Saved project to {saved}")
            self.refresh_view()

        self.app.push_screen(TextPromptScreen("Save path:", placeholder="projects/my-song.json", initial_value=current), apply_path)

    def action_load_project(self) -> None:
        current = self.controller.get_current_project_path() or str(Path("projects") / "sample_project.json")

        def apply_path(value: str | None) -> None:
            if value is None:
                return
            try:
                self.controller.load_project(value)
            except Exception as exc:
                self._set_message(f"Load failed: {exc}")
                return
            self._set_message(f"Loaded project from {value}")
            self.refresh_view()

        self.app.push_screen(TextPromptScreen("Load path:", placeholder="projects/sample_project.json", initial_value=current), apply_path)

    def action_back(self) -> None:
        self.app.pop_screen()

    def action_quit(self) -> None:
        self.controller.shutdown()
        self.app.exit()
