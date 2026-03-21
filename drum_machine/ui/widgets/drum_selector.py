from __future__ import annotations

from textual.widgets import Static


class DrumSelector(Static):
    def render_selector(self, drums: list[tuple[str, str]], selected_drum: str) -> str:
        lines = ["[b]Drums[/b]"]
        for drum_id, label in drums:
            if drum_id == selected_drum:
                lines.append(f"[bold yellow]> {label:<4}[/bold yellow]")
            else:
                lines.append(f"  {label:<4}")
        return "\n".join(lines)

    def update_selector(self, drums: list[tuple[str, str]], selected_drum: str) -> None:
        self.update(self.render_selector(drums, selected_drum))
