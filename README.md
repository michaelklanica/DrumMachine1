# DrumMachine1

DrumMachine1 is a Linux-first Python terminal drum machine scaffold inspired by the Arturia DrumBrute Impact workflow.

## Current scope (Phase 10 groove layer)

- Typed domain model for projects, patterns, chains, and drum parameters
- Versioned JSON project persistence (save/load)
- Sequencer core + scheduler + synth audio engine wiring
- Seven synth drum voices: kick, snare, clap, closed_hat, open_hat, cymbal, tom
- Textual sequencer UI with step editing, transport, and kit editor
- **Project workflow UI:** new/save/load project management screen
- **Pattern workflow UI:** create/duplicate/rename/delete/switch patterns
- **Chain workflow UI:** add/remove/reorder entries and edit repeats
- Scheduler/audio diagnostics hooks for timing lag and queue pressure
- Improved transport/audio lifecycle cleanup for repeated play/stop cycles
- Groove layer: global swing, step probability, timing/velocity humanization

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

(Default also works: `python -m drum_machine.main`.)

Debug mode (optional):

```bash
python -m drum_machine.main --ui --debug
```

### 4) Run tests

```bash
pytest
```

## Manual stability checklist (Phase 9)

1. `python -m drum_machine.main --ui`
2. Start playback (`Enter` or `p`) and leave running for a few minutes.
3. Toggle steps during playback (`Space`), adjust velocity/accent.
4. Open kit editor (`k`) and edit drum params during playback.
5. Switch patterns (`[`/`]`) and verify playhead remains stable.
6. Open project/pattern/chain screens (`g`/`o`/`c`) and navigate repeatedly.
7. Save and load a project from the project screen.
8. Stop and restart playback multiple times.
9. Quit with `q` and confirm clean exit.

## Manual groove checklist (Phase 10)

1. `python -m drum_machine.main --ui`
2. Program a straight closed-hat pattern.
3. Open groove screen (`g`) and raise swing to `~0.20`.
4. Lower a snare step probability with `,` and confirm intermittent hits.
5. Raise timing/velocity humanize slightly and confirm stable playback.
6. Save project from project screen (`G`) and reload it.
7. Confirm groove/probability values are preserved.
8. Set swing + humanize back to zero and probability to `1.0` for deterministic playback.

## Sequencer screen key controls

- `Arrow keys`: move cursor in step grid
- `Space`: toggle active step
- `Enter` or `p`: play/stop transport
- `[` / `]`: previous/next pattern
- `a`: toggle accent on selected step
- `+` / `-`: adjust selected step velocity
- `,` / `.`: decrease/increase selected step probability
- `m`: mute/unmute selected track
- `<` / `>`: move 16-step page window
- `k`: open kit editor
- `g`: open groove settings
- `G`: open project manager
- `o`: open pattern manager
- `c`: open chain editor
- `h` or `?`: toggle help footer
- `q`: quit app

### Sequencer UI flow (refined)

- Top transport bar now keeps **play/stop**, **BPM**, **project dirty state**, **pattern**, **step page range**, and a compact **chain preview** visible.
- Grid uses clearer state symbols:
  - `·` inactive
  - `■` active
  - `A` accented
  - `◦` probability-reduced inactive step
  - selected cell is bracketed and highlighted
- Below the grid:
  - selection inspector shows track/step, state, velocity, probability, and mute status
  - lightweight feedback line reports recent actions (toggle, mute, velocity/probability edits, pattern/page changes)

## Groove screen (from sequencer: `g`)

- `Up` / `Down`: select groove parameter
- `Left` / `Right` (or `-` / `=`): adjust selected parameter
- Parameters:
  - `swing` in `0.0..0.5` (odd 1/16 steps delayed)
  - `timing_humanize` in `0.0..1.0` (maps to up to ~10ms jitter)
  - `velocity_humanize` in `0.0..1.0` (small bounded velocity jitter)

Deterministic mode: with `swing=0.0`, `timing_humanize=0.0`, `velocity_humanize=0.0`, and step probability `1.0`, scheduling remains deterministic.

## Project manager (from sequencer: `G`)

- `n`: create new project (name prompt)
- `s`: save project (path prompt)
- `l`: load project (path prompt)
- `Enter` / `Esc`: return to sequencer

Path workflow is intentionally simple: type a JSON path and press `Enter`.

## Pattern manager (from sequencer: `o`)

- `Up` / `Down`: select pattern row
- `n`: create pattern (defaults to current length)
- `d`: duplicate selected pattern
- `r`: rename selected pattern
- `x` or `Delete`: delete selected pattern (safely blocked if invalid)
- `Enter`: set selected pattern as current
- `Esc`: return

## Chain editor (from sequencer: `c`)

- `Up` / `Down`: select chain row
- `a`: add entry (prompt for pattern ID)
- `x` or `Delete`: remove selected entry (last entry is protected)
- `u` / `j`: move selected entry up/down
- `+` / `-`: increase/decrease repeats (`>= 1`)
- `Enter` / `Esc`: return

## Safety behavior notes

- New/load project stops transport first, rebinds scheduler/sequencer state, and resets queued audio events.
- Pattern switching via pattern manager stops transport first before switching.
- Pattern deletion is blocked when:
  - it is the last remaining pattern, or
  - it is referenced in the chain.
- Save/load errors are shown in-screen and do not replace current in-memory project.

## Notes

- MVP remains synth-only.
- MIDI and sample playback are intentionally out of scope.
- Linux audio playback requires PortAudio for `sounddevice`.
