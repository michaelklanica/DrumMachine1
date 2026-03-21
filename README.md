# DrumMachine1

DrumMachine1 is a Linux-first Python terminal drum machine scaffold inspired by the Arturia DrumBrute Impact workflow.

## Current scope (Phase 4)

- Typed domain model for projects, patterns, chains, and drum parameters
- Versioned human-readable JSON persistence
- Deterministic sequencer core at fixed 1/16 resolution
- Audio vertical slice with event queue + synthesized drum voices
- Implemented voices: kick, snare, clap, closed hat, open hat, cymbal, tom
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

### 3) Run the multi-drum demo

```bash
python -m drum_machine.main --demo --seconds 8
```

### 4) Run tests

```bash
pytest
```

## Notes

- MVP is synth-only.
- MIDI and sample playback are intentionally not implemented yet.
- The demo loop now exercises all seven MVP drum voices.
