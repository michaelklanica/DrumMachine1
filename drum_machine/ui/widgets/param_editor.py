from __future__ import annotations

from textual.widgets import Static


class ParamEditor(Static):
    def render_params(
        self,
        params: list[tuple[str, str, float]],
        selected_param_index: int,
    ) -> str:
        lines = ["[b]Parameters[/b]"]
        for idx, (_field_name, label, value) in enumerate(params):
            line = f"{label:<10} {value:>6.3f}"
            if idx == selected_param_index:
                lines.append(f"[bold yellow]> {line}[/bold yellow]")
            else:
                lines.append(f"  {line}")
        return "\n".join(lines)

    def update_params(self, params: list[tuple[str, str, float]], selected_param_index: int) -> None:
        self.update(self.render_params(params, selected_param_index))
