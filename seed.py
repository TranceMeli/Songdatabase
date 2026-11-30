"""Creates a separate example database (seed.db) filled with sample songs.

Usage:
    python seed.py                  # (re)build seed.db with the example songs
    python seed.py --db other.db    # write to another file

Your real songs.db is never touched. To run the app on the example data:
    PowerShell:  $env:SONGDB_PATH = "seed.db"; python main.py
"""
import argparse
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database.models import Base, Song

DEFAULT_SEED_DB = Path(__file__).resolve().parent / "seed.db"

SEED_SONGS = [
    {
        "name": "Midnight Drive", "artist": "Morgeneule", "genre": "Trance",
        "bpm": 138, "key": "Fm", "year_created": "2022", "year_reworked": "2025",
        "link": "https://soundcloud.com/example/midnight-drive",
        "story": "Written after a long night drive home. The lead melody came first, "
                 "everything else was built around it.",
    },
    {
        "name": "Glass Horizon", "artist": "Morgeneule", "genre": "Progressive Trance",
        "bpm": 132, "key": "Am", "year_created": "2023", "year_reworked": None,
        "link": "https://www.youtube.com/watch?v=example1",
        "story": "Slow-burning build with a long breakdown. Still needs a better mix.",
    },
    {
        "name": "Neon Rain", "artist": "Morgeneule", "genre": "Uplifting Trance",
        "bpm": 140, "key": "Dm", "year_created": "2021", "year_reworked": "2024",
        "link": None, "story": None,
    },
    {
        "name": "Paper Planes", "artist": "Morgeneule", "genre": "Deep House",
        "bpm": 122, "key": "Gm", "year_created": "2024", "year_reworked": None,
        "link": "https://open.spotify.com/track/example",
        "story": "A quick sketch that turned out better than the planned tracks.",
    },
    {
        "name": "Static Bloom", "artist": "Morgeneule feat. Luna", "genre": "Techno",
        "bpm": 128, "key": "Cm", "year_created": "2025", "year_reworked": None,
        "link": None, "story": "Collab idea, vocals still to be recorded.",
    },
    {
        "name": "Echoes of Tomorrow", "artist": "Morgeneule", "genre": "Psytrance",
        "bpm": 144, "key": "Em", "year_created": "2020", "year_reworked": "2023",
        "link": "https://soundcloud.com/example/echoes", "story": None,
    },
    {
        "name": "Untitled Idea 07", "artist": "Morgeneule", "genre": None,
        "bpm": None, "key": None, "year_created": "2026", "year_reworked": None,
        "link": None, "story": "Just a loop for now. Only title and artist are required.",
    },
]


def seed(session, songs=SEED_SONGS, reset=False) -> int:
    """Inserts the example songs and returns how many were added.

    Songs whose title and artist already exist are skipped.

    Args:
        session: active database session.
        songs: list of song dicts to insert.
        reset: if True, deletes all existing songs first.
    """
    if reset:
        session.query(Song).delete()
        session.commit()

    added = 0
    for data in songs:
        exists = (
            session.query(Song)
            .filter(Song.name == data["name"], Song.artist == data["artist"])
            .first()
        )
        if exists:
            continue
        session.add(Song(**data))
        added += 1
    session.commit()
    return added


def build_seed_db(path: Path) -> int:
    """Builds a fresh database file at `path` (replacing an existing one)."""
    path = Path(path).resolve()
    path.unlink(missing_ok=True)
    engine = create_engine(f"sqlite:///{path.as_posix()}")
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    try:
        return seed(session)
    finally:
        session.close()
        engine.dispose()


def main():
    parser = argparse.ArgumentParser(description="Build a separate example database.")
    parser.add_argument("--db", default=str(DEFAULT_SEED_DB),
                        help="target file (default: seed.db next to this script)")
    args = parser.parse_args()
    if Path(args.db).resolve().name == "songs.db":
        parser.error("refusing to overwrite songs.db; choose another file name")
    added = build_seed_db(Path(args.db))
    print(f"Created {args.db} with {added} example song(s).")


if __name__ == "__main__":
    main()
