import numpy as np

from drum_machine.app.sequencer import Sequencer
from drum_machine.audio.scheduler import EventQueue, StepScheduler
from drum_machine.audio.synths.kick import KickVoice
from drum_machine.domain.defaults import default_project


def test_kick_voice_render_shape_and_finish() -> None:
    project = default_project()
    voice = KickVoice(project.kit.kick, velocity=1.0, accent=False, sample_rate=48_000)

    chunk = voice.render(256)
    assert isinstance(chunk, np.ndarray)
    assert chunk.shape == (256,)

    for _ in range(500):
        voice.render(128)
        if voice.finished:
            break
    assert voice.finished is True


def test_event_queue_push_and_drain() -> None:
    q = EventQueue()
    from drum_machine.audio.scheduler import ScheduledEvent

    q.push(ScheduledEvent(0.1, "kick", 1.0, False))
    q.push(ScheduledEvent(0.3, "kick", 1.0, True))

    due = q.pop_due(0.2)
    assert len(due) == 1
    assert len(q) == 1


def test_scheduler_emits_expected_kick_triggers() -> None:
    project = default_project()
    pid = project.current_pattern_id
    kick_steps = project.patterns[pid].tracks["kick"].steps
    kick_steps[0].active = True
    kick_steps[4].active = True
    kick_steps[8].active = True
    kick_steps[12].active = True

    seq = Sequencer(project)
    queue = EventQueue()
    scheduler = StepScheduler(seq, queue)
    scheduler.seed(0.0)

    scheduler.schedule_until(2.0)
    due = queue.pop_due(2.0)
    kick_events = [e for e in due if e.drum_id == "kick"]
    assert len(kick_events) >= 4
