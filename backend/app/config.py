import os
import sys
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_ROOT = BACKEND_DIR.parent
if str(PROJECT_ROOT) not in sys.path:  # makes the `ml` package importable
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(BACKEND_DIR / ".env")


def _bool(v: str) -> bool:
    return str(v).strip().lower() in {"1", "true", "yes", "on"}


DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
DB_FALLBACK_SQLITE = _bool(os.getenv("DB_FALLBACK_SQLITE", "true"))
SQLITE_URL = f"sqlite:///{(BACKEND_DIR / 'vocalsense.db').as_posix()}"
CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if o.strip()]
MAX_UPLOAD_BYTES = int(float(os.getenv("MAX_UPLOAD_MB", "20")) * 1024 * 1024)
MAX_AUDIO_SECONDS = float(os.getenv("MAX_AUDIO_SECONDS", "60"))
MIN_AUDIO_SECONDS = 0.5
SILENCE_RMS = 0.003  # live windows quieter than this are not classified
