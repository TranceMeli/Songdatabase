import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import db
from database.models import Base


@pytest.fixture
def covers_dir(tmp_path, monkeypatch):
    """Redirects the covers/ folder (and relative path resolution) to a temp dir."""
    monkeypatch.setattr(db, "BASE_DIR", tmp_path)
    monkeypatch.setattr(db, "COVERS_DIR", tmp_path / "covers")
    (tmp_path / "covers").mkdir()
    return tmp_path / "covers"


@pytest.fixture
def session(covers_dir):
    """A session on a fresh in-memory SQLite database."""
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    sess = sessionmaker(bind=engine, autoflush=False)()
    yield sess
    sess.close()
    engine.dispose()


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(qapp, session, monkeypatch):
    """MainWindow wired to the in-memory test session."""
    from gui import main_window
    monkeypatch.setattr(main_window, "init_db", lambda: None)
    monkeypatch.setattr(main_window, "get_session", lambda: session)
    win = main_window.MainWindow()
    yield win
    win.close()
