import html
from urllib.parse import urlparse

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QLabel,
    QPushButton, QTableView, QAbstractItemView, QHeaderView, QMessageBox,
    QFrame
)
from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtGui import QPixmap, QKeySequence, QShortcut

from database.db import init_db, get_session, resolve_cover_path
from database.crud import get_all_songs, search_songs, delete_song, count_songs
from gui import icons, theme
from gui.song_table_model import SongTableModel
from gui.song_form import SongForm


class MainWindow(QMainWindow):
    """Main application window: sidebar, search bar and the song table."""

    theme_changed = Signal(str)

    # Stretch columns share what the fixed ones leave over. Widths are sized
    # so that all columns still fit at the 1280 px window width.
    COLUMN_MODES = {
        "cover_path": QHeaderView.Fixed,
        "name": QHeaderView.Stretch,
        "artist": QHeaderView.Stretch,
        "genre": QHeaderView.ResizeToContents,
        "bpm": QHeaderView.ResizeToContents,
        "key": QHeaderView.ResizeToContents,
        "year_created": QHeaderView.Fixed,
        "year_reworked": QHeaderView.Fixed,
        "story": QHeaderView.Interactive,
        "link": QHeaderView.Fixed,
        "actions": QHeaderView.Fixed,
    }
    COLUMN_WIDTHS = {
        "cover_path": 56, "year_created": 76, "year_reworked": 84,
        "story": 120, "link": 80, "actions": 176,
    }

    def __init__(self, theme_name: str = theme.DEFAULT_THEME):
        super().__init__()
        init_db()
        self.session = get_session()
        self.theme_name = theme_name

        self.setWindowTitle("Song Database")
        self.resize(1200, 700)
        self.setMinimumSize(1100, 500)

        self._sort_column = "name"

        self._build_layout()
        self._build_shortcuts()
        self._refresh_icons()
        self._load_songs()

    def _build_layout(self):
        """Builds all GUI elements."""
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(200)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(16, 24, 16, 24)
        sidebar_layout.setSpacing(8)

        title_label = QLabel("Song DB")
        title_label.setObjectName("sidebarTitle")
        sidebar_layout.addWidget(title_label)

        self.btn_add = QPushButton("Add song")
        self.btn_add.setToolTip("Add song (Ctrl+N)")
        self.btn_add.clicked.connect(self._open_add_form)
        sidebar_layout.addWidget(self.btn_add)

        sidebar_layout.addStretch()

        self.btn_theme = QPushButton()
        self.btn_theme.setObjectName("themeButton")
        self.btn_theme.clicked.connect(self._toggle_theme)
        sidebar_layout.addWidget(self.btn_theme)
        self._update_theme_button()

        root_layout.addWidget(sidebar)

        main_area = QWidget()
        main_layout = QVBoxLayout(main_area)
        main_layout.setContentsMargins(24, 24, 24, 16)
        main_layout.setSpacing(16)

        top_row = QHBoxLayout()
        top_row.setSpacing(16)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Search by title, artist, or genre")
        self.search_edit.setAccessibleName("Search songs")
        self.search_edit.setClearButtonEnabled(True)
        self.search_action = self.search_edit.addAction(
            icons.icon("search", self.theme_name, "text2"), QLineEdit.LeadingPosition
        )
        self.search_edit.setFixedHeight(40)
        self.search_edit.textChanged.connect(self._on_search)
        top_row.addWidget(self.search_edit)

        self.count_label = QLabel("0 songs")
        self.count_label.setObjectName("countLabel")
        top_row.addWidget(self.count_label)
        main_layout.addLayout(top_row)

        self.model = SongTableModel()
        self.table = QTableView()
        self.table.setAccessibleName("Songs")
        self.table.setModel(self.model)
        self.table.setAlternatingRowColors(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.setShowGrid(False)
        self.table.verticalHeader().setDefaultSectionSize(48)

        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        header.setMinimumSectionSize(48)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        header.setSortIndicatorShown(True)
        for index, (key, _) in enumerate(SongTableModel.COLUMNS):
            header.setSectionResizeMode(index, self.COLUMN_MODES[key])
            if key in self.COLUMN_WIDTHS:
                self.table.setColumnWidth(index, self.COLUMN_WIDTHS[key])
        header.sectionClicked.connect(self._on_header_clicked)
        self._update_sort_indicator()

        self.table.doubleClicked.connect(self._on_row_double_clicked)
        self.table.selectionModel().currentRowChanged.connect(self._refresh_links)

        main_layout.addWidget(self.table)

        self.empty_state = QWidget()
        empty_layout = QVBoxLayout(self.empty_state)
        empty_layout.setAlignment(Qt.AlignCenter)
        empty_layout.setSpacing(8)
        self.empty_title = QLabel()
        self.empty_title.setObjectName("emptyTitle")
        self.empty_title.setAlignment(Qt.AlignCenter)
        self.empty_body = QLabel()
        self.empty_body.setObjectName("emptyBody")
        self.empty_body.setAlignment(Qt.AlignCenter)
        self.empty_body.setWordWrap(True)
        self.empty_button = QPushButton("Add song")
        self.empty_button.clicked.connect(self._open_add_form)
        empty_layout.addStretch()
        empty_layout.addWidget(self.empty_title)
        empty_layout.addWidget(self.empty_body)
        empty_layout.addSpacing(8)
        empty_layout.addWidget(self.empty_button, alignment=Qt.AlignCenter)
        empty_layout.addStretch()
        main_layout.addWidget(self.empty_state)
        self.empty_state.hide()

        hint = QLabel("Double-click or press Enter to edit. Ctrl+N adds a song, Ctrl+F searches.")
        hint.setObjectName("hintLabel")
        main_layout.addWidget(hint)

        root_layout.addWidget(main_area)

    def _build_shortcuts(self):
        """Keyboard shortcuts so every main action works without the mouse."""
        QShortcut(QKeySequence("Ctrl+N"), self, activated=self._open_add_form)
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._focus_search)
        # Return (main keyboard) and Enter (numpad) are separate keys in Qt.
        for key in ("Return", "Enter"):
            QShortcut(
                QKeySequence(key), self.table, activated=self._edit_current_row,
                context=Qt.WidgetShortcut,
            )

    def _refresh_icons(self):
        """(Re)colours all static icons for the current theme."""
        t = self.theme_name
        self.btn_add.setIcon(icons.icon("add", t, "on_primary"))
        self.empty_button.setIcon(icons.icon("add", t, "on_primary"))
        self.search_action.setIcon(icons.icon("search", t, "text2"))
        target = "to_light" if t == "dark" else "to_dark"
        self.btn_theme.setIcon(icons.icon(target, t, "text"))

    def _focus_search(self):
        self.search_edit.setFocus()
        self.search_edit.selectAll()

    def _edit_current_row(self):
        index = self.table.currentIndex()
        if index.isValid():
            song = self.model.song_at(index.row())
            if song:
                self._on_edit(song)

    def _update_theme_button(self):
        target = theme.other_theme(self.theme_name)
        self.btn_theme.setText(f"{target.capitalize()} theme")

    def _toggle_theme(self):
        self.theme_name = theme.other_theme(self.theme_name)
        self._update_theme_button()
        self._refresh_icons()
        self.theme_changed.emit(self.theme_name)
        self._load_songs()  # link labels carry their colour in their HTML

    def _update_sort_indicator(self):
        keys = [k for k, _ in SongTableModel.COLUMNS]
        if self._sort_column in keys:
            self.table.horizontalHeader().setSortIndicator(
                keys.index(self._sort_column), Qt.AscendingOrder
            )

    def _on_header_clicked(self, section: int):
        """Sorts the song list ascending by the clicked column."""
        key, _ = SongTableModel.COLUMNS[section]
        if key == "actions":
            return
        self._sort_column = key
        self._update_sort_indicator()
        self._load_songs()

    def _load_songs(self):
        """Reloads the table, honouring the current search text and sort column."""
        query = self.search_edit.text().strip()
        if len(query) >= 2:
            songs = search_songs(self.session, query, order_by=self._sort_column)
        else:
            songs = get_all_songs(self.session, order_by=self._sort_column)
        self._show_songs(songs, searching=len(query) >= 2)

    def _on_search(self, text: str):
        """Called whenever the search field changes; re-runs the query."""
        self._load_songs()

    def _show_songs(self, songs: list, searching: bool = False):
        """Updates the model and rebuilds the Edit/Delete buttons for each row.

        Args:
            songs (list): songs to display.
            searching (bool): True if the list is filtered by a search term.
        """
        total = count_songs(self.session)
        if searching:
            self.count_label.setText(f"{len(songs)} of {total} songs")
        else:
            self.count_label.setText(f"{len(songs)} {'song' if len(songs) == 1 else 'songs'}")

        self.model.set_songs(songs)
        self._populate_covers(songs)
        self._populate_links(songs)
        self._populate_actions(songs)
        self._update_empty_state(len(songs), searching)

    def _update_empty_state(self, shown: int, searching: bool):
        """Explains why the table is empty and offers the next step."""
        if shown:
            self.empty_state.hide()
            self.table.show()
            return
        if searching:
            self.empty_title.setText("No songs match your search")
            self.empty_body.setText("Check the spelling or try a shorter search term.")
            self.empty_button.hide()
        else:
            self.empty_title.setText("Start your first song")
            self.empty_body.setText(
                "Add a track with its BPM, key, cover, and story to build your catalogue."
            )
            self.empty_button.show()
        self.table.hide()
        self.empty_state.show()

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
            cover = resolve_cover_path(song.cover_path)
            pixmap = QPixmap(str(cover)) if cover else QPixmap()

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
        """Embeds a clickable, underlined link label for every song that has one.

        Rows without a link keep the plain "-" text rendered by the model.
        """
        link_col = next(
            i for i, (key, _) in enumerate(SongTableModel.COLUMNS) if key == "link"
        )
        selected_row = self.table.currentIndex().row()

        for row, song in enumerate(songs):
            color = theme.link_color(self.theme_name, selected=(row == selected_row))
            index = self.model.index(row, link_col)
            if not song.link or not self._is_safe_link(song.link):
                self.table.setIndexWidget(index, None)
                continue

            href = html.escape(song.link.strip(), quote=True)
            label = QLabel(
                f'<a href="{href}" style="color:{color}; text-decoration:underline;">Open ↗</a>'
            )
            label.setObjectName("linkLabel")
            label.setOpenExternalLinks(True)
            label.setAlignment(Qt.AlignCenter)
            label.setAccessibleName(f"Open link for {song.name}")
            self.table.setIndexWidget(index, label)

    def _refresh_links(self, *_):
        """Re-colours the links so the one in the selected row stays readable."""
        self._populate_links([self.model.song_at(r) for r in range(self.model.rowCount())])

    @staticmethod
    def _is_safe_link(link: str) -> bool:
        """Only http(s) links may be opened from the table."""
        return urlparse(link.strip()).scheme in ("http", "https")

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
            container.setObjectName("actionsCell")
            layout = QHBoxLayout(container)
            layout.setContentsMargins(4, 4, 4, 4)
            layout.setSpacing(8)

            btn_edit = QPushButton("Edit")
            btn_edit.setObjectName("editButton")
            btn_edit.setFixedSize(72, 32)
            btn_edit.setIcon(icons.icon("edit", self.theme_name, "text"))
            btn_edit.setIconSize(QSize(16, 16))
            btn_edit.setAccessibleName(f"Edit {song.name}")
            btn_edit.clicked.connect(lambda checked=False, s=song: self._on_edit(s))

            btn_delete = QPushButton("Delete")
            btn_delete.setObjectName("deleteButton")
            btn_delete.setFixedSize(84, 32)
            btn_delete.setIcon(icons.icon("delete", self.theme_name, "danger"))
            btn_delete.setIconSize(QSize(16, 16))
            btn_delete.setAccessibleName(f"Delete {song.name}")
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

        The default button is "No" so a stray Enter never deletes anything.

        Args:
            song: the song to delete.
        """
        confirmed = QMessageBox.question(
            self,
            "Delete song",
            f"Delete '{song.name}' by {song.artist}? This can't be undone.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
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

    def closeEvent(self, event):
        """Closes the database connection when the window is closed."""
        self.session.close()
        event.accept()
