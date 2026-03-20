from textual.widgets import Static


class StatusPanel(Static):
    def __init__(self) -> None:
        super().__init__(
            "DrumMachine1 scaffold loaded.\n"
            "Next: transport wiring, step editor, and voice expansion."
        )
