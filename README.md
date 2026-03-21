# DrumMachine1

DrumMachine1 is a Linux-first Python terminal drum machine scaffold inspired by the Arturia DrumBrute Impact workflow.

## Current scope (Phase 7)

- Typed domain model for projects, patterns, chains, and drum parameters
- Versioned human-readable JSON persistence
- Sequencer step extraction with velocity/accent/mute handling
- Lookahead scheduler that advances deterministic 1/16 timing
- Thread-safe scheduler → audio `TriggerEvent` contract
- Synth voices for: kick, snare, clap, closed_hat, open_hat, cymbal, tom
- Audio engine voice instantiation + overlap mixing + voice cleanup
- Textual sequencer screen with transport, editable step grid, and playback state
- **New:** Textual kit editor screen for live drum parameter editing and preview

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

### 3) Launch the Textual UI

```bash
python -m drum_machine.main --ui
```

(Equivalent default command: `python -m drum_machine.main`.)

### 4) Open the kit editor

1. Launch the UI with one of the commands above.
2. From the sequencer screen, press `k`.
3. Edit parameters with the key bindings listed below.
4. Press `Enter` or `Esc` to return to the sequencer.

### 5) Run tests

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
- `k`: open kit editor
- `h` or `?`: toggle help footer
- `q`: quit

## Kit editor key controls

- `Up` / `Down`: select drum voice
- `Ctrl+Up` / `Ctrl+Down` or `j` / `k` or `w` / `s`: select parameter
- `Left` / `Right` or `-` / `=`: fine decrement/increment
- `Shift+Left` / `Shift+Right` or `_` / `+`: coarse decrement/increment
- `Tab` / `Shift+Tab` or `[` / `]`: previous/next drum voice
- `r`: reset selected parameter to default
- `R`: reset selected drum to default parameters
- `Space`: preview selected drum with current parameters
- `Enter` or `Esc`: return to sequencer screen
- `h` or `?`: toggle kit help footer
- `q`: quit

## Notes

- Parameter edits are applied to project kit state immediately.
- Future triggers use the updated kit parameters; already-active voices keep their trigger-time settings.
- Pattern switching is immediate to the selected pattern and playback continues from step 1 of that pattern.
- MVP remains synth-only.
- MIDI and sample playback are intentionally not implemented yet.
- Linux audio playback requires PortAudio available for `sounddevice`.
