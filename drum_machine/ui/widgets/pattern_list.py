from __future__ import annotations

from textual.widgets import Static

from drum_machine.domain.models import Pattern


class PatternList(Static):
    def update_patterns(self, patterns: list[Pattern], selected_index: int, current_pattern_id: str) -> None:
        if not patterns:
            self.update("(no patterns)")
            return

        lines: list[str] = []
        for index, pattern in enumerate(patterns):
            pointer = ">" if index == selected_index else " "
            current = "*" if pattern.pattern_id == current_pattern_id else " "
            lines.append(
                f"{pointer}{current} {index + 1:02d}. {pattern.name} "
                f"[{pattern.pattern_id}] len={pattern.length}"
            )
        self.update("\n".join(lines))
