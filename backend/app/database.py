import logging

from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker

from . import config

log = logging.getLogger("vocalsense.db")
Base = declarative_base()

engine = None
SessionLocal = None
db_info = {"dialect": None, "fallback": False, "error": None}


def _make_engine(url: str):
    kwargs = {"pool_pre_ping": True}
    if url.startswith("sqlite"):
        kwargs["connect_args"] = {"check_same_thread": False}
    eng = create_engine(url, **kwargs)
    with eng.connect() as conn:  # fail fast if unreachable
        conn.execute(text("SELECT 1"))
    return eng


def init_db(url: str = None):
    """Connect to MySQL (or the given URL); fall back to SQLite when allowed."""
    global engine, SessionLocal
    from . import models  # noqa: F401  (registers tables)

    url = (url if url is not None else config.DATABASE_URL) or config.SQLITE_URL
    db_info.update({"fallback": False, "error": None})
    try:
        engine = _make_engine(url)
    except Exception as exc:  # noqa: BLE001
        if url.startswith("sqlite") or not config.DB_FALLBACK_SQLITE:
            raise
        db_info.update({"fallback": True, "error": str(exc).splitlines()[0][:200]})
        log.warning("Database unreachable (%s). Falling back to SQLite.", db_info["error"])
        engine = _make_engine(config.SQLITE_URL)

    SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    Base.metadata.create_all(engine)
    db_info["dialect"] = engine.dialect.name
    log.info("Database ready: %s", engine.dialect.name)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
