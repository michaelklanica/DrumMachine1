from __future__ import annotations

from textual.widgets import Static

from drum_machine.app.controller import ProjectSummary


class ProjectStatus(Static):
    def update_from_summary(self, summary: ProjectSummary) -> None:
        dirty = "*" if summary.dirty else ""
        path_text = summary.path or "(unsaved)"
        self.update(
            f"Project: {summary.name}{dirty}\n"
            f"Path: {path_text}\n"
            f"Patterns: {summary.pattern_count} | Chain Entries: {summary.chain_entry_count}"
        )
