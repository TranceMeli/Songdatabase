import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base

# Anchor paths to the project folder so the app works regardless of the
# current working directory it was started from.
BASE_DIR = Path(__file__).resolve().parent.parent
# Set SONGDB_PATH to run the app against another database file, e.g. seed.db.
DB_PATH = Path(os.environ.get("SONGDB_PATH") or BASE_DIR / "songs.db").resolve()
DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"
COVERS_DIR = BASE_DIR / "covers"


def resolve_cover_path(cover_path):
    """Returns the absolute Path of a stored cover path (or None).

    Older databases store paths relative to the project folder
    (e.g. "covers/abc.jpg"); those are resolved against BASE_DIR.
    """
    if not cover_path:
        return None
    path = Path(cover_path)
    return path if path.is_absolute() else BASE_DIR / path

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
    echo=False
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_db():
    """
    Creates all tables and the covers/ directory for song cover images.
    """
    Base.metadata.create_all(bind=engine)
    COVERS_DIR.mkdir(parents=True, exist_ok=True)

def get_session():
    """
    Returns a new database session.
    """
    return SessionLocal()