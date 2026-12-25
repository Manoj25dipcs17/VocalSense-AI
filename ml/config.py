"""Shared configuration for training and for the backend predictor."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
MANIFEST_PATH = DATA_DIR / "ravdess_speech_manifest.csv"
ARTIFACTS_DIR = ROOT / "ml" / "artifacts"
REPORTS_DIR = ROOT / "reports"

BEST_MODEL_PATH = ARTIFACTS_DIR / "best_model.joblib"
METRICS_PATH = ARTIFACTS_DIR / "metrics.json"
FEATURE_CACHE_PATH = ARTIFACTS_DIR / "features_cache.npz"

SAMPLE_RATE = 16000
FEATURE_VERSION = 1

# Order is used everywhere (API, UI, confusion matrices).
EMOTIONS = ["neutral", "calm", "happy", "sad", "angry", "fearful", "disgust", "surprised"]

# RAVDESS filename field 3 -> emotion
EMOTION_CODES = {
    "01": "neutral", "02": "calm", "03": "happy", "04": "sad",
    "05": "angry", "06": "fearful", "07": "disgust", "08": "surprised",
}

# Feature extraction settings
N_FFT = 1024
HOP_LENGTH = 256
N_MFCC = 40
N_MELS = 64
TRIM_TOP_DB = 30

MODEL_KEYS = ["logistic_regression", "svm", "random_forest"]
MODEL_LABELS = {
    "logistic_regression": "Logistic Regression",
    "svm": "Support Vector Machine (RBF)",
    "random_forest": "Random Forest",
}
