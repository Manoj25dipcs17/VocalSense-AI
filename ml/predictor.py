"""Loads the trained model once and turns audio into emotion scores."""
from pathlib import Path

import joblib
import numpy as np

from .config import EMOTIONS, SAMPLE_RATE
from .features import extract_features


class EmotionPredictor:
    def __init__(self, model_path: Path):
        bundle = joblib.load(model_path)
        self.pipeline = bundle["pipeline"]
        self.model_key = bundle["model_key"]
        self.model_name = bundle["model_name"]
        self.trained_at = bundle.get("trained_at")
        self.sample_rate = bundle.get("sample_rate", SAMPLE_RATE)
        self.classes = [str(c) for c in self.pipeline.classes_]

    def predict_signal(self, y: np.ndarray) -> dict:
        x = extract_features(y, self.sample_rate).reshape(1, -1)
        proba = self.pipeline.predict_proba(x)[0]
        by_class = dict(zip(self.classes, (float(p) for p in proba)))
        scores = {e: round(by_class.get(e, 0.0), 6) for e in EMOTIONS}
        emotion = max(scores, key=scores.get)
        return {"emotion": emotion, "confidence": scores[emotion], "scores": scores}
