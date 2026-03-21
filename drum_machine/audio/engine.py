from __future__ import annotations

import queue
from typing import Any

import numpy as np

try:
    import sounddevice as sd
except OSError:
    sd = None

from drum_machine.audio.mixer import VoiceMixer
from drum_machine.audio.scheduler import EventQueue, TriggerEvent
from drum_machine.audio.synths.factory import create_voice
from drum_machine.domain.models import Project


class AudioEngine:
    def __init__(self, project: Project, sample_rate: int = 48_000, block_size: int = 256) -> None:
        self.project = project
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.stream: Any | None = None
        self.voice_mixer = VoiceMixer()
        self.event_queue = EventQueue()
        self._incoming: queue.SimpleQueue[TriggerEvent] = queue.SimpleQueue()
        self._stream_time = 0.0

    def enqueue_event(self, event: TriggerEvent) -> None:
        self._incoming.put(event)

    def _drain_incoming(self) -> None:
        while True:
            try:
                event = self._incoming.get_nowait()
            except queue.Empty:
                break
            self.event_queue.push(event)

    def _callback(self, outdata: np.ndarray, frames: int, _time: object, status: object) -> None:
        if status:
            pass

        self._drain_incoming()
        block_end = self._stream_time + (frames / self.sample_rate)
        due = self.event_queue.pop_due(block_end)
        for event in due:
            voice = create_voice(event=event, project=self.project, sample_rate=self.sample_rate)
            if voice is not None:
                self.voice_mixer.add_voice(voice)

        mono = self.voice_mixer.render(frames)
        outdata[:, 0] = mono
        self._stream_time = block_end

    def start(self) -> None:
        if self.stream is not None:
            return
        if sd is None:
            raise RuntimeError("sounddevice requires PortAudio on this system")
        self._stream_time = 0.0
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
