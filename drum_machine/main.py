from __future__ import annotations

import argparse
import time

from drum_machine.app.sequencer import Sequencer
from drum_machine.app.transport import Transport
from drum_machine.audio.scheduler import EventQueue, StepScheduler
from drum_machine.domain.defaults import default_project
from drum_machine.domain.models import Project


def _seed_multidrum_pattern() -> tuple["Project", float]:
    project = default_project("Multi-Drum Demo")
    pattern = project.patterns[project.current_pattern_id]

    for step in (0, 4, 8, 12):
        pattern.tracks["kick"].steps[step].active = True
        pattern.tracks["kick"].steps[step].accent = step in (0, 8)

    for step in (4, 12):
        pattern.tracks["snare"].steps[step].active = True
        pattern.tracks["snare"].steps[step].velocity = 0.95

    for step in (3, 7, 11, 15):
        pattern.tracks["clap"].steps[step].active = True
        pattern.tracks["clap"].steps[step].velocity = 0.75

    for step in range(16):
        if step % 2 == 0:
            pattern.tracks["closed_hat"].steps[step].active = True
            pattern.tracks["closed_hat"].steps[step].velocity = 0.55

    for step in (2, 10):
        pattern.tracks["open_hat"].steps[step].active = True
        pattern.tracks["open_hat"].steps[step].velocity = 0.70

    pattern.tracks["cymbal"].steps[0].active = True
    pattern.tracks["cymbal"].steps[0].velocity = 0.6

    for step in (6, 14):
        pattern.tracks["tom"].steps[step].active = True
        pattern.tracks["tom"].steps[step].velocity = 0.8

    return project, 8.0


def run_demo(duration_seconds: float = 8.0) -> None:
    project, default_seconds = _seed_multidrum_pattern()
    if duration_seconds <= 0:
        duration_seconds = default_seconds

    transport = Transport(bpm=project.bpm)
    sequencer = Sequencer(project, transport=transport)
    event_queue = EventQueue()
    scheduler = StepScheduler(sequencer, event_queue)

    try:
        from drum_machine.audio.engine import AudioEngine
    except OSError as exc:
        raise RuntimeError("sounddevice requires PortAudio on this system") from exc

    engine = AudioEngine(project)
    scheduler.seed(0.0)
    scheduler.schedule_until(duration_seconds + 0.5)
    for event in event_queue.pop_due(duration_seconds + 0.5):
        engine.enqueue_event(event)

    print(f"Playing multi-drum demo for {duration_seconds:.1f}s...")
    engine.start()
    try:
        time.sleep(duration_seconds)
    finally:
        engine.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="DrumMachine1 demo entrypoint")
    parser.add_argument("--demo", action="store_true", help="run multi-drum audio demo")
    parser.add_argument("--seconds", type=float, default=8.0, help="demo duration in seconds")
    args = parser.parse_args()

    if args.demo:
        try:
            run_demo(duration_seconds=args.seconds)
        except RuntimeError as exc:
            print(f"Demo unavailable: {exc}")
    else:
        print("No full TUI yet. Run `python -m drum_machine.main --demo` for the multi-drum demo.")


if __name__ == "__main__":
    main()
