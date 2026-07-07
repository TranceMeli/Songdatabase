from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Text, DateTime
from sqlalchemy.orm import declarative_base


Base = declarative_base()

def utcnow():
    return datetime.now(timezone.utc)

class Song(Base):

    __tablename__ = "songs"

    id = Column(Integer, primary_key=True, autoincrement=True)

    name = Column(String(255), nullable=False, index=True)
    artist = Column(String(255), nullable=False, index=True)

    year_created = Column(String(255), nullable=True)
    year_reworked = Column(String(255), nullable=True)
    genre = Column(String(100), nullable=True)
    bpm = Column(Integer, nullable=True)
    key = Column(String(50), nullable=True)
    link = Column(String(500), nullable=True)
    cover_path = Column(String(500), nullable=True)
    story = Column(Text, nullable=True)

    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

    def __repr__(self):
        """Readable representation of a Song for debugging."""
        return f"<Song(id={self.id}, name='{self.name}', artist='{self.artist}')>"

    def to_dict(self) -> dict:
        """Converts the song into a dictionary (useful for JSON export)."""
        return {
            "id": self.id,
            "name": self.name,
            "artist": self.artist,
            "year_created": self.year_created,
            "year_reworked": self.year_reworked,
            "genre": self.genre,
            "bpm": self.bpm,
            "key": self.key,
            "link": self.link,
            "cover_path": self.cover_path,
            "story": self.story,
        }