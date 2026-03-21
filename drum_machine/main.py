from __future__ import annotations

import argparse
import logging
import time

from drum_machine.app.controller import SequencerController
from drum_machine.app.sequencer import Sequencer
from drum_machine.app.transport import Transport
from drum_machine.audio.scheduler import StepScheduler
from drum_machine.domain.defaults import default_empty_pattern, default_project
from drum_machine.domain.models import ChainEntry
from drum_machine.ui.textual_app import DrumMachineTextualApp


def _build_phase5_demo_project() -> tuple[object, float]:
    project = default_project("Phase 5 Sequencer Demo")
    pattern_a = project.patterns[project.current_pattern_id]

    pattern_b = default_empty_pattern(pattern_id="B1", name="Pattern B1", length=16)
    project.patterns[pattern_b.pattern_id] = pattern_b

    # Pattern A
    for step in (0, 4, 8, 12):
        pattern_a.tracks["kick"].steps[step].active = True
    for step in (4, 12):
        pattern_a.tracks["snare"].steps[step].active = True
        pattern_a.tracks["snare"].steps[step].velocity = 0.95
    for step in range(pattern_a.length):
        pattern_a.tracks["closed_hat"].steps[step].active = True
        pattern_a.tracks["closed_hat"].steps[step].velocity = 0.5 if step % 2 else 0.65
    pattern_a.tracks["clap"].steps[12].active = True
    pattern_a.tracks["open_hat"].steps[15].active = True
    pattern_a.tracks["tom"].steps[10].active = True
    pattern_a.tracks["cymbal"].steps[0].active = True

    # Pattern B variation
    for step in (0, 3, 8, 11, 14):
        pattern_b.tracks["kick"].steps[step].active = True
    for step in (4, 12):
        pattern_b.tracks["snare"].steps[step].active = True
    for step in (2, 6, 10, 14):
        pattern_b.tracks["tom"].steps[step].active = True
        pattern_b.tracks["tom"].steps[step].velocity = 0.75
    for step in range(pattern_b.length):
        pattern_b.tracks["closed_hat"].steps[step].active = True
        pattern_b.tracks["closed_hat"].steps[step].velocity = 0.45
    pattern_b.tracks["clap"].steps[12].active = True
    pattern_b.tracks["open_hat"].steps[7].active = True

    project.chain.entries = [
        ChainEntry(pattern_id=pattern_a.pattern_id, repeats=2),
        ChainEntry(pattern_id=pattern_b.pattern_id, repeats=2),
    ]
    project.current_pattern_id = pattern_a.pattern_id
    return project, 12.0


def run_demo(duration_seconds: float = 12.0) -> None:
    project, default_seconds = _build_phase5_demo_project()
    if duration_seconds <= 0:
        duration_seconds = default_seconds

    transport = Transport(bpm=project.bpm)
    sequencer = Sequencer(project, transport=transport)

    try:
        from drum_machine.audio.engine import AudioEngine
    except OSError as exc:
        raise RuntimeError("sounddevice requires PortAudio on this system") from exc

    engine = AudioEngine(project)
    scheduler = StepScheduler(sequencer, event_sink=engine.enqueue_event)

    print(f"Playing Phase 5 demo for {duration_seconds:.1f}s. Press Ctrl+C to stop.")
    engine.start()
    scheduler.start()
    try:
        time.sleep(duration_seconds)
    finally:
        scheduler.stop()
        engine.stop()


def run_ui() -> None:
    try:
        controller = SequencerController.create_default(with_audio=True)
    except OSError as exc:
        print(f"Audio unavailable ({exc}). Launching UI without playback audio output.")
        controller = SequencerController.create_default(with_audio=False)

    app = DrumMachineTextualApp(controller)
    app.run()


def main() -> None:
    parser = argparse.ArgumentParser(description="DrumMachine1 entrypoint")
    parser.add_argument("--demo", action="store_true", help="run phase-5 sequencer-driven audio demo")
    parser.add_argument("--ui", action="store_true", help="launch phase-8 Textual sequencer UI")
    parser.add_argument("--seconds", type=float, default=12.0, help="demo duration in seconds")
    parser.add_argument("--debug", action="store_true", help="enable debug logging and diagnostics warnings")
    args = parser.parse_args()
    if args.debug:
        logging.basicConfig(
            level=logging.DEBUG,
            format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
        )

    if args.demo:
        try:
            run_demo(duration_seconds=args.seconds)
        except RuntimeError as exc:
            print(f"Demo unavailable: {exc}")
        return

    if args.ui or not args.demo:
        run_ui()


if __name__ == "__main__":
    main()
