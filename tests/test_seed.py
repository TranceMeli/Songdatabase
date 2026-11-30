import sqlite3

import pytest

import seed as seed_module
from database import crud
from seed import SEED_SONGS, build_seed_db, seed


def test_seed_inserts_all_songs(session):
    assert seed(session) == len(SEED_SONGS)
    assert len(crud.get_all_songs(session)) == len(SEED_SONGS)


def test_seed_is_idempotent(session):
    seed(session)
    assert seed(session) == 0
    assert len(crud.get_all_songs(session)) == len(SEED_SONGS)


def test_seed_reset_replaces_everything(session):
    crud.create_song(session, {"name": "Mine", "artist": "Me"})
    seed(session, reset=True)
    names = [s.name for s in crud.get_all_songs(session)]
    assert "Mine" not in names
    assert len(names) == len(SEED_SONGS)


def test_seed_data_has_required_fields():
    for data in SEED_SONGS:
        assert data["name"] and data["artist"]


def test_build_seed_db_creates_separate_file(tmp_path):
    target = tmp_path / "seed.db"
    target.write_text("old garbage")
    assert build_seed_db(target) == len(SEED_SONGS)
    conn = sqlite3.connect(target)
    try:
        count = conn.execute("SELECT COUNT(*) FROM songs").fetchone()[0]
    finally:
        conn.close()
    assert count == len(SEED_SONGS)


def test_cli_refuses_to_overwrite_songs_db(monkeypatch, tmp_path):
    monkeypatch.setattr("sys.argv", ["seed.py", "--db", str(tmp_path / "songs.db")])
    with pytest.raises(SystemExit):
        seed_module.main()
    assert not (tmp_path / "songs.db").exists()
