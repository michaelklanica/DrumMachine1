from __future__ import annotations

import logging
import queue
import threading
from dataclasses import dataclass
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


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AudioEngineDiagnostics:
    active_voice_count: int
    pending_event_count: int
    dropped_event_count: int
    processed_event_count: int
    max_pending_event_count: int
    callback_count: int


class AudioEngine:
    def __init__(
        self,
        project: Project,
        sample_rate: int = 48_000,
        block_size: int = 256,
        master_gain: float = 0.7,
        max_pending_events: int = 8192,
        max_events_per_callback: int = 512,
    ) -> None:
        self.project = project
        self.sample_rate = sample_rate
        self.block_size = block_size
        self.stream: Any | None = None
        self.voice_mixer = VoiceMixer()
        self.event_queue = EventQueue()
        self._incoming: queue.SimpleQueue[TriggerEvent] = queue.SimpleQueue()
        self._stream_time = 0.0
        self.master_gain = max(0.0, min(1.0, master_gain))
        self.max_pending_events = max_pending_events
        self.max_events_per_callback = max_events_per_callback
        self._pending_event_count = 0
        self._processed_event_count = 0
        self._dropped_event_count = 0
        self._max_pending_seen = 0
        self._callback_count = 0
        self._lock = threading.Lock()

    def enqueue_event(self, event: TriggerEvent) -> None:
        with self._lock:
            if self._pending_event_count >= self.max_pending_events:
                self._dropped_event_count += 1
                if self._dropped_event_count == 1 or self._dropped_event_count % 128 == 0:
                    logger.warning(
                        "Audio engine dropped events due to pending queue pressure (dropped=%d).",
                        self._dropped_event_count,
                    )
                return
            self._pending_event_count += 1
            self._max_pending_seen = max(self._max_pending_seen, self._pending_event_count)
        self._incoming.put(event)

    def _drain_incoming(self) -> None:
        drained = 0
        while drained < self.max_events_per_callback:
            try:
                event = self._incoming.get_nowait()
            except queue.Empty:
                break
            self.event_queue.push(event)
            drained += 1
            with self._lock:
                self._pending_event_count = max(0, self._pending_event_count - 1)
        if drained:
            with self._lock:
                self._processed_event_count += drained

    def _callback(self, outdata: np.ndarray, frames: int, _time: object, status: object) -> None:
        if status:
            pass

        self._callback_count += 1
        self._drain_incoming()
        block_end = self._stream_time + (frames / self.sample_rate)
        due = self.event_queue.pop_due(block_end)
        for event in due:
            voice = create_voice(event=event, project=self.project, sample_rate=self.sample_rate)
            if voice is not None:
                self.voice_mixer.add_voice(voice)

        mono = self.voice_mixer.render(frames)
        if self.master_gain != 1.0:
            mono *= self.master_gain
        outdata[:, 0] = np.tanh(mono)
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

    def reset(self) -> None:
        self.voice_mixer.clear()
        self.event_queue.clear()
        with self._lock:
            self._pending_event_count = 0
        while True:
            try:
                self._incoming.get_nowait()
            except queue.Empty:
                break

    def diagnostics(self) -> AudioEngineDiagnostics:
        with self._lock:
            pending = self._pending_event_count + len(self.event_queue)
            return AudioEngineDiagnostics(
                active_voice_count=self.voice_mixer.active_voice_count,
                pending_event_count=pending,
                dropped_event_count=self._dropped_event_count,
                processed_event_count=self._processed_event_count,
                max_pending_event_count=self._max_pending_seen,
                callback_count=self._callback_count,
            )
