# DrumMachine1

DrumMachine1 is a Linux-first Python terminal drum machine scaffold inspired by the Arturia DrumBrute Impact workflow.

## Current scope (Phases 1–3)

- Typed domain model for projects, patterns, chains, and drum parameters
- Versioned human-readable JSON persistence
- Deterministic sequencer core at fixed 1/16 resolution
- Minimal audio vertical slice with event queue + kick synth voice
- Placeholder Textual UI (full TUI intentionally deferred)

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

### 3) Run the kick demo

```bash
python -m drum_machine.main --demo --seconds 6
```

### 4) Run tests

```bash
pytest
```

## Notes

- MVP is synth-only.
- MIDI and sample playback are intentionally not implemented yet.
- Only the kick voice is implemented in the audio engine vertical slice.
