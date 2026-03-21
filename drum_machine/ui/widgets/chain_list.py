from __future__ import annotations

from textual.widgets import Static

from drum_machine.domain.models import ChainEntry, Pattern


class ChainList(Static):
    def update_entries(
        self,
        entries: list[ChainEntry],
        patterns: dict[str, Pattern],
        selected_index: int,
    ) -> None:
        if not entries:
            self.update("(chain is empty)")
            return

        lines: list[str] = []
        for index, entry in enumerate(entries):
            pointer = ">" if index == selected_index else " "
            pattern = patterns.get(entry.pattern_id)
            pattern_name = pattern.name if pattern else "<missing>"
            lines.append(
                f"{pointer} {index:02d} | {pattern_name} [{entry.pattern_id}] | repeats={entry.repeats}"
            )
        self.update("\n".join(lines))
