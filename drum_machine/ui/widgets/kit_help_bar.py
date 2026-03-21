from textual.widgets import Static

KIT_HELP_TEXT = (
    "Up/Down: Drum  Ctrl+Up/Down or J/K: Param  Left/Right: Fine -/+  Shift+Left/Right: Coarse -/+  "
    "Tab/Shift+Tab or [/]: Drum  r: Reset Param  R: Reset Drum  "
    "Space: Preview  Enter/Esc: Back  h/?: Help  q: Quit"
)


class KitHelpBar(Static):
    def __init__(self) -> None:
        super().__init__(KIT_HELP_TEXT, markup=False)
