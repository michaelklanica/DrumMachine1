# DrumMachine1

DrumMachine1 is a Linux-first Python terminal drum machine scaffold inspired by the Arturia DrumBrute Impact workflow. This repository provides a clean baseline architecture for a synth-only MVP with room to expand into richer sequencing and hardware integration.

## Current scope

- Terminal UI via [Textual](https://github.com/Textualize/textual)
- Audio infrastructure via `sounddevice` + `numpy`
- Human-readable JSON project format
- Fixed 1/16 step grid
- Variable pattern length up to 64 steps
- Multiple patterns with chain definitions
- Planned voices: kick, snare, clap, closed hat, open hat, cymbal, tom

## Quick start

### 1) Create and activate a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
```

### 2) Install dependencies

```bash
pip install -e .[dev]
```

### 3) Run the app

```bash
python -m drum_machine.main
```

### 4) Run tests

```bash
pytest
```

## Notes

- MVP is intentionally synth-only.
- MIDI and sample playback are intentionally not implemented yet.
- The UI is currently a lightweight placeholder while sequencing/audio architecture is established.
