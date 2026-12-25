"""API tests. They use a stub predictor so no trained model or dataset is needed;
real audio decoding (librosa/soundfile) is exercised with generated WAV bytes."""
import io
import wave

import numpy as np
import pytest
from fastapi.testclient import TestClient

from ml.config import EMOTIONS


class StubPredictor:
    model_name = "Stub Model"

    def predict_signal(self, y):
        scores = {e: 0.0 for e in EMOTIONS}
        scores["happy"] = 1.0
        return {"emotion": "happy", "confidence": 1.0, "scores": scores}


def make_wav(seconds=1.5, sr=16000, amp=0.3, freq=220.0) -> bytes:
    """Speech-like test tone: a carrier whose loudness rises and falls like syllables."""
    t = np.arange(int(seconds * sr)) / sr
    envelope = 0.15 + 0.85 * (np.sin(2 * np.pi * 3 * t) > 0)
    pcm = (amp * envelope * np.sin(2 * np.pi * freq * t) * 32767).astype("<i2")
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return buf.getvalue()


@pytest.fixture()
def client(tmp_path, monkeypatch):
    from app import config
    monkeypatch.setattr(config, "DATABASE_URL", f"sqlite:///{(tmp_path / 'test.db').as_posix()}")
    from app.main import app
    with TestClient(app) as c:
        app.state.predictor = StubPredictor()
        yield c


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["model_loaded"] is True
    assert r.json()["database"] == "sqlite"


def test_upload_predict_and_history(client):
    r = client.post("/api/predict/upload", files={"file": ("a.wav", make_wav(), "audio/wav")})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["emotion"] == "happy" and set(body["scores"]) == set(EMOTIONS)
    assert client.get("/api/stats").json()["total_predictions"] == 1
    items = client.get("/api/history", params={"emotion": "happy", "search": "a.wav"}).json()
    assert items["total"] == 1
    assert client.get(f"/api/history/{body['id']}").status_code == 200
    assert client.get("/api/history", params={"emotion": "sad"}).json()["total"] == 0
    assert client.delete("/api/history").json()["deleted"] == 1
    assert client.get("/api/stats").json()["total_predictions"] == 0


def test_rejects_bad_files(client):
    r = client.post("/api/predict/upload", files={"file": ("a.mp3", b"abc", "audio/mpeg")})
    assert r.status_code == 400
    r = client.post("/api/predict/upload", files={"file": ("a.wav", b"not a wav at all", "audio/wav")})
    assert r.status_code == 400
    r = client.post("/api/predict/upload", files={"file": ("a.wav", make_wav(0.1), "audio/wav")})
    assert r.status_code == 400 and "short" in r.json()["detail"]


def test_live_session_is_one_history_row(client):
    for _ in range(3):
        r = client.post("/api/predict/live", data={"session_id": "s1"},
                        files={"file": ("w.wav", make_wav(), "audio/wav")})
        assert r.status_code == 200 and r.json()["silent"] is False
    items = client.get("/api/history").json()["items"]
    assert len(items) == 1 and items[0]["windows"] == 3 and items[0]["source"] == "live"


def test_live_silence_is_not_classified(client):
    r = client.post("/api/predict/live", data={"session_id": "s2"},
                    files={"file": ("w.wav", make_wav(amp=0.0), "audio/wav")})
    assert r.json()["silent"] is True
    assert client.get("/api/history").json()["total"] == 0


def test_unknown_emotion_filter(client):
    assert client.get("/api/history", params={"emotion": "bored"}).status_code == 400


def test_no_model_returns_503(client):
    from app.main import app
    app.state.predictor = None
    r = client.post("/api/predict/upload", files={"file": ("a.wav", make_wav(), "audio/wav")})
    assert r.status_code == 503
