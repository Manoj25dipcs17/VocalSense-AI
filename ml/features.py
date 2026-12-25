"""Audio loading and feature extraction (MFCC, Chroma, Mel-spectrogram, RMS, ZCR).

librosa is imported lazily so that modules which only need the constants can be
imported without it.
"""
import numpy as np

from .config import HOP_LENGTH, N_FFT, N_MELS, N_MFCC, SAMPLE_RATE, TRIM_TOP_DB


def load_audio(source, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Load a path or file-like object as mono float32 at `sr` Hz."""
    import librosa
    y, _ = librosa.load(source, sr=sr, mono=True)
    return y.astype(np.float32)


def prepare_signal(y: np.ndarray) -> np.ndarray:
    """Trim leading/trailing silence, peak-normalise and pad very short clips."""
    import librosa
    y = np.asarray(y, dtype=np.float32)
    if y.size == 0:
        raise ValueError("Empty audio signal")
    trimmed, _ = librosa.effects.trim(y, top_db=TRIM_TOP_DB)
    if trimmed.size >= N_FFT:
        y = trimmed
    peak = float(np.max(np.abs(y)))
    if peak > 1e-6:
        y = y / peak * 0.9
    if y.size < N_FFT * 2:
        y = np.pad(y, (0, N_FFT * 2 - y.size))
    return y


def _stats(m: np.ndarray) -> np.ndarray:
    """Mean and std over time for a (features, frames) matrix."""
    return np.concatenate([m.mean(axis=1), m.std(axis=1)])


def extract_features(y: np.ndarray, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Return a fixed-length feature vector for one recording."""
    import librosa
    y = prepare_signal(y)
    power = np.abs(librosa.stft(y, n_fft=N_FFT, hop_length=HOP_LENGTH)) ** 2

    mel = librosa.feature.melspectrogram(S=power, sr=sr, n_mels=N_MELS)
    log_mel = librosa.power_to_db(mel, ref=np.max)
    mfcc = librosa.feature.mfcc(S=log_mel, n_mfcc=N_MFCC)
    chroma = librosa.feature.chroma_stft(S=power, sr=sr)
    rms = librosa.feature.rms(S=np.sqrt(power), frame_length=N_FFT)
    zcr = librosa.feature.zero_crossing_rate(y, frame_length=N_FFT, hop_length=HOP_LENGTH)

    vec = np.concatenate([_stats(mfcc), _stats(chroma), _stats(log_mel), _stats(rms), _stats(zcr)])
    vec = np.nan_to_num(vec, nan=0.0, posinf=0.0, neginf=0.0)
    return vec.astype(np.float32)


def feature_dimension() -> int:
    return 2 * (N_MFCC + 12 + N_MELS + 1 + 1)


def feature_description() -> dict:
    return {
        "sample_rate": SAMPLE_RATE,
        "n_fft": N_FFT,
        "hop_length": HOP_LENGTH,
        "trim_top_db": TRIM_TOP_DB,
        "total_features": feature_dimension(),
        "groups": [
            {"name": "MFCC", "count": 2 * N_MFCC, "detail": f"{N_MFCC} coefficients, mean and std over time"},
            {"name": "Chroma", "count": 2 * 12, "detail": "12 pitch classes, mean and std"},
            {"name": "Mel-spectrogram", "count": 2 * N_MELS, "detail": f"{N_MELS} mel bands (log scale), mean and std"},
            {"name": "RMS energy", "count": 2, "detail": "mean and std of frame energy"},
            {"name": "Zero Crossing Rate", "count": 2, "detail": "mean and std"},
        ],
    }
