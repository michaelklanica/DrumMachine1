from textual.widgets import Static


HELP_TEXT = (
    "Arrows: Move  Space: Toggle  Enter/P: Play/Stop  [ and ]: Pattern  "
    "A: Accent  +/-: Velocity  ,/.: Probability  M: Mute Track  </>: Step Page  "
    "K: Kit  g: Groove  G: Project  O: Patterns  C: Chain  Q: Quit"
)


class HelpBar(Static):
    def __init__(self) -> None:
        super().__init__(HELP_TEXT, markup=False)
