"""VocalSense AI - FastAPI backend.

Run from the `backend` folder:  uvicorn app.main:app --reload --port 8000
"""
import logging
import time
from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from . import config, database
from .audio import AudioError, decode_wav
from .speech import has_speech
from .database import get_db
from .models import Prediction
from ml.config import BEST_MODEL_PATH, EMOTIONS, SAMPLE_RATE
from ml.predictor import EmotionPredictor

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("vocalsense")

NO_MODEL_MSG = ("Model file not found. Run `python -m ml.train` once from the project "
                "root (see README, step 4), then restart the backend.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    database.init_db()
    app.state.predictor = None
    if BEST_MODEL_PATH.exists():
        try:
            app.state.predictor = EmotionPredictor(BEST_MODEL_PATH)  # loaded once
            log.info("Loaded model: %s", app.state.predictor.model_name)
        except Exception:  # noqa: BLE001
            log.exception("Failed to load model from %s", BEST_MODEL_PATH)
    else:
        log.warning(NO_MODEL_MSG)
    yield


app = FastAPI(title="VocalSense AI", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=config.CORS_ORIGINS, allow_methods=["*"], allow_headers=["*"],
)


def get_predictor() -> EmotionPredictor:
    predictor = getattr(app.state, "predictor", None)
    if predictor is None:
        raise HTTPException(status_code=503, detail=NO_MODEL_MSG)
    return predictor


def _decode(data: bytes):
    try:
        return decode_wav(data)
    except AudioError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/health")
def health():
    predictor = getattr(app.state, "predictor", None)
    return {
        "status": "ok",
        "model_loaded": predictor is not None,
        "database": database.db_info["dialect"],
        "database_fallback": database.db_info["fallback"],
        "database_error": database.db_info["error"],
    }


@app.post("/api/predict/upload")
def predict_upload(file: UploadFile = File(...), db: Session = Depends(get_db)):
    predictor = get_predictor()
    name = (file.filename or "audio.wav")[:255]
    if not name.lower().endswith(".wav"):
        raise HTTPException(status_code=400, detail="Only .wav files are supported.")
    data = file.file.read(config.MAX_UPLOAD_BYTES + 1)

    t0 = time.perf_counter()
    y = _decode(data)
    result = predictor.predict_signal(y)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    row = Prediction(source="upload", filename=name, emotion=result["emotion"],
                     confidence=result["confidence"], scores=result["scores"],
                     model_name=predictor.model_name, processing_ms=elapsed_ms,
                     duration_sec=len(y) / SAMPLE_RATE)
    db.add(row)
    db.commit()
    return row.to_dict()


@app.post("/api/predict/live")
def predict_live(file: UploadFile = File(...), session_id: str = Form(...),
                       db: Session = Depends(get_db)):
    """Classify one short window of microphone audio (WAV).

    History keeps one row per live session, updated with the most recent window.
    """
    predictor = get_predictor()
    session_id = session_id.strip()[:64]
    if not session_id:
        raise HTTPException(status_code=400, detail="session_id is required.")
    data = file.file.read(config.MAX_UPLOAD_BYTES + 1)

    t0 = time.perf_counter()
    y = _decode(data)
    if not has_speech(y):
        return {"silent": True, "emotion": None, "scores": {}, "confidence": 0.0,
                "processing_ms": round((time.perf_counter() - t0) * 1000, 1),
                "duration_sec": round(len(y) / SAMPLE_RATE, 2)}
    result = predictor.predict_signal(y)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    row = db.query(Prediction).filter(Prediction.session_id == session_id).first()
    if row is None:
        row = Prediction(source="live", filename="Live microphone", session_id=session_id, windows=0)
        db.add(row)
    row.windows = (row.windows or 0) + 1
    row.emotion, row.confidence, row.scores = result["emotion"], result["confidence"], result["scores"]
    row.model_name, row.processing_ms = predictor.model_name, elapsed_ms
    row.duration_sec = len(y) / SAMPLE_RATE
    db.commit()
    return {**row.to_dict(), "silent": False}


@app.get("/api/history")
def history(search: str = "", emotion: str = "", limit: int = Query(100, ge=1, le=500),
            offset: int = Query(0, ge=0), db: Session = Depends(get_db)):
    q = db.query(Prediction)
    emotion = emotion.strip().lower()
    if emotion:
        if emotion not in EMOTIONS:
            raise HTTPException(status_code=400, detail=f"Unknown emotion '{emotion}'.")
        q = q.filter(Prediction.emotion == emotion)
    term = search.strip()
    if term:
        like = f"%{term}%"
        q = q.filter(or_(Prediction.filename.like(like), Prediction.emotion.like(like),
                         Prediction.source.like(like)))
    total = q.count()
    rows = q.order_by(Prediction.created_at.desc(), Prediction.id.desc()).offset(offset).limit(limit).all()
    return {"total": total, "items": [r.to_dict() for r in rows]}


@app.get("/api/history/{prediction_id}")
def history_item(prediction_id: int, db: Session = Depends(get_db)):
    row = db.get(Prediction, prediction_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Prediction not found.")
    return row.to_dict()


@app.delete("/api/history")
def clear_history(db: Session = Depends(get_db)):
    deleted = db.query(Prediction).delete()
    db.commit()
    return {"deleted": deleted}


@app.get("/api/stats")
def stats(db: Session = Depends(get_db)):
    total = db.query(func.count(Prediction.id)).scalar() or 0
    latest = db.query(Prediction).order_by(Prediction.created_at.desc(), Prediction.id.desc()).first()
    counts = dict(db.query(Prediction.emotion, func.count(Prediction.id)).group_by(Prediction.emotion).all())
    return {
        "total_predictions": total,
        "latest": latest.to_dict() if latest else None,
        "by_emotion": {e: int(counts.get(e, 0)) for e in EMOTIONS},
    }
