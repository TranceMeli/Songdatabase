from typing import Optional

from sqlalchemy import or_
from sqlalchemy.orm import Session

from . import db
from .models import Song

# Columns a caller may write / sort by. Anything else is rejected or ignored.
EDITABLE_FIELDS = (
    "name", "artist", "year_created", "year_reworked", "genre",
    "bpm", "key", "link", "cover_path", "story",
)
SORTABLE_FIELDS = EDITABLE_FIELDS


def _sort_column(order_by: str):
    """Returns the column to sort by, falling back to the song name."""
    if order_by in SORTABLE_FIELDS:
        return getattr(Song, order_by)
    return Song.name


def _delete_cover_file(cover_path: Optional[str]) -> None:
    """Removes a cover image, but only if it lives inside the covers/ folder."""
    path = db.resolve_cover_path(cover_path)
    if path is None:
        return
    try:
        path = path.resolve()
        if db.COVERS_DIR.resolve() in path.parents and path.is_file():
            path.unlink()
    except OSError:
        pass  # a leftover file is not worth failing the operation


def create_song(session: Session, data: dict) -> Song:
    """Creates a new song and persists it to the database.

    Args:
        session (Session): active database session.
        data (dict): song fields, e.g. name, artist, genre, bpm...

    Returns:
        Song: the newly created song, with id populated.
    """
    fields = {k: v for k, v in data.items() if k in EDITABLE_FIELDS}
    song = Song(**fields)
    session.add(song)
    session.commit()
    session.refresh(song)
    return song


def get_all_songs(session: Session, order_by: str = "name") -> list[Song]:
    """Fetches all songs, ordered by a given column.

    Args:
        session (Session): active database session.
        order_by (str, optional): column name to sort by. Unknown names fall
            back to "name". Defaults to "name".

    Returns:
        list[Song]: all songs in the database.
    """
    return session.query(Song).order_by(_sort_column(order_by), Song.id).all()


def count_songs(session: Session) -> int:
    """Returns the total number of songs."""
    return session.query(Song).count()


def search_songs(session: Session, query: str, order_by: str = "name") -> list[Song]:
    """Searches songs by name, artist or genre (case-insensitive substring match).

    Percent, underscore and backslash in the query are matched literally.

    Args:
        session (Session): active database session.
        query (str): search term.
        order_by (str, optional): column name to sort by. Defaults to "name".

    Returns:
        list[Song]: songs matching the query.
    """
    escaped = query.replace("\\", "\\\\").replace("%", r"\%").replace("_", r"\_")
    pattern = f"%{escaped}%"
    return session.query(Song).filter(
        or_(
            Song.name.ilike(pattern, escape="\\"),
            Song.artist.ilike(pattern, escape="\\"),
            Song.genre.ilike(pattern, escape="\\"),
        )
    ).order_by(_sort_column(order_by), Song.id).all()


def update_song(session: Session, song_id: int, data: dict) -> Optional[Song]:
    """Updates an existing song with the given field values.

    Unknown keys (e.g. "id") are ignored. If the cover changes, the old cover
    file is removed from the covers/ folder.

    Args:
        session (Session): active database session.
        song_id (int): id of the song to update.
        data (dict): fields to update.

    Returns:
        Song | None: the updated song, or None if no song with this id exists.
    """
    song = session.get(Song, song_id)
    if not song:
        return None
    old_cover = song.cover_path
    for key, value in data.items():
        if key in EDITABLE_FIELDS:
            setattr(song, key, value)
    session.commit()
    session.refresh(song)
    if old_cover and old_cover != song.cover_path:
        _delete_cover_file(old_cover)
    return song


def delete_song(session: Session, song_id: int) -> bool:
    """Deletes a song by id, including its cover file.

    Args:
        session (Session): active database session.
        song_id (int): id of the song to delete.

    Returns:
        bool: True if a song was deleted, False if no matching song was found.
    """
    song = session.get(Song, song_id)
    if not song:
        return False
    cover = song.cover_path
    session.delete(song)
    session.commit()
    _delete_cover_file(cover)
    return True


def filter_songs(session: Session, genre: str = None, min_bpm: int = None,
                 max_bpm: int = None) -> list[Song]:
    """Filters songs by genre and/or bpm range.

    Year filtering is not supported: year_created/year_reworked are stored
    as strings, so numeric comparison would not behave as expected.
    """
    query = session.query(Song)

    if genre:
        query = query.filter(Song.genre.ilike(f"%{genre}%"))
    if min_bpm is not None:
        query = query.filter(Song.bpm >= min_bpm)
    if max_bpm is not None:
        query = query.filter(Song.bpm <= max_bpm)

    return query.order_by(Song.name).all()
