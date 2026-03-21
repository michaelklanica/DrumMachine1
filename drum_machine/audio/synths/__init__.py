from drum_machine.audio.synths.clap import ClapVoice
from drum_machine.audio.synths.cymbal import CymbalVoice
from drum_machine.audio.synths.factory import create_voice
from drum_machine.audio.synths.hats import ClosedHatVoice, OpenHatVoice
from drum_machine.audio.synths.kick import KickVoice
from drum_machine.audio.synths.snare import SnareVoice
from drum_machine.audio.synths.tom import TomVoice

__all__ = [
    "KickVoice",
    "SnareVoice",
    "ClapVoice",
    "ClosedHatVoice",
    "OpenHatVoice",
    "CymbalVoice",
    "TomVoice",
    "create_voice",
]
