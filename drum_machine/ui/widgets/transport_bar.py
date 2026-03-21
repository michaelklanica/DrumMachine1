from __future__ import annotations

from textual.widgets import Static

from drum_machine.app.controller import TransportSnapshot


class TransportBar(Static):
    def update_from_snapshot(self, snapshot: TransportSnapshot) -> None:
        state = "PLAY" if snapshot.is_playing else "STOP"
        groove = snapshot.groove
        self.update(
            f"{snapshot.project_name} | Pattern {snapshot.pattern_id} ({snapshot.pattern_name}) "
            f"| BPM {snapshot.bpm:.1f} | {state} | Step {snapshot.current_step_index + 1}/{snapshot.pattern_length} "
            f"| Swing {groove.swing:.2f} TH {groove.timing_humanize:.2f} VH {groove.velocity_humanize:.2f}"
        )
