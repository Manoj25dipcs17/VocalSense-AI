from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, Float, Integer, String

from .database import Base


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    created_at = Column(DateTime, default=_now, nullable=False, index=True)
    source = Column(String(16), nullable=False)          # "upload" | "live"
    filename = Column(String(255), nullable=True)
    session_id = Column(String(64), nullable=True, index=True)  # live sessions: one row per session
    windows = Column(Integer, default=1, nullable=False)
    emotion = Column(String(16), nullable=False, index=True)
    confidence = Column(Float, nullable=False)
    scores = Column(JSON, nullable=False)
    model_name = Column(String(64), nullable=False)
    processing_ms = Column(Float, nullable=False)
    duration_sec = Column(Float, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat(timespec="seconds") + "Z",
            "source": self.source,
            "filename": self.filename,
            "windows": self.windows,
            "emotion": self.emotion,
            "confidence": self.confidence,
            "scores": self.scores,
            "processing_ms": round(self.processing_ms, 1),
            "duration_sec": None if self.duration_sec is None else round(self.duration_sec, 2),
        }
