"""Simple speech-activity check so background noise is not classified as emotion."""
import numpy as np

FRAME = 400            # 25 ms at 16 kHz
MIN_LOUD_RMS = 0.015   # loudest frames must reach this level
MIN_DYNAMIC_RANGE = 1.8  # speech varies in loudness; steady noise/hum does not


def has_speech(y: np.ndarray) -> bool:
    n = len(y) // FRAME
    if n < 8:
        return False
    frames = np.asarray(y[: n * FRAME], dtype=np.float64).reshape(n, FRAME)
    rms = np.sqrt(np.mean(frames ** 2, axis=1))
    loud, quiet = np.percentile(rms, 90), np.percentile(rms, 10)
    if loud < MIN_LOUD_RMS:
        return False
    return loud / max(quiet, 1e-6) >= MIN_DYNAMIC_RANGE
