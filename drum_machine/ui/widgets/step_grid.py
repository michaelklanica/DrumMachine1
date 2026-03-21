from __future__ import annotations

from textual.widgets import Static

from drum_machine.app.controller import SequencerController, TRACK_ORDER

ROW_LABELS = {
    "kick": "KICK",
    "snare": "SNARE",
    "clap": "CLAP",
    "closed_hat": "CHAT",
    "open_hat": "OHAT",
    "cymbal": "CYMB",
    "tom": "TOM",
}


class StepGrid(Static):
    PAGE_SIZE = 16

    def __init__(self, controller: SequencerController) -> None:
        super().__init__("")
        self.controller = controller
        self.cursor_row = 0
        self.cursor_col = 0
        self.page_start = 0

    @property
    def selected_drum(self) -> str:
        return TRACK_ORDER[self.cursor_row]

    @property
    def selected_step(self) -> int:
        return self.cursor_col

    def move_cursor(self, dr: int, dc: int) -> None:
        snapshot = self.controller.transport_snapshot()
        self.cursor_row = min(max(0, self.cursor_row + dr), len(TRACK_ORDER) - 1)
        self.cursor_col = min(max(0, self.cursor_col + dc), snapshot.pattern_length - 1)
        self._ensure_cursor_visible(snapshot.pattern_length)

    def page_shift(self, direction: int) -> None:
        snapshot = self.controller.transport_snapshot()
        max_start = ((snapshot.pattern_length - 1) // self.PAGE_SIZE) * self.PAGE_SIZE
        self.page_start = min(max(0, self.page_start + direction * self.PAGE_SIZE), max_start)
        self.cursor_col = min(max(self.page_start, self.cursor_col), self.page_start + self.PAGE_SIZE - 1)
        self.cursor_col = min(self.cursor_col, snapshot.pattern_length - 1)

    def _ensure_cursor_visible(self, pattern_length: int) -> None:
        self.cursor_col = min(max(0, self.cursor_col), max(0, pattern_length - 1))
        if self.cursor_col < self.page_start:
            self.page_start = (self.cursor_col // self.PAGE_SIZE) * self.PAGE_SIZE
        elif self.cursor_col >= self.page_start + self.PAGE_SIZE:
            self.page_start = (self.cursor_col // self.PAGE_SIZE) * self.PAGE_SIZE

        max_start = ((pattern_length - 1) // self.PAGE_SIZE) * self.PAGE_SIZE
        self.page_start = min(self.page_start, max_start)

    def render_grid(self) -> str:
        snapshot = self.controller.transport_snapshot()
        self._ensure_cursor_visible(snapshot.pattern_length)
        end = min(snapshot.pattern_length, self.page_start + self.PAGE_SIZE)
        visible_steps = list(range(self.page_start, end))
        lines = [
            "      " + " ".join(f"{(idx + 1):02d}" for idx in visible_steps),
            "",
        ]

        for row_idx, drum_id in enumerate(TRACK_ORDER):
            track = self.controller.current_pattern.tracks[drum_id]
            label = f"[bold]{ROW_LABELS[drum_id]:<5}[/bold]"
            if track.muted:
                label = f"[dim]{ROW_LABELS[drum_id]:<5}[/dim]"
            row = [label]
            for step_idx in visible_steps:
                step = track.steps[step_idx]
                symbol = "·"
                step_style = "dim"
                if step.active and step.accent:
                    symbol = "A"
                    step_style = "bold magenta"
                elif step.active:
                    symbol = "■"
                    step_style = "bold cyan"
                elif step.probability < 1.0:
                    symbol = "◦"
                    step_style = "bright_black"

                style_open = f"[{step_style}]"
                style_close = f"[/{step_style}]"
                if track.muted:
                    style_open, style_close = "[dim]", "[/dim]"
                if step_idx == snapshot.current_step_index and snapshot.is_playing:
                    style_open, style_close = "[on rgb(40,40,40)]", "[/on rgb(40,40,40)]"
                if row_idx == self.cursor_row and step_idx == self.cursor_col:
                    style_open, style_close = "[bold black on yellow]", "[/bold black on yellow]"
                    symbol = f"[{symbol}]"
                else:
                    symbol = f" {symbol} "
                row.append(f"{style_open}{symbol}{style_close}")
            lines.append(" ".join(row))
        return "\n".join(lines)

    def refresh_grid(self) -> None:
        self.update(self.render_grid())
