<div align="center">

# Song Database

A local desktop app for cataloguing your own tracks: title, artist, genre, BPM, key, links, cover art, and the story behind each song.

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PySide6](https://img.shields.io/badge/PySide6-Qt6-41CD52?style=for-the-badge&logo=qt&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-D71F00?style=for-the-badge&logo=sqlalchemy&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-Database-003B57?style=for-the-badge&logo=sqlite&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

</div>

---

## Why This Exists

I produce music myself, and over time my tracks ended up scattered everywhere: half-finished ideas, reworks, different versions, all with no real system behind them. I kept losing track of which BPM or key a track was in, or where I'd even saved the link to a rough mix.

This project started as a way to fix that for myself, a simple local place to catalogue my own songs with title, artist, genre, BPM, key, a link to listen back, the cover, and the story behind each track. It's grown a bit since then, but that's still the core of it.

## Features

- **Full CRUD**: add, edit, and delete songs through a clean table view
- **Live search**: filter by title, artist, or genre as you type
- **Sortable columns**: click any header to sort ascending
- **Cover art**: attach an image per song, shown as a thumbnail in the table
- **Song links**: attach a Spotify/YouTube/SoundCloud link, opens in your browser with one click
- **Story field**: write the story behind a song, previewed in the table with a full-text tooltip on hover
- **Dark theme**: custom color palette, applied consistently across the whole app

## Screenshots

<div align="center">
<img src="assets/preview_1.png" width="800" alt="Main window with the song table"><br><br>
<img src="assets/preview_2.png" width="800" alt="Add/Edit song dialog"><br>
</div>

## Project Structure

```
songdatabase/
├── main.py                  # Entry point, applies the app-wide stylesheet
├── database/
│   ├── models.py             # SQLAlchemy schema (Song table)
│   ├── db.py                 # Engine/session setup, covers/ directory
│   └── crud.py                # Create/Read/Update/Delete operations
└── gui/
    ├── main_window.py         # Main window: search, table, sidebar
    ├── song_form.py            # Add/Edit dialog (incl. cover picker)
    └── song_table_model.py     # QAbstractTableModel adapter for the table view
```

The `database/` package has no knowledge of the GUI. It could be reused as is for a CLI tool or a future web version.

## Getting Started

**Requirements:** Python 3.11+

```bash
pip install PySide6 SQLAlchemy
python main.py
```

On first launch, the app creates:
- `songs.db`: the SQLite database
- `covers/`: folder for song cover images

### Updating an existing database

New fields (`link`, `cover_path`) are added via SQLAlchemy's `create_all()`, which only creates missing *tables*, not missing *columns*. If you already had a `songs.db` before these fields existed, migrate it once:

```bash
python -c "import sqlite3; c = sqlite3.connect('songs.db'); c.execute('ALTER TABLE songs ADD COLUMN link VARCHAR(500)'); c.execute('ALTER TABLE songs ADD COLUMN cover_path VARCHAR(500)'); c.commit()"
```

## Color Palette

The dark theme is built from this palette: [Color Hunt, 121358 / 232F72 / 2F578A / 36ADA3](https://colorhunt.co/palette/121358232f722f578a36ada3)

| | | | |
|---|---|---|---|
| `#121358` | `#232F72` | `#2F578A` | `#36ADA3` |

## Tech Stack

- **[PySide6](https://doc.qt.io/qtforpython/)**: GUI framework (Qt6 for Python)
- **[SQLAlchemy](https://www.sqlalchemy.org/)**: ORM for the data layer
- **[SQLite](https://www.sqlite.org/)**: embedded database, no server required

## License

Licensed under the [MIT License](LICENSE).