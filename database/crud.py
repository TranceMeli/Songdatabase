from sqlalchemy.orm import Session
from sqlalchemy import or_
from .models import Song
from typing import Optional

def create_song(session: Session, data: dict) -> Song:
    """Creates a new song and persists it to the database.

    Args:
        session (Session): active database session.
        data (dict): song fields, e.g. name, artist, genre, bpm...

    Returns:
        Song: the newly created song, with id populated.
    """

    song = Song(**data)
    session.add(song)
    session.commit()
    session.refresh(song)
    return song

def get_all_songs(session: Session, order_by: str = "name") -> list[Song]:
    """Fetches all songs, ordered by a given column.

    Args:
        session (Session): active database session.
        order_by (str, optional): column name to sort by. Defaults to "name".

    Returns:
        list[Song]: all songs in the database.
    """
    column = getattr(Song, order_by, Song.name)
    return session.query(Song).order_by(column).all()


def search_songs(session: Session, query: str) -> list[Song]:
    """Searches songs by name, artist or genre (case-insensitive substring match).

    Args:
        session (Session): active database session.
        query (str): search term.

    Returns:
        list[Song]: songs matching the query.
    """
    pattern = f"%{query}%"
    return session.query(Song).filter(
        or_(
            Song.name.ilike(pattern),
            Song.artist.ilike(pattern),
            Song.genre.ilike(pattern),
        )     
    ).all()

def update_song(session: Session, song_id: int, data: dict) -> Optional[Song]:
    """Updates an existing song with the given field values.

    Args:
        session (Session): active database session.
        song_id (int): id of the song to update.
        data (dict): fields to update.

    Returns:
        Song | None: the updated song, or None if no song with this id exists.
    """
    song = session.query(Song).filter(Song.id == song_id).first()
    if not song:
        return None
    for key, value in data.items():
        setattr(song, key, value)
    session.commit()
    session.refresh(song)
    return song

def delete_song(session: Session, song_id: int) -> bool:
    """Deletes a song by id.

    Args:
        session (Session): active database session.
        song_id (int): id of the song to delete.

    Returns:
        bool: True if a song was deleted, False if no matching song was found.
    """
    song = session.query(Song).filter(Song.id == song_id).first()
    if not song:
        return False
    session.delete(song)
    session.commit()
    return True

def filter_songs(session: Session, genre: str = None, min_bpm: int = None,
                 max_bpm: int = None, min_year: int = None, max_year: int = None) -> list[Song]:
    """Filters songs by genre and/or bpm range.

    Note: year filtering is currently disabled since year_created/year_reworked
    are stored as strings, so a direct numeric comparison won't work as expected.
    Cast those columns (or convert min_year/max_year to strings) if you want to
    re-enable this.
    """

    query = session.query(Song)

    if genre:
        query = query.filter(Song.genre.ilike(f"%{genre}%"))
    if min_bpm:
        query = query.filter(Song.bpm >= min_bpm)
    if max_bpm:
        query = query.filter(Song.bpm <= max_bpm)
    # if min_year:
    #     query = query.filter(Song.year >= min_year)
    # if max_year:
    #     query = query.filter(Song.year <= max_year)

    return query.order_by(Song.name).all()