from textual.widgets import Static

KIT_HELP_TEXT = (
    "Up/Down: Drum  Ctrl+Up/Down or J/K or W/S: Param  Left/Right or -/=: Fine -/+  "
    "Shift+Left/Right or _/+: Coarse -/+  "
    "Tab/Shift+Tab or [/]: Drum  r: Reset Param  R: Reset Drum  "
    "Space: Preview  Enter/Esc: Back  h/?: Help  q: Quit"
)


class KitHelpBar(Static):
    def __init__(self) -> None:
        super().__init__(KIT_HELP_TEXT, markup=False)
