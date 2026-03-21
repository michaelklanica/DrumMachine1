# DrumMachine1

DrumMachine1 is a Linux-first Python drum machine scaffold inspired by the Arturia DrumBrute Impact workflow.

## Current scope (Phase 5)

- Typed domain model for projects, patterns, chains, and drum parameters
- Versioned human-readable JSON persistence
- Sequencer step extraction with velocity/accent/mute handling
- Lookahead scheduler that advances deterministic 1/16 timing
- Thread-safe scheduler → audio `TriggerEvent` contract
- Synth voices for: kick, snare, clap, closed_hat, open_hat, cymbal, tom
- Audio engine voice instantiation + overlap mixing + voice cleanup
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

### 3) Run the Phase 5 playback demo

```bash
python -m drum_machine.main --demo --seconds 12
```

### 4) Run tests

```bash
pytest
```

## Notes

- MVP is synth-only.
- MIDI and sample playback are intentionally not implemented yet.
- Linux audio playback requires PortAudio available for `sounddevice`.
