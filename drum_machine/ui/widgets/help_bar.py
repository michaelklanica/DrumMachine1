from textual.widgets import Static


HELP_TEXT = (
    "Move←↑↓→  Space Toggle  A Accent  +/- Vel  ,/. Prob  M Mute  </> Page  "
    "Enter/P Play  [/] Pattern  K Kit  g Groove  G Project  O Patterns  C Chain  H/? Help  Q Quit"
)


class HelpBar(Static):
    def __init__(self) -> None:
        super().__init__(HELP_TEXT, markup=False)
