from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .models import Base

DATABASE_URL = "sqlite:///songs.db"
COVERS_DIR = Path("covers")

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