"""Validation and decoding of WAV uploads / live windows."""
import io

import numpy as np

from . import config
from ml.config import SAMPLE_RATE
from ml.features import load_audio


class AudioError(ValueError):
    """Raised for invalid or unusable audio; message is safe to show to users."""


def decode_wav(data: bytes) -> np.ndarray:
    if not data:
        raise AudioError("The file is empty.")
    if len(data) > config.MAX_UPLOAD_BYTES:
        raise AudioError(f"File is too large (limit {config.MAX_UPLOAD_BYTES // (1024 * 1024)} MB).")
    if data[:4] != b"RIFF" or data[8:12] != b"WAVE":
        raise AudioError("Not a valid WAV file. Only .wav audio is supported.")
    try:
        y = load_audio(io.BytesIO(data), SAMPLE_RATE)
    except Exception as exc:  # noqa: BLE001
        raise AudioError("The WAV file could not be decoded. Try re-exporting it as 16-bit PCM WAV.") from exc
    duration = len(y) / SAMPLE_RATE
    if duration < config.MIN_AUDIO_SECONDS:
        raise AudioError(f"Audio is too short ({duration:.2f}s). Provide at least {config.MIN_AUDIO_SECONDS}s of speech.")
    if duration > config.MAX_AUDIO_SECONDS:
        raise AudioError(f"Audio is too long ({duration:.0f}s). Maximum is {config.MAX_AUDIO_SECONDS:.0f}s.")
    if not np.isfinite(y).all():
        raise AudioError("Audio contains invalid samples.")
    return y


def rms(y: np.ndarray) -> float:
    return float(np.sqrt(np.mean(np.square(y)))) if y.size else 0.0
