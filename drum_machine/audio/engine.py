from __future__ import annotations

import queue

import numpy as np
import sounddevice as sd

from drum_machine.audio.mixer import VoiceMixer
from drum_machine.audio.scheduler import EventQueue, ScheduledEvent
from drum_machine.audio.synths.kick import KickVoice
from drum_machine.domain.models import KickParams, Project


class AudioEngine:
    def __init__(self, project: Project, sample_rate: int = 48_000, block_size: int = 256) -> None:
        self.project = project
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.stream: sd.OutputStream | None = None
        self.voice_mixer = VoiceMixer()
        self.event_queue = EventQueue()
        self._incoming: queue.SimpleQueue[ScheduledEvent] = queue.SimpleQueue()
        self._stream_time = 0.0

    def enqueue_event(self, event: ScheduledEvent) -> None:
        self._incoming.put(event)

    def _drain_incoming(self) -> None:
        while True:
            try:
                event = self._incoming.get_nowait()
            except queue.Empty:
                break
            self.event_queue.push(event)

    def _callback(self, outdata: np.ndarray, frames: int, _time: object, status: sd.CallbackFlags) -> None:
        if status:
            # avoid noisy logging in tests; runtime clients can inspect status in a richer integration
            pass

        self._drain_incoming()
        block_end = self._stream_time + (frames / self.sample_rate)
        due = self.event_queue.pop_due(block_end)
        for event in due:
            if event.drum_id == "kick":
                voice = KickVoice(
                    params=self.project.kit.kick,
                    velocity=event.velocity,
                    accent=event.accent,
                    sample_rate=self.sample_rate,
                )
                self.voice_mixer.add_voice(voice)

        mono = self.voice_mixer.render(frames)
        outdata[:, 0] = mono
        self._stream_time = block_end

    def start(self) -> None:
        if self.stream is not None:
            return
        self.stream = sd.OutputStream(
            samplerate=self.sample_rate,
            channels=1,
            blocksize=self.block_size,
            dtype="float32",
            callback=self._callback,
        )
        self.stream.start()

    def stop(self) -> None:
        if self.stream is None:
            return
        self.stream.stop()
        self.stream.close()
        self.stream = None
