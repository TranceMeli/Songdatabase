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
from database import db
from gui import icons
from database.db import resolve_cover_path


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
        self.theme_name = getattr(parent, "theme_name", "dark")
        self._new_cover_source = None  # path picked via dialog, copied only on save
        self._errors = {}  # field key -> (entry, inline error label)

        self.setWindowTitle("Edit song" if song else "Add song")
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

    def _label(self, text: str) -> QLabel:
        """A visible field label, shown above its field."""
        label = QLabel(text)
        label.setObjectName("fieldLabel")
        return label

    def _with_error(self, key: str, entry) -> QWidget:
        """Wraps an input with an inline error label shown directly below it."""
        container = QWidget()
        box = QVBoxLayout(container)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(4)
        box.addWidget(entry)
        error = QLabel("")
        error.setObjectName("errorLabel")
        error.setWordWrap(True)
        error.hide()
        box.addWidget(error)
        self._errors[key] = (entry, error)
        entry.setAccessibleName(key.replace("_", " ").capitalize())
        return container

    def _set_error(self, key: str, message: str):
        """Shows (or clears, if message is empty) the inline error of a field."""
        entry, error = self._errors[key]
        error.setText(f"{chr(0x26a0)} {message}" if message else "")
        error.setVisible(bool(message))
        entry.setProperty("invalid", bool(message))
        entry.style().unpolish(entry)
        entry.style().polish(entry)

    def _clear_errors(self):
        for key in self._errors:
            self._set_error(key, "")
        self.label_status.setText("")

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
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(16)

        title = QLabel("Edit song" if self.song else "Add song")
        title.setObjectName("formTitle")
        layout.addWidget(title)

        cover_row = QHBoxLayout()

        self.cover_preview = QLabel()
        self.cover_preview.setObjectName("coverPreview")
        self.cover_preview.setFixedSize(80, 80)
        self.cover_preview.setAlignment(Qt.AlignCenter)
        self.cover_preview.setText("No cover")
        cover_row.addWidget(self.cover_preview)

        cover_btn_col = QVBoxLayout()
        btn_choose_cover = QPushButton("Choose cover")
        btn_choose_cover.setIcon(icons.icon("cover", self.theme_name, "on_primary"))
        btn_choose_cover.clicked.connect(self._choose_cover)
        cover_btn_col.addWidget(btn_choose_cover)

        btn_remove_cover = QPushButton("Remove cover")
        btn_remove_cover.setObjectName("cancelButton")
        btn_remove_cover.setIcon(icons.icon("remove", self.theme_name, "text"))
        btn_remove_cover.clicked.connect(self._remove_cover)
        cover_btn_col.addWidget(btn_remove_cover)
        cover_btn_col.addStretch()

        cover_row.addLayout(cover_btn_col)
        cover_row.addStretch()
        layout.addLayout(cover_row)

        form = QFormLayout()
        form.setSpacing(16)
        form.setRowWrapPolicy(QFormLayout.WrapAllRows)

        self.entry_name = QLineEdit()
        self.entry_name.setPlaceholderText("Song title")
        form.addRow(self._label("Title *"), self._with_error("name", self.entry_name))

        self.entry_artist = QLineEdit()
        self.entry_artist.setPlaceholderText("Morgeneule")
        form.addRow(self._label("Artist *"), self._with_error("artist", self.entry_artist))

        self.entry_year_created = QLineEdit()
        self.entry_year_created.setPlaceholderText("2023")
        form.addRow(self._label("Year created"), self._with_error("year_created", self.entry_year_created))

        self.entry_year_reworked = QLineEdit()
        self.entry_year_reworked.setPlaceholderText("2026")
        form.addRow(self._label("Year reworked"), self._with_error("year_reworked", self.entry_year_reworked))

        self.entry_genre = QLineEdit()
        self.entry_genre.setPlaceholderText("Trance")
        form.addRow(self._label("Genre"), self._with_error("genre", self.entry_genre))

        self.entry_bpm = QLineEdit()
        self.entry_bpm.setPlaceholderText("138")
        form.addRow(self._label("BPM"), self._with_error("bpm", self.entry_bpm))

        self.entry_key = QLineEdit()
        self.entry_key.setPlaceholderText("Fm")
        form.addRow(self._label("Key"), self._with_error("key", self.entry_key))

        self.entry_link = QLineEdit()
        self.entry_link.setPlaceholderText("https://open.spotify.com/track/...")
        form.addRow(self._label("Link"), self._with_error("link", self.entry_link))

        layout.addLayout(form)

        layout.addWidget(self._label("Story"))
        self.entry_story = QTextEdit()
        self.entry_story.setTabChangesFocus(True)
        self.entry_story.setFixedHeight(120)
        self.entry_story.setAccessibleName("Story")
        layout.addWidget(self.entry_story)

        hint = QLabel("* Required fields")
        hint.setObjectName("hintLabel")
        layout.addWidget(hint)

        self.label_status = QLabel("")
        self.label_status.setObjectName("statusLabel")
        layout.addWidget(self.label_status)

        scroll_area.setWidget(content)
        outer_layout.addWidget(scroll_area)

        footer = QWidget()
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(24, 16, 24, 24)
        footer_layout.setSpacing(12)

        btn_save = QPushButton("Save")
        btn_save.setIcon(icons.icon("save", self.theme_name, "on_primary"))
        btn_save.setDefault(True)
        btn_save.clicked.connect(self._on_save)
        btn_cancel = QPushButton("Cancel")
        btn_cancel.setObjectName("cancelButton")
        btn_cancel.clicked.connect(self.reject)
        footer_layout.addWidget(btn_save)
        footer_layout.addWidget(btn_cancel)
        footer_layout.addStretch()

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
        self.cover_preview.setText("No cover")

    def _show_preview(self, image_path: Path):
        """Displays a scaled preview of the given image file, if it loads."""
        pixmap = QPixmap(str(image_path))
        if pixmap.isNull():
            self.cover_preview.setText("No cover")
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
            str: the absolute path of the copy, which is what gets stored on the song.
        """
        source = Path(source_path)
        unique_name = f"{uuid.uuid4().hex}{source.suffix.lower()}"
        db.COVERS_DIR.mkdir(parents=True, exist_ok=True)
        destination = db.COVERS_DIR / unique_name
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
            self._show_preview(resolve_cover_path(self.song.cover_path))

    def _on_save(self):
        """Reads all fields, validates them, and saves to the database."""
        name = self.entry_name.text().strip()
        artist = self.entry_artist.text().strip()

        self._clear_errors()
        problems = False
        if not name:
            self._set_error("name", "Enter a title")
            problems = True
        if not artist:
            self._set_error("artist", "Enter an artist")
            problems = True

        bpm = None
        bpm_str = self.entry_bpm.text().strip()
        if bpm_str:
            try:
                bpm = int(bpm_str)
            except ValueError:
                self._set_error("bpm", "BPM must be a number")
                problems = True
            else:
                if not 1 <= bpm <= 999:
                    self._set_error("bpm", "BPM must be between 1 and 999")
                    problems = True
        if problems:
            return

        cover_path = self.song.cover_path if self.song else None
        new_cover_file = None
        if self._new_cover_source == "__remove__":
            cover_path = None
        elif self._new_cover_source:
            try:
                cover_path = new_cover_file = self._save_cover_file(self._new_cover_source)
            except OSError as exc:
                self.label_status.setText(f"Could not copy cover: {exc}")
                return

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

        try:
            if self.song:
                update_song(self.session, self.song.id, data)
            else:
                create_song(self.session, data)
        except Exception as exc:
            self.session.rollback()
            if new_cover_file:
                Path(new_cover_file).unlink(missing_ok=True)
            self.label_status.setText(f"Could not save: {exc}")
            return

        self.on_save()
        self.accept()