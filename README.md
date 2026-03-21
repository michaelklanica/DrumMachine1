# DrumMachine1

DrumMachine1 is a Linux-first Python terminal drum machine scaffold inspired by the Arturia DrumBrute Impact workflow.

## Current scope (Phase 6)

- Typed domain model for projects, patterns, chains, and drum parameters
- Versioned human-readable JSON persistence
- Sequencer step extraction with velocity/accent/mute handling
- Lookahead scheduler that advances deterministic 1/16 timing
- Thread-safe scheduler → audio `TriggerEvent` contract
- Synth voices for: kick, snare, clap, closed_hat, open_hat, cymbal, tom
- Audio engine voice instantiation + overlap mixing + voice cleanup
- Minimal Textual sequencer screen with transport, editable step grid, and playback state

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

### 3) Launch the Phase 6 Textual sequencer UI

```bash
python -m drum_machine.main
```

Optional explicit UI flag:

```bash
python -m drum_machine.main --ui
```

Legacy non-UI audio demo remains available:

```bash
python -m drum_machine.main --demo --seconds 12
```

### 4) Run tests

```bash
pytest
```

## Sequencer key controls

- `Arrow keys`: move cursor in grid
- `Space`: toggle active step
- `Enter` or `p`: start/stop transport
- `[` / `]`: previous/next pattern
- `a`: toggle accent on selected step
- `+` / `-`: adjust selected step velocity
- `m`: mute/unmute selected track
- `<` / `>`: move 16-step page window for long patterns
- `h` or `?`: toggle help footer
- `q`: quit

## Notes

- Pattern switching is immediate to the selected pattern and playback continues from step 1 of that pattern.
- The playhead display mirrors transport/scheduler state; UI does not drive timing.
- MVP remains synth-only.
- MIDI and sample playback are intentionally not implemented yet.
- Linux audio playback requires PortAudio available for `sounddevice`.
