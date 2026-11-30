# Tests

The project has an automated [pytest](https://docs.pytest.org/) suite with **83 tests** in four files. It runs in a few seconds, needs no display, and never touches your real `songs.db` or `covers/` folder.

| File | Tests | What it protects |
|---|---:|---|
| [`tests/test_crud.py`](tests/test_crud.py) | 18 | Database layer: create, read, search, update, delete, cover files |
| [`tests/test_gui.py`](tests/test_gui.py) | 30 | Table model, main window, song form, icons |
| [`tests/test_seed.py`](tests/test_seed.py) | 6 | The example data script |
| [`tests/test_theme.py`](tests/test_theme.py) | 29 | Colour contrast and the stylesheet of both themes |

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

Useful variations:

```bash
pytest -v                      # one line per test
pytest tests/test_crud.py      # a single file
pytest -k search               # only tests with "search" in their name
```

Expected result:

```
83 passed in about 5s
```

## How the tests stay isolated

Shared setup lives in [`tests/conftest.py`](tests/conftest.py):

- `session` is a fresh in-memory SQLite database for every test.
- `covers_dir` redirects the covers folder (and the resolution of old relative cover paths) to a temporary folder, so tests can create and delete image files freely.
- `window` is a real `MainWindow` wired to that in-memory session.
- `QT_QPA_PLATFORM=offscreen` is set before Qt starts, so the GUI tests run on machines without a display, including CI.

## Database layer (`test_crud.py`)

Tests the functions in `database/crud.py` against an in-memory database.

| Area | What is checked |
|---|---|
| Create | The new song gets an id and a creation time. Unknown keys such as `id` are ignored. |
| Sorting | Songs sort by name by default and by any real column on request. Names that are not columns (for example `to_dict`) fall back to the name instead of failing. |
| Search | Matches title, artist, and genre, ignoring case. `%` and `_` are matched literally instead of acting as wildcards. Results follow the chosen sort order. |
| Update | Fields change as requested, `id` cannot be overwritten, and a missing song returns `None`. |
| Delete | Deleting removes the song and its cover file. Cover paths from older databases (`covers/x.jpg`) are resolved correctly. A cover outside the `covers/` folder is never deleted. Replacing a cover removes the old file. |
| Filter | Genre and BPM ranges work, including a BPM of `0`. |

## GUI (`test_gui.py`)

Tests the table model, the main window, and the song form with a real Qt event loop, without showing a window.

**Table model**
- Empty values show a dash, and a BPM of `0` is shown as `0`.
- Long stories are cut with an ellipsis, and the full text is in the tooltip.
- BPM is right-aligned and text is left-aligned, in cells and headers.
- The link cell hides its text when the clickable label is shown on top of it.

**Main window**
- The list is sorted and the counter reads "2 songs" (singular "1 song").
- Search filters the table, and it stays active after a reload, for example after saving or deleting. Clicking a column header keeps the search.
- The counter reads "1 of 2 songs" while searching, and the header shows which column is sorted.
- Links are only clickable for `http` and `https` addresses, and link HTML is escaped.
- Deleting asks first. "No" keeps the song, "Yes" removes it.
- The theme button switches the theme, recolours the links, and swaps its icon.

**Song form**
- Title and artist are required. Errors appear directly at the field and disappear after fixing it.
- BPM must be a number from 1 to 999. The values `abc`, `0`, `-5`, and `100000` are rejected.
- Editing pre-fills the fields, and saving updates the song.
- A picked cover is copied to `covers/` only when saving. Removing it deletes the file. If saving fails, the copied file is cleaned up again.

**Accessibility and icons**
- Edit and Delete have text and an accessible name such as "Delete Alpha". Icons never replace the text.
- Every icon name resolves in both themes, and the main buttons and form buttons have icons.

### What the UI states look like

These screenshots show the states that the tests above check.

| Empty catalogue | Search with a result count |
|---|---|
| ![Empty state with a prompt to add the first song](assets/tests/empty_state.png) | ![Search for "trance" showing "4 of 7 songs"](assets/tests/search_count.png) |
| `test_empty_state_for_empty_catalogue` | `test_count_label_when_searching` |

| Search without results | Inline form errors |
|---|---|
| ![Message that no songs match the search](assets/tests/no_results.png) | ![Add song dialog with errors at the title, artist, and BPM fields](assets/tests/form_errors.png) |
| `test_empty_state_for_no_search_results` | `test_form_requires_title_and_artist`, `test_form_rejects_invalid_bpm` |

Selected row and theme switch, covered by `test_theme_toggle_emits_signal_and_recolours_links`:

| Dark | Light |
|---|---|
| ![Main window, dark theme](assets/preview_1.png) | ![Main window, light theme](assets/preview_3.png) |

The BPM message of the form is below the visible part of the screenshot, because the dialog scrolls.

## Seed data (`test_seed.py`)

- `seed.py` adds all example songs and does not create duplicates when run twice.
- With `reset=True` it replaces existing songs.
- `build_seed_db` writes a separate file and replaces a damaged one.
- The command line refuses to overwrite a file named `songs.db`.
- Every example song has a title and an artist.

## Theme and contrast (`test_theme.py`)

The tests calculate [WCAG 2.2](https://www.w3.org/TR/WCAG22/#contrast-minimum) contrast ratios from the colours in `gui/theme.py`. Changing a colour so that text becomes hard to read makes a test fail.

| Pair | Required | Dark | Light |
|---|---:|---:|---:|
| Body text on app background | 7:1 | 16.3 | 17.1 |
| Body text on table and panels | 7:1 | 13.4 | 17.9 |
| Secondary text on app background | 4.5:1 | 7.0 | 7.2 |
| Secondary text on table and panels | 4.5:1 | 5.7 | 7.6 |
| Link and primary colour on panels | 4.5:1 | 5.3 | 5.5 |
| Button text on primary colour | 4.5:1 | 6.5 | 5.5 |
| Delete text on panels | 4.5:1 | 5.3 | 6.5 |
| Text on selected row | 4.5:1 | 8.6 | 15.8 |
| Link in selected row | 4.5:1 | 8.6 | 4.9 |
| Input border and focus ring | 3:1 | 7.0 and 6.5 | 7.2 and 5.2 |

More checks in this file:

- The brand teal `#36ADA3` stays the dark-mode primary colour. In the light theme it would only reach 2.7:1 on white, so a test makes sure it is not used there.
- Links in a selected row stay readable in both themes.
- The stylesheet contains the theme colours, 14 px text, the Segoe UI Variable font, and a 2 px focus ring.
- Qt accepts both stylesheets, and an unknown theme name falls back to the default.

## Adding a test

1. Put database tests in `tests/test_crud.py` and GUI tests in `tests/test_gui.py`.
2. Use the `session` fixture for data and the `window` fixture for the main window. Never open `songs.db` in a test.
3. Name the test after the behaviour, for example `test_search_survives_reload`.
4. Run `pytest` before pushing.
