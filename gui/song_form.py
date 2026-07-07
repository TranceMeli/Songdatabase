import shutil
import uuid
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QGuiApplication
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QHBoxLayout, QLineEdit, QTextEdit,
    QLabel, QPushButton, QFileDialog, QScrollArea, QWidget
)
from database.crud import create_song, update_song
from database.db import COVERS_DIR


class SongForm(QDialog):
    """Modal dialog for creating or editing a song.

    Args:
        parent: parent window.
        session: active database session.
        on_save: callback invoked after a successful save.
        song: existing Song to edit, or None to create a new one.
    """

    def __init__(self, parent, session, on_save, song=None):
        super().__init__(parent)

        self.session = session
        self.on_save = on_save
        self.song = song
        self._new_cover_source = None  # path picked via dialog, copied only on save

        self.setWindowTitle("Edit Song" if song else "Add Song")
        self.setMinimumWidth(420)
        self.setModal(True)
        self._apply_screen_aware_size()

        self._build_form()
        if self.song:
            self._fill_fields()

    def _apply_screen_aware_size(self):
        """Caps the dialog's height to the available screen so it can never
        extend past the bottom (or top) of the screen, regardless of how
        many fields the form ends up needing."""
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        available = screen.availableGeometry()
        max_height = int(available.height() * 0.9)
        self.setMaximumHeight(max_height)
        self.resize(460, min(650, max_height))

    def _build_form(self):
        """Builds all form fields.

        The form fields live inside a QScrollArea so the dialog never has to
        grow taller than the screen - if there isn't enough room, the user
        scrolls within the dialog instead of the window overflowing the
        screen. Save/Cancel stay fixed at the bottom, always visible.
        """
        outer_layout = QVBoxLayout(self)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QScrollArea.NoFrame)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel("Edit Song" if self.song else "Add New Song")
        title.setObjectName("formTitle")
        layout.addWidget(title)

        # --- Cover picker ---
        cover_row = QHBoxLayout()

        self.cover_preview = QLabel()
        self.cover_preview.setObjectName("coverPreview")
        self.cover_preview.setFixedSize(90, 90)
        self.cover_preview.setAlignment(Qt.AlignCenter)
        self.cover_preview.setText("No\nCover")
        cover_row.addWidget(self.cover_preview)

        cover_btn_col = QVBoxLayout()
        btn_choose_cover = QPushButton("Choose Cover...")
        btn_choose_cover.clicked.connect(self._choose_cover)
        cover_btn_col.addWidget(btn_choose_cover)

        btn_remove_cover = QPushButton("Remove Cover")
        btn_remove_cover.setObjectName("cancelButton")
        btn_remove_cover.clicked.connect(self._remove_cover)
        cover_btn_col.addWidget(btn_remove_cover)
        cover_btn_col.addStretch()

        cover_row.addLayout(cover_btn_col)
        cover_row.addStretch()
        layout.addLayout(cover_row)

        form = QFormLayout()
        form.setSpacing(10)

        self.entry_name = QLineEdit()
        self.entry_name.setPlaceholderText("Song title")
        form.addRow("Title *", self.entry_name)

        self.entry_artist = QLineEdit()
        self.entry_artist.setPlaceholderText("Morgeneule")
        form.addRow("Artist *", self.entry_artist)

        self.entry_year_created = QLineEdit()
        self.entry_year_created.setPlaceholderText("2023")
        form.addRow("Year Created", self.entry_year_created)

        self.entry_year_reworked = QLineEdit()
        self.entry_year_reworked.setPlaceholderText("2026")
        form.addRow("Year Reworked", self.entry_year_reworked)

        self.entry_genre = QLineEdit()
        self.entry_genre.setPlaceholderText("Trance")
        form.addRow("Genre", self.entry_genre)

        self.entry_bpm = QLineEdit()
        self.entry_bpm.setPlaceholderText("138")
        form.addRow("BPM", self.entry_bpm)

        self.entry_key = QLineEdit()
        self.entry_key.setPlaceholderText("Fm")
        form.addRow("Key", self.entry_key)

        self.entry_link = QLineEdit()
        self.entry_link.setPlaceholderText("https://open.spotify.com/track/...")
        form.addRow("Link", self.entry_link)

        layout.addLayout(form)

        layout.addWidget(QLabel("Story"))
        self.entry_story = QTextEdit()
        self.entry_story.setFixedHeight(120)
        layout.addWidget(self.entry_story)

        hint = QLabel("* Required fields")
        hint.setObjectName("hintLabel")
        layout.addWidget(hint)

        self.label_status = QLabel("")
        self.label_status.setObjectName("statusLabel")
        layout.addWidget(self.label_status)

        scroll_area.setWidget(content)
        outer_layout.addWidget(scroll_area)

        # --- Fixed footer (always visible, never scrolls away) ---
        footer = QWidget()
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(20, 12, 20, 20)

        btn_save = QPushButton("Save")
        btn_save.clicked.connect(self._on_save)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("cancelButton")
        btn_cancel.clicked.connect(self.reject)
        footer_layout.addWidget(btn_save)
        footer_layout.addWidget(btn_cancel)

        outer_layout.addWidget(footer)

    def _choose_cover(self):
        """Opens a file picker for an image and shows an immediate preview.

        The file is only copied into the covers/ directory on save, so
        cancelling the dialog leaves no orphaned files behind.
        """
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Choose Cover Image",
            "",
            "Images (*.png *.jpg *.jpeg *.webp *.bmp)"
        )
        if not file_path:
            return
        self._new_cover_source = file_path
        self._show_preview(Path(file_path))

    def _remove_cover(self):
        """Clears the cover selection (existing cover will be dropped on save)."""
        self._new_cover_source = "__remove__"
        self.cover_preview.setPixmap(QPixmap())
        self.cover_preview.setText("No\nCover")

    def _show_preview(self, image_path: Path):
        """Displays a scaled preview of the given image file, if it loads."""
        pixmap = QPixmap(str(image_path))
        if pixmap.isNull():
            self.cover_preview.setText("No\nCover")
            return
        scaled = pixmap.scaled(
            self.cover_preview.width(), self.cover_preview.height(),
            Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
        )
        self.cover_preview.setPixmap(scaled)

    def _save_cover_file(self, source_path: str) -> str:
        """Copies a picked image into the covers/ directory under a unique name.

        Args:
            source_path: path to the image the user picked.

        Returns:
            str: the relative path to store on the song (e.g. "covers/abc123.jpg").
        """
        source = Path(source_path)
        unique_name = f"{uuid.uuid4().hex}{source.suffix.lower()}"
        destination = COVERS_DIR / unique_name
        shutil.copy(source, destination)
        return str(destination)

    def _fill_fields(self):
        """Pre-fills the form fields when editing an existing song."""
        self.entry_name.setText(self.song.name or "")
        self.entry_artist.setText(self.song.artist or "")
        self.entry_year_created.setText(self.song.year_created or "")
        self.entry_year_reworked.setText(self.song.year_reworked or "")
        self.entry_genre.setText(self.song.genre or "")
        self.entry_bpm.setText(str(self.song.bpm) if self.song.bpm else "")
        self.entry_key.setText(self.song.key or "")
        self.entry_link.setText(self.song.link or "")
        if self.song.story:
            self.entry_story.setPlainText(self.song.story)
        if self.song.cover_path:
            self._show_preview(Path(self.song.cover_path))

    def _on_save(self):
        """Reads all fields, validates them, and saves to the database."""
        name = self.entry_name.text().strip()
        artist = self.entry_artist.text().strip()

        if not name or not artist:
            self.label_status.setText("Please fill in title and artist!")
            return

        bpm = None
        bpm_str = self.entry_bpm.text().strip()
        if bpm_str:
            try:
                bpm = int(bpm_str)
            except ValueError:
                self.label_status.setText("BPM must be a number!")
                return

        cover_path = self.song.cover_path if self.song else None
        if self._new_cover_source == "__remove__":
            cover_path = None
        elif self._new_cover_source:
            cover_path = self._save_cover_file(self._new_cover_source)

        data = {
            "name": name,
            "artist": artist,
            "year_created": self.entry_year_created.text().strip() or None,
            "year_reworked": self.entry_year_reworked.text().strip() or None,
            "genre": self.entry_genre.text().strip() or None,
            "bpm": bpm,
            "key": self.entry_key.text().strip() or None,
            "link": self.entry_link.text().strip() or None,
            "cover_path": cover_path,
            "story": self.entry_story.toPlainText().strip() or None,
        }

        if self.song:
            update_song(self.session, self.song.id, data)
        else:
            create_song(self.session, data)

        self.on_save()
        self.accept()