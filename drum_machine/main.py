from __future__ import annotations

import argparse
import time

from drum_machine.app.sequencer import Sequencer
from drum_machine.app.transport import Transport
from drum_machine.audio.scheduler import EventQueue, StepScheduler
from drum_machine.domain.defaults import default_project


def run_kick_demo(duration_seconds: float = 6.0) -> None:
    project = default_project("Kick Demo")
    pattern = project.patterns[project.current_pattern_id]
    for step in (0, 4, 8, 12):
        pattern.tracks["kick"].steps[step].active = True
        pattern.tracks["kick"].steps[step].velocity = 1.0
        pattern.tracks["kick"].steps[step].accent = step in (0, 8)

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

    print(f"Playing kick demo for {duration_seconds:.1f}s...")
    engine.start()
    try:
        time.sleep(duration_seconds)
    finally:
        engine.stop()


def main() -> None:
    parser = argparse.ArgumentParser(description="DrumMachine1 demo entrypoint")
    parser.add_argument("--demo", action="store_true", help="run kick-only audio demo")
    parser.add_argument("--seconds", type=float, default=6.0, help="demo duration in seconds")
    args = parser.parse_args()

    if args.demo:
        try:
            run_kick_demo(duration_seconds=args.seconds)
        except RuntimeError as exc:
            print(f"Demo unavailable: {exc}")
    else:
        print("No full TUI yet. Run `python -m drum_machine.main --demo` for the kick demo.")


if __name__ == "__main__":
    main()
