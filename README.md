<div align="center">

# Song Database

A local desktop app for cataloguing your own tracks: title, artist, genre, BPM, key, links, cover art, and the story behind each song.

![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

<img src="assets/preview_1.png" width="800" alt="Main window with the song table in the dark theme">

</div>

## Why this exists

I produce music myself, and my tracks ended up scattered everywhere: half-finished ideas, reworks, different versions. I kept losing track of which BPM or key a track was in, or where I'd saved the link to a rough mix. This app is a simple local place to keep all of that.

Status: actively maintained, single-user, no network access.

## Features

- Add, edit, and delete songs from a table view, with a confirmation before anything is deleted
- Live search across title, artist, and genre; the search stays active while you edit or sort
- Sort by any column
- Cover art per song, shown as a thumbnail; the image is copied into the app's `covers/` folder
- One-click links (http and https only) to Spotify, YouTube, SoundCloud, or any other page
- A story field per song, previewed in the table with the full text as a tooltip
- Dark and light theme with checked contrast ratios, switchable in the sidebar
- Keyboard use: <kbd>Ctrl</kbd>+<kbd>N</kbd> adds a song, <kbd>Ctrl</kbd>+<kbd>F</kbd> focuses the search, <kbd>Enter</kbd> edits the selected row

## Requirements

- Python 3.13 (the version it is tested with)
- Windows, macOS, or Linux with a desktop environment (PySide6 needs a display)

## Installation

```bash
git clone https://github.com/TranceMeli/Songdatabase.git
cd Songdatabase
python -m venv .venv
.venv\Scripts\activate        # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Quick start

```bash
python main.py
```

On first launch the app creates `songs.db` (the SQLite database) and the `covers/` folder next to `main.py`. Both are ignored by Git.

To try it with example data first, build the sample database and point the app at it:

```bash
python seed.py
```

```powershell
$env:SONGDB_PATH = "seed.db"; python main.py
```

```bash
SONGDB_PATH=seed.db python main.py
```

`seed.py` writes a separate `seed.db` with seven example songs and never touches `songs.db`. It refuses to overwrite a file named `songs.db`.

## Configuration

| Variable | Description | Default |
|---|---|---|
| `SONGDB_PATH` | Path of the SQLite file the app uses | `songs.db` next to `main.py` |

The chosen theme is stored in your user settings (Qt `QSettings`, application name `SongDatabase`). On first start the app follows your system's light or dark mode.

## Screenshots

<div align="center">
<img src="assets/preview_3.png" width="800" alt="Main window in the light theme"><br><br>
<img src="assets/preview_2.png" width="420" alt="Edit song dialog in the dark theme">
</div>

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The tests use an in-memory database and a temporary covers folder, so your `songs.db` is never touched. They cover the database layer, the table model, the main window and form, the seed script, and the colour contrast of both themes (WCAG AA). A description of every test group, with screenshots, is in [tests.md](tests.md).

## Project structure

```
Songdatabase/
├── main.py                   # Entry point: theme, window icon, main window
├── seed.py                   # Builds seed.db with example songs
├── database/
│   ├── models.py             # SQLAlchemy schema (Song table)
│   ├── db.py                 # Engine/session setup, database and covers paths
│   └── crud.py               # Create/read/update/delete, search, cover cleanup
├── gui/
│   ├── main_window.py        # Sidebar, search, table, empty states, shortcuts
│   ├── song_form.py          # Add/Edit dialog with inline validation
│   ├── song_table_model.py   # QAbstractTableModel adapter for the table view
│   ├── theme.py              # Colour palettes, contrast helper, stylesheet
│   └── icons.py              # Icons from qtawesome, coloured per theme
├── tests/                    # pytest suite
└── assets/                   # App icon and README screenshots
```

The `database/` package knows nothing about the GUI, so it can be reused for a CLI tool or a web version.

## Updating an existing database

Databases created before the `link` and `cover_path` fields existed need those columns added once, because `create_all()` only creates missing tables, not missing columns:

```bash
python -c "import sqlite3; c = sqlite3.connect('songs.db'); c.execute('ALTER TABLE songs ADD COLUMN link VARCHAR(500)'); c.execute('ALTER TABLE songs ADD COLUMN cover_path VARCHAR(500)'); c.commit()"
```

## Contributing

Pull requests are welcome. Please run `pytest` before opening one and add a test for any behaviour you change.

## Help and support

Found a bug or have a question? Open an [issue](https://github.com/TranceMeli/Songdatabase/issues).

## License

Licensed under the [MIT License](LICENSE).
