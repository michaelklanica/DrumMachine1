from __future__ import annotations

from textual.widgets import Static

from drum_machine.app.controller import ProjectSummary, TransportSnapshot


class TransportBar(Static):
    def update_from_snapshot(
        self,
        snapshot: TransportSnapshot,
        summary: ProjectSummary,
        page_start: int,
        page_size: int,
    ) -> None:
        state = "PLAY" if snapshot.is_playing else "STOP"
        dirty = "*" if summary.dirty else ""
        page_end = min(snapshot.pattern_length, page_start + page_size)
        chain_text = "→".join(entry.pattern_id for entry in snapshot.chain_entries[:4])
        if len(snapshot.chain_entries) > 4:
            chain_text = f"{chain_text}…"
        if not chain_text:
            chain_text = "(empty)"
        groove = snapshot.groove
        self.update(
            f"{state} | BPM {snapshot.bpm:.1f} | Project {summary.name}{dirty} "
            f"| Pattern {snapshot.pattern_id} ({snapshot.pattern_name}) "
            f"| Steps {page_start + 1:02d}-{page_end:02d}/{snapshot.pattern_length:02d} "
            f"| Chain {chain_text} "
            f"| Step {snapshot.current_step_index + 1}/{snapshot.pattern_length} "
            f"| Swing {groove.swing:.2f} TH {groove.timing_humanize:.2f} VH {groove.velocity_humanize:.2f}"
        )
