from typing import Optional
from PySide6.QtCore import Qt, QAbstractTableModel, QModelIndex
from database.models import Song


class SongTableModel(QAbstractTableModel):
    """Table model that exposes a list of Song objects to a QTableView.

    The last column ("Actions") is intentionally left empty here - it gets
    filled with real Edit/Delete QPushButtons via QTableView.setIndexWidget()
    after the model is populated, see MainWindow._populate_actions().
    """

    CENTERED_KEYS = ("bpm", "key", "year_created", "year_reworked")
    WIDGET_ONLY_KEYS = ("cover_path", "actions")  # rendered entirely via setIndexWidget
    STORY_PREVIEW_LENGTH = 60

    COLUMNS = (
        ("cover_path", "Cover"),
        ("name", "Title"),
        ("artist", "Artist"),
        ("genre", "Genre"),
        ("bpm", "BPM"),
        ("key", "Key"),
        ("year_created", "Created"),
        ("year_reworked", "Reworked"),
        ("story", "Story"),
        ("link", "Link"),
        ("actions", "Actions"),
    )

    def __init__(self, songs=None, parent=None):
        super().__init__(parent)
        self._songs = songs or []

    def set_songs(self, songs: list[Song]):
        """Replaces the model's data and notifies any attached views."""
        self.beginResetModel()
        self._songs = songs
        self.endResetModel()

    def song_at(self, row: int) -> Optional[Song]:
        """Returns the Song for a given row index, or None if out of range."""
        if 0 <= row < len(self._songs):
            return self._songs[row]
        return None

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._songs)

    def columnCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self.COLUMNS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role != Qt.DisplayRole or orientation != Qt.Horizontal:
            return None
        return self.COLUMNS[section][1]

    def data(self, index: QModelIndex, role=Qt.DisplayRole):
        if not index.isValid():
            return None

        song = self._songs[index.row()]
        key, _ = self.COLUMNS[index.column()]

        if key in self.WIDGET_ONLY_KEYS:
            return None  # filled with real widgets by the view, see MainWindow

        if key == "story":
            if role == Qt.DisplayRole:
                if not song.story:
                    return "-"
                if len(song.story) <= self.STORY_PREVIEW_LENGTH:
                    return song.story
                return song.story[: self.STORY_PREVIEW_LENGTH].rstrip() + "…"
            if role == Qt.ToolTipRole:
                return song.story or None
            return None

        if role == Qt.DisplayRole:
            value = getattr(song, key)
            return str(value) if value not in (None, "") else "-"

        if role == Qt.TextAlignmentRole and key in self.CENTERED_KEYS:
            return Qt.AlignCenter

        return None