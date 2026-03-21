import numpy as np

from drum_machine.app.sequencer import Sequencer
from drum_machine.audio.engine import AudioEngine
from drum_machine.audio.scheduler import EventQueue, ScheduledEvent, StepScheduler
from drum_machine.audio.synths.clap import ClapVoice
from drum_machine.audio.synths.cymbal import CymbalVoice
from drum_machine.audio.synths.factory import create_voice
from drum_machine.audio.synths.hats import ClosedHatVoice, OpenHatVoice
from drum_machine.audio.synths.kick import KickVoice
from drum_machine.audio.synths.snare import SnareVoice
from drum_machine.audio.synths.tom import TomVoice
from drum_machine.domain.defaults import SUPPORTED_DRUM_IDS, default_project
from drum_machine.domain.models import SnareParams, TomParams


def _render_until_finished(voice: object, frames: int = 128, max_iters: int = 2000) -> int:
    for idx in range(max_iters):
        voice.render(frames)
        if voice.finished:
            return idx + 1
    raise AssertionError("voice did not finish")


def test_all_voices_render_shape_and_finish() -> None:
    project = default_project()
    voices = [
        KickVoice(project.kit.kick, velocity=1.0, accent=False, sample_rate=48_000),
        SnareVoice(project.kit.snare, velocity=0.9, accent=False, sample_rate=48_000),
        ClapVoice(project.kit.clap, velocity=0.8, accent=True, sample_rate=48_000),
        ClosedHatVoice(project.kit.closed_hat, velocity=0.7, accent=False, sample_rate=48_000),
        OpenHatVoice(project.kit.open_hat, velocity=0.8, accent=False, sample_rate=48_000),
        CymbalVoice(project.kit.cymbal, velocity=0.8, accent=True, sample_rate=48_000),
        TomVoice(project.kit.tom, velocity=1.0, accent=False, sample_rate=48_000),
    ]

    for voice in voices:
        chunk = voice.render(256)
        assert isinstance(chunk, np.ndarray)
        assert chunk.shape == (256,)
        assert chunk.dtype == np.float32
        _render_until_finished(voice)
        assert voice.finished is True


def test_decay_and_pitch_parameters_affect_observable_output() -> None:
    sr = 48_000

    short_snare = SnareVoice(SnareParams(decay=0.08), velocity=1.0, accent=False, sample_rate=sr)
    long_snare = SnareVoice(SnareParams(decay=0.60), velocity=1.0, accent=False, sample_rate=sr)
    short_iters = _render_until_finished(short_snare)
    long_iters = _render_until_finished(long_snare)
    assert long_iters > short_iters

    low_tom = TomVoice(TomParams(pitch=95.0), velocity=1.0, accent=False, sample_rate=sr)
    high_tom = TomVoice(TomParams(pitch=220.0), velocity=1.0, accent=False, sample_rate=sr)
    low = low_tom.render(512)
    high = high_tom.render(512)
    assert not np.allclose(low, high)


def test_voice_factory_dispatches_all_supported_drums() -> None:
    project = default_project()
    expected = {
        "kick": KickVoice,
        "snare": SnareVoice,
        "clap": ClapVoice,
        "closed_hat": ClosedHatVoice,
        "open_hat": OpenHatVoice,
        "cymbal": CymbalVoice,
        "tom": TomVoice,
    }

    for drum_id in SUPPORTED_DRUM_IDS:
        event = ScheduledEvent(0.0, drum_id, velocity=1.0, accent=False)
        voice = create_voice(event, project, sample_rate=48_000)
        assert isinstance(voice, expected[drum_id])


def test_engine_accepts_all_drum_events_without_crashing() -> None:
    project = default_project()
    engine = AudioEngine(project, sample_rate=48_000, block_size=256)

    for idx, drum_id in enumerate(SUPPORTED_DRUM_IDS):
        engine.enqueue_event(
            ScheduledEvent(
                time_seconds=idx * 0.01,
                drum_id=drum_id,
                velocity=0.9,
                accent=False,
            )
        )

    out = np.zeros((256, 1), dtype=np.float32)
    for _ in range(20):
        engine._callback(out, 256, None, None)

    assert np.max(np.abs(out[:, 0])) > 0.0
    assert engine.voice_mixer.active_voice_count >= 0


def test_scheduler_and_engine_integration_for_multidrum_sequence() -> None:
    project = default_project()
    pid = project.current_pattern_id
    pattern = project.patterns[pid]

    for idx, drum_id in enumerate(SUPPORTED_DRUM_IDS):
        pattern.tracks[drum_id].steps[(idx * 2) % pattern.length].active = True
        pattern.tracks[drum_id].steps[(idx * 2) % pattern.length].velocity = 0.7

    seq = Sequencer(project)
    queue = EventQueue()
    scheduler = StepScheduler(seq, queue)
    scheduler.seed(0.0)
    scheduler.schedule_until(2.0)

    engine = AudioEngine(project, sample_rate=48_000, block_size=256)
    for event in queue.pop_due(2.0):
        engine.enqueue_event(event)

    out = np.zeros((256, 1), dtype=np.float32)
    for _ in range(32):
        engine._callback(out, 256, None, None)

    assert np.max(np.abs(out[:, 0])) > 0.0


def test_event_queue_push_and_drain() -> None:
    q = EventQueue()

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
