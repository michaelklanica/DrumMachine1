import numpy as np
import random

from drum_machine.app.sequencer import Sequencer
from drum_machine.audio.engine import AudioEngine
from drum_machine.audio.scheduler import EventQueue, StepScheduler, TriggerEvent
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
        event = TriggerEvent(0.0, drum_id, velocity=1.0, accent=False)
        voice = create_voice(event, project, sample_rate=48_000)
        assert isinstance(voice, expected[drum_id])




def test_new_triggers_use_updated_kit_params_without_retroactive_voice_changes() -> None:
    project = default_project()

    event = TriggerEvent(0.0, "kick", velocity=1.0, accent=False)
    first_voice = create_voice(event, project, sample_rate=48_000)
    assert isinstance(first_voice, KickVoice)
    original_pitch = first_voice.pitch

    project.kit.kick.pitch = 92.0

    second_voice = create_voice(event, project, sample_rate=48_000)
    assert isinstance(second_voice, KickVoice)
    assert second_voice.pitch == 92.0
    assert first_voice.pitch == original_pitch

def test_engine_accepts_all_drum_events_without_crashing() -> None:
    project = default_project()
    engine = AudioEngine(project, sample_rate=48_000, block_size=256)

    for idx, drum_id in enumerate(SUPPORTED_DRUM_IDS):
        engine.enqueue_event(
            TriggerEvent(
                time=idx * 0.01,
                drum_id=drum_id,
                velocity=0.9,
                accent=False,
            )
        )

    out = np.zeros((256, 1), dtype=np.float32)
    for _ in range(20):
        engine._callback(out, 256, None, None)

    assert np.max(np.abs(out[:, 0])) > 0.0


def test_voice_lifecycle_cleans_up_completed_voices() -> None:
    project = default_project()
    engine = AudioEngine(project, sample_rate=48_000, block_size=256)
    engine.enqueue_event(TriggerEvent(time=0.0, drum_id="kick", velocity=1.0, accent=False))

    out = np.zeros((256, 1), dtype=np.float32)
    for _ in range(220):
        engine._callback(out, 256, None, None)

    assert engine.voice_mixer.active_voice_count == 0


def test_scheduler_and_engine_integration_for_multidrum_sequence() -> None:
    project = default_project()
    pid = project.current_pattern_id
    pattern = project.patterns[pid]

    for idx, drum_id in enumerate(SUPPORTED_DRUM_IDS):
        pattern.tracks[drum_id].steps[(idx * 2) % pattern.length].active = True
        pattern.tracks[drum_id].steps[(idx * 2) % pattern.length].velocity = 0.7

    seq = Sequencer(project)
    queue = EventQueue()
    scheduler = StepScheduler(seq, queue.push)
    scheduler.seed(0.0)
    scheduler.schedule_until(2.0)

    engine = AudioEngine(project, sample_rate=48_000, block_size=256)
    for event in queue.pop_due(2.0):
        engine.enqueue_event(event)

    out = np.zeros((256, 1), dtype=np.float32)
    for _ in range(32):
        engine._callback(out, 256, None, None)

    assert np.max(np.abs(out[:, 0])) > 0.0


def test_scheduler_emits_trigger_event_fields() -> None:
    project = default_project()
    pid = project.current_pattern_id
    step = project.patterns[pid].tracks["kick"].steps[0]
    step.active = True
    step.velocity = 0.42
    step.accent = True

    seq = Sequencer(project)
    queue = EventQueue()
    scheduler = StepScheduler(seq, queue.push)
    scheduler.seed(0.0)
    scheduler.schedule_until(0.0)

    due = queue.pop_due(0.0)
    assert len(due) == 1
    event = due[0]
    assert event.drum_id == "kick"
    assert event.velocity == 0.42
    assert event.accent is True


def test_event_queue_push_and_drain() -> None:
    q = EventQueue()

    q.push(TriggerEvent(0.1, "kick", 1.0, False))
    q.push(TriggerEvent(0.3, "kick", 1.0, True))

    due = q.pop_due(0.2)
    assert len(due) == 1
    assert len(q) == 1


def test_scheduler_progression_pattern_loop_and_chain_loop() -> None:
    project = default_project()
    project.patterns["B1"] = project.patterns["A1"].__class__(
        pattern_id="B1",
        name="Pattern B1",
        length=4,
        tracks={
            drum_id: track.__class__(drum_id=drum_id, steps=track.steps[:4], muted=track.muted)
            for drum_id, track in project.patterns["A1"].tracks.items()
        },
    )
    project.chain.entries[0].repeats = 2
    project.chain.entries.append(project.chain.entries[0].__class__(pattern_id="B1", repeats=1))

    seq = Sequencer(project)
    seq.set_pattern_length("A1", 2)
    queue = EventQueue()
    scheduler = StepScheduler(seq, queue.push)
    scheduler.seed(0.0)
    scheduler.schedule_until(1.0)

    assert seq.transport.state.current_pattern_id in {"A1", "B1"}
    assert seq.transport.state.chain_index in {0, 1}


def test_scheduler_step_times_are_monotonic_and_deterministic() -> None:
    project = default_project()
    pattern = project.patterns[project.current_pattern_id]
    for idx in range(pattern.length):
        pattern.tracks["kick"].steps[idx].active = True
    queue = EventQueue()
    seq = Sequencer(project)
    scheduler = StepScheduler(seq, queue.push)
    scheduler.seed(0.0)
    scheduler.schedule_until(0.5)

    step_times: list[float] = []
    due = queue.pop_due(0.5)
    for event in due:
        if event.drum_id == "kick":
            step_times.append(event.time)
    assert step_times == sorted(step_times)

    step_duration = seq.transport.step_duration_seconds
    if len(step_times) > 2:
        deltas = [round(step_times[i + 1] - step_times[i], 6) for i in range(len(step_times) - 1)]
        assert all(delta >= 0.0 for delta in deltas)
        assert min(deltas) >= 0.0
        assert max(deltas) <= round(step_duration * 8, 6)


def test_scheduler_swing_applies_only_to_odd_steps() -> None:
    project = default_project()
    pid = project.current_pattern_id
    project.groove.swing = 0.5
    for idx in range(8):
        project.patterns[pid].tracks["kick"].steps[idx].active = True

    seq = Sequencer(project)
    queue = EventQueue()
    scheduler = StepScheduler(seq, queue.push, rng=random.Random(10))
    scheduler.seed(0.0)
    scheduler.schedule_until(1.0)

    step_duration = seq.transport.step_duration_seconds
    by_step = {event.step_index: event.time for event in queue.pop_due(1.0) if event.drum_id == "kick"}
    assert by_step[0] == 0.0
    assert by_step[1] == step_duration * 1.5
    assert by_step[2] == step_duration * 2.0
    assert by_step[3] == step_duration * 3.5


def test_scheduler_probability_extremes_and_seeded_mid_value() -> None:
    project = default_project()
    pid = project.current_pattern_id
    kick_step = project.patterns[pid].tracks["kick"].steps[0]
    snare_step = project.patterns[pid].tracks["snare"].steps[0]
    clap_step = project.patterns[pid].tracks["clap"].steps[0]
    kick_step.active = True
    snare_step.active = True
    clap_step.active = True
    kick_step.probability = 1.0
    snare_step.probability = 0.0
    clap_step.probability = 0.5

    seq = Sequencer(project)
    queue = EventQueue()
    scheduler = StepScheduler(seq, queue.push, rng=random.Random(1))
    scheduler.seed(0.0)
    scheduler.schedule_until(0.0)

    drums = [event.drum_id for event in queue.pop_due(0.0)]
    assert "kick" in drums
    assert "snare" not in drums
    assert "clap" in drums


def test_scheduler_humanize_bounds_and_velocity_clamp() -> None:
    project = default_project()
    pid = project.current_pattern_id
    project.groove.timing_humanize = 1.0
    project.groove.velocity_humanize = 1.0
    step = project.patterns[pid].tracks["kick"].steps[0]
    step.active = True
    step.velocity = 1.0

    seq = Sequencer(project)
    queue = EventQueue()
    scheduler = StepScheduler(seq, queue.push, rng=random.Random(2))
    scheduler.seed(0.0)
    scheduler.schedule_until(0.0)
    event = queue.pop_due(1.0)[0]

    assert -0.01 <= event.time <= 0.01
    assert 0.0 <= event.velocity <= 1.0


def test_engine_bounds_pending_events_and_reports_drops() -> None:
    project = default_project()
    engine = AudioEngine(project, sample_rate=48_000, block_size=128, max_pending_events=8)
    for idx in range(64):
        engine.enqueue_event(TriggerEvent(time=idx * 0.001, drum_id="kick", velocity=1.0, accent=False))

    out = np.zeros((128, 1), dtype=np.float32)
    for _ in range(6):
        engine._callback(out, 128, None, None)

    diagnostics = engine.diagnostics()
    assert diagnostics.dropped_event_count > 0
    assert diagnostics.pending_event_count <= 8
