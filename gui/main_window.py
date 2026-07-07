from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QLabel,
    QPushButton, QTableView, QAbstractItemView, QHeaderView, QMessageBox,
    QFrame
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap

from database.db import init_db, get_session
from database.crud import get_all_songs, search_songs, delete_song
from gui.song_table_model import SongTableModel
from gui.song_form import SongForm


class MainWindow(QMainWindow):
    """Main application window: sidebar, search bar and the song table."""

    def __init__(self):
        super().__init__()
        init_db()
        self.session = get_session()

        self.setWindowTitle("Song Database")
        self.resize(1200, 700)
        self.setMinimumSize(950, 500)

        self._sort_column = "name"

        self._build_layout()
        self._load_songs()

    def _build_layout(self):
        """Builds all GUI elements."""
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # --- Sidebar ---
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(200)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(20, 20, 20, 20)

        title_label = QLabel("Song DB")
        title_label.setObjectName("sidebarTitle")
        sidebar_layout.addWidget(title_label)

        btn_add = QPushButton("Add Song")
        btn_add.clicked.connect(self._open_add_form)
        sidebar_layout.addWidget(btn_add)

        # btn_export = QPushButton("Export")
        # btn_export.clicked.connect(self._export_songs)
        # sidebar_layout.addWidget(btn_export)
        # btn_import = QPushButton("Import MP3")
        # btn_import.clicked.connect(self._import_mp3)
        # sidebar_layout.addWidget(btn_import)

        sidebar_layout.addStretch()
        root_layout.addWidget(sidebar)

        # --- Main area ---
        main_area = QWidget()
        main_layout = QVBoxLayout(main_area)
        main_layout.setContentsMargins(10, 10, 10, 10)

        top_row = QHBoxLayout()
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search by title, artist, genre...")
        self.search_edit.setFixedHeight(36)
        self.search_edit.textChanged.connect(self._on_search)
        top_row.addWidget(self.search_edit)

        self.count_label = QLabel("0 Songs")
        top_row.addWidget(self.count_label)
        main_layout.addLayout(top_row)

        # --- Table ---
        self.model = SongTableModel()
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(52)

        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Fixed)              # Cover
        header.setSectionResizeMode(1, QHeaderView.Stretch)            # Title
        header.setSectionResizeMode(2, QHeaderView.Stretch)            # Artist
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)   # Genre
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)   # BPM
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)   # Key
        header.setSectionResizeMode(6, QHeaderView.ResizeToContents)   # Created
        header.setSectionResizeMode(7, QHeaderView.ResizeToContents)   # Reworked
        header.setSectionResizeMode(8, QHeaderView.Interactive)        # Story
        header.setSectionResizeMode(9, QHeaderView.Fixed)              # Link
        header.setSectionResizeMode(10, QHeaderView.Fixed)             # Actions
        self.table.setColumnWidth(0, 60)
        self.table.setColumnWidth(8, 220)
        self.table.setColumnWidth(9, 90)
        self.table.setColumnWidth(10, 170)
        header.sectionClicked.connect(self._on_header_clicked)

        self.table.doubleClicked.connect(self._on_row_double_clicked)

        main_layout.addWidget(self.table)
        root_layout.addWidget(main_area)

    def _on_header_clicked(self, section: int):
        """Sorts the song list ascending by the clicked column."""
        key, _ = SongTableModel.COLUMNS[section]
        if key == "actions":
            return
        self._sort_column = key
        songs = get_all_songs(self.session, order_by=key)
        self._show_songs(songs)

    def _load_songs(self):
        """Loads all songs from the database and refreshes the table."""
        songs = get_all_songs(self.session, order_by=self._sort_column)
        self._show_songs(songs)

    def _on_search(self, text: str):
        """Called whenever the search field changes; re-runs the query."""
        query = text.strip()
        if len(query) >= 2:
            songs = search_songs(self.session, query)
        else:
            songs = get_all_songs(self.session, order_by=self._sort_column)
        self._show_songs(songs)

    def _show_songs(self, songs: list):
        """Updates the model and rebuilds the Edit/Delete buttons for each row.

        Args:
            songs (list): songs to display.
        """
        self.count_label.setText(f"{len(songs)} Songs")
        self.model.set_songs(songs)
        self._populate_covers(songs)
        self._populate_links(songs)
        self._populate_actions(songs)

    def _populate_covers(self, songs: list):
        """Embeds a small thumbnail for every song that has a valid cover image.

        Rows without a cover (or with a missing/broken file) show a plain
        "-" placeholder instead.
        """
        cover_col = next(
            i for i, (key, _) in enumerate(SongTableModel.COLUMNS) if key == "cover_path"
        )

        for row, song in enumerate(songs):
            index = self.model.index(row, cover_col)
            pixmap = QPixmap(song.cover_path) if song.cover_path else QPixmap()

            label = QLabel()
            label.setAlignment(Qt.AlignCenter)
            if pixmap.isNull():
                label.setText("-")
            else:
                scaled = pixmap.scaled(
                    40, 40, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation
                )
                label.setPixmap(scaled)
            self.table.setIndexWidget(index, label)

    def _populate_links(self, songs: list):
        """Embeds a clickable link label for every song that has one.

        Rows without a link keep the plain "-" text rendered by the model.
        """
        link_col = next(
            i for i, (key, _) in enumerate(SongTableModel.COLUMNS) if key == "link"
        )

        for row, song in enumerate(songs):
            index = self.model.index(row, link_col)
            if not song.link:
                self.table.setIndexWidget(index, None)
                continue

            label = QLabel(f'<a href="{song.link}" style="color:#36ADA3;">Open ↗</a>')
            label.setObjectName("linkLabel")
            label.setOpenExternalLinks(True)
            label.setAlignment(Qt.AlignCenter)
            self.table.setIndexWidget(index, label)

    def _populate_actions(self, songs: list):
        """Embeds real Edit/Delete QPushButtons into the Actions column.

        QTableView doesn't support widgets inside cells natively, so actual
        QPushButtons are placed on top of the model via setIndexWidget()
        after every reset. Since row order changes on sort/search, this has
        to be redone each time the model is repopulated.
        """
        actions_col = len(SongTableModel.COLUMNS) - 1

        for row, song in enumerate(songs):
            container = QWidget()
            layout = QHBoxLayout(container)
            layout.setContentsMargins(6, 4, 6, 4)
            layout.setSpacing(6)

            btn_edit = QPushButton("Edit")
            btn_edit.setObjectName("editButton")
            btn_edit.setFixedSize(60, 28)
            btn_edit.clicked.connect(lambda checked=False, s=song: self._on_edit(s))

            btn_delete = QPushButton("Delete")
            btn_delete.setObjectName("deleteButton")
            btn_delete.setFixedSize(60, 28)
            btn_delete.clicked.connect(lambda checked=False, s=song: self._on_delete(s))

            layout.addWidget(btn_edit)
            layout.addWidget(btn_delete)

            index = self.model.index(row, actions_col)
            self.table.setIndexWidget(index, container)

    def _on_row_double_clicked(self, index):
        """Double-clicking a row (outside the Actions column) opens it for editing."""
        actions_col = len(SongTableModel.COLUMNS) - 1
        if index.column() == actions_col:
            return
        song = self.model.song_at(index.row())
        if song:
            self._on_edit(song)

    def _on_delete(self, song):
        """Asks for confirmation, then deletes the song if confirmed.

        Args:
            song: the song to delete.
        """
        confirmed = QMessageBox.question(
            self,
            "Delete Song",
            f"Do you really want to delete '{song.name}' by {song.artist}?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if confirmed != QMessageBox.Yes:
            return
        delete_song(self.session, song.id)
        self._load_songs()

    def _on_edit(self, song):
        """Opens the song form pre-filled for editing.

        Args:
            song: the song to edit.
        """
        dialog = SongForm(self, self.session, on_save=self._load_songs, song=song)
        dialog.exec()

    def _open_add_form(self):
        dialog = SongForm(self, self.session, on_save=self._load_songs)
        dialog.exec()

    def _export_songs(self):
        pass

    def _import_mp3(self):
        pass

    def closeEvent(self, event):
        """Closes the database connection when the window is closed."""
        self.session.close()
        event.accept()