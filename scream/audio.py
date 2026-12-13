"""Microphone capture to an in-memory 16 kHz mono WAV."""
from __future__ import annotations

import io
import threading
import wave

import numpy as np
import sounddevice as sd

RATE = 16000
SILENCE_RMS = 60  # int16 RMS below this = effectively silence (Whisper hallucinates on silence)


class Recorder:
    def __init__(self) -> None:
        self._frames: list[np.ndarray] = []
        self._stream: sd.InputStream | None = None
        self._lock = threading.Lock()

    def start(self) -> None:
        with self._lock:
            self._frames = []
            self._stream = sd.InputStream(
                samplerate=RATE, channels=1, dtype="int16", callback=self._on_audio
            )
            self._stream.start()

    def _on_audio(self, indata, _frames, _time, _status) -> None:
        self._frames.append(indata.copy())

    def stop(self) -> tuple[bytes, float, float]:
        """Returns (wav_bytes, seconds, rms). Empty audio gives (b'', 0, 0)."""
        with self._lock:
            if self._stream is None:
                return b"", 0.0, 0.0
            self._stream.stop()
            self._stream.close()
            self._stream = None
            frames, self._frames = self._frames, []
        if not frames:
            return b"", 0.0, 0.0
        pcm = np.concatenate(frames).reshape(-1)
        rms = float(np.sqrt(np.mean(pcm.astype(np.float64) ** 2)))
        buf = io.BytesIO()
        with wave.open(buf, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm.tobytes())
        return buf.getvalue(), len(pcm) / RATE, rms
