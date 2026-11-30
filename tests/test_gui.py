from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from database import crud
from gui.song_form import SongForm
from gui.song_table_model import SongTableModel


def add(session, **kw):
    data = {"name": "Alpha", "artist": "Meli"}
    data.update(kw)
    return crud.create_song(session, data)


def col(key):
    return [k for k, _ in SongTableModel.COLUMNS].index(key)


def test_model_shows_dash_for_empty_values(qapp, session):
    model = SongTableModel([add(session)])
    assert model.data(model.index(0, col("genre"))) == "-"
    assert model.data(model.index(0, col("name"))) == "Alpha"


def test_model_bpm_zero_is_displayed(qapp, session):
    model = SongTableModel([add(session, bpm=0)])
    assert model.data(model.index(0, col("bpm"))) == "0"


def test_model_story_preview_and_tooltip(qapp, session):
    story = "x" * 100
    model = SongTableModel([add(session, story=story)])
    idx = model.index(0, col("story"))
    preview = model.data(idx)
    assert preview.endswith("…")
    assert len(preview) <= SongTableModel.STORY_PREVIEW_LENGTH + 1
    assert model.data(idx, Qt.ToolTipRole) == story


def test_model_song_at_bounds(qapp, session):
    model = SongTableModel([add(session)])
    assert model.song_at(0).name == "Alpha"
    assert model.song_at(1) is None
    assert model.song_at(-1) is None


def names(window):
    return [window.model.song_at(i).name for i in range(window.model.rowCount())]


def test_window_lists_songs_and_count(window, session):
    add(session, name="B")
    add(session, name="A")
    window._load_songs()
    assert names(window) == ["A", "B"]
    assert window.count_label.text() == "2 songs"


def test_search_filters_and_survives_reload(window, session):
    add(session, name="Sunrise")
    add(session, name="Moon")
    window._load_songs()
    window.search_edit.setText("sun")
    assert names(window) == ["Sunrise"]
    # e.g. after saving or deleting a song the search must stay active
    window._load_songs()
    assert names(window) == ["Sunrise"]


def test_header_sort_keeps_search(window, session):
    add(session, name="Sunrise", bpm=150)
    add(session, name="Sunset", bpm=120)
    add(session, name="Moon", bpm=100)
    window._load_songs()
    window.search_edit.setText("sun")
    window._on_header_clicked(col("bpm"))
    assert names(window) == ["Sunset", "Sunrise"]


def test_link_widget_only_for_http_links(window, session):
    add(session, name="A", link="https://example.com/x")
    add(session, name="B", link="javascript:alert(1)")
    add(session, name="C")
    window._load_songs()
    widgets = [
        window.table.indexWidget(window.model.index(r, col("link"))) for r in range(3)
    ]
    assert isinstance(widgets[0], QLabel)
    assert "https://example.com/x" in widgets[0].text()
    assert widgets[1] is None
    assert widgets[2] is None


def test_link_is_html_escaped(window, session):
    add(session, link='https://e.com/"><b>x</b>')
    window._load_songs()
    label = window.table.indexWidget(window.model.index(0, col("link")))
    assert "<b>" not in label.text()


def test_delete_confirmed_and_declined(window, session, monkeypatch):
    from gui import main_window
    song = add(session)
    window._load_songs()

    monkeypatch.setattr(
        main_window.QMessageBox, "question", lambda *a, **k: main_window.QMessageBox.No
    )
    window._on_delete(song)
    assert window.model.rowCount() == 1

    monkeypatch.setattr(
        main_window.QMessageBox, "question", lambda *a, **k: main_window.QMessageBox.Yes
    )
    window._on_delete(song)
    assert window.model.rowCount() == 0


def make_form(window, session, song=None):
    return SongForm(window, session, on_save=window._load_songs, song=song)


def test_form_requires_title_and_artist(window, session):
    form = make_form(window, session)
    form._on_save()
    assert "title" in form._errors["name"][1].text()
    assert "artist" in form._errors["artist"][1].text()
    assert form._errors["name"][0].property("invalid") is True
    assert crud.get_all_songs(session) == []


def test_form_creates_song(window, session):
    form = make_form(window, session)
    form.entry_name.setText("  New  ")
    form.entry_artist.setText("Meli")
    form.entry_bpm.setText("140")
    form.entry_story.setPlainText("hello")
    form._on_save()
    song = crud.get_all_songs(session)[0]
    assert (song.name, song.bpm, song.story, song.genre) == ("New", 140, "hello", None)
    assert window.model.rowCount() == 1


def test_form_rejects_invalid_bpm(window, session):
    for bad in ("abc", "0", "-5", "100000"):
        form = make_form(window, session)
        form.entry_name.setText("N")
        form.entry_artist.setText("A")
        form.entry_bpm.setText(bad)
        form._on_save()
        assert "BPM" in form._errors["bpm"][1].text(), bad
    assert crud.get_all_songs(session) == []


def test_form_edit_prefills_and_updates(window, session):
    song = add(session, genre="House", bpm=124)
    form = make_form(window, session, song=song)
    assert form.entry_name.text() == "Alpha"
    assert form.entry_bpm.text() == "124"
    form.entry_genre.setText("")
    form._on_save()
    assert crud.get_all_songs(session)[0].genre is None


def test_form_cover_copied_on_save_and_removed(window, session, covers_dir, tmp_path):
    source = tmp_path / "pic.PNG"
    source.write_bytes(b"not really an image")
    form = make_form(window, session)
    form.entry_name.setText("N")
    form.entry_artist.setText("A")
    form._new_cover_source = str(source)
    assert list(covers_dir.iterdir()) == []  # nothing copied before save
    form._on_save()
    song = crud.get_all_songs(session)[0]
    assert song.cover_path.endswith(".png")
    assert len(list(covers_dir.iterdir())) == 1

    edit = make_form(window, session, song=song)
    edit._remove_cover()
    edit._on_save()
    assert crud.get_all_songs(session)[0].cover_path is None
    assert list(covers_dir.iterdir()) == []  # old file cleaned up


def test_form_failed_save_cleans_up_new_cover(
    window, session, covers_dir, tmp_path, monkeypatch
):
    from gui import song_form

    def boom(*args, **kwargs):
        raise RuntimeError("boom")

    source = tmp_path / "pic.jpg"
    source.write_bytes(b"x")
    monkeypatch.setattr(song_form, "create_song", boom)
    form = make_form(window, session)
    form.entry_name.setText("N")
    form.entry_artist.setText("A")
    form._new_cover_source = str(source)
    form._on_save()
    assert "boom" in form.label_status.text()
    assert list(covers_dir.iterdir()) == []


def test_form_errors_clear_after_fixing(window, session):
    form = make_form(window, session)
    form._on_save()
    form.entry_name.setText("N")
    form.entry_artist.setText("A")
    form._on_save()
    assert form._errors["name"][1].text() == ""
    assert crud.count_songs(session) == 1


def test_bpm_column_right_aligned_and_text_left(qapp, session):
    model = SongTableModel([add(session, bpm=120)])
    bpm = model.data(model.index(0, col("bpm")), Qt.TextAlignmentRole)
    name = model.data(model.index(0, col("name")), Qt.TextAlignmentRole)
    assert bpm & int(Qt.AlignRight)
    assert name & int(Qt.AlignLeft)
    header = model.headerData(col("bpm"), Qt.Horizontal, Qt.TextAlignmentRole)
    assert header & int(Qt.AlignRight)


def test_count_label_when_searching(window, session):
    add(session, name="Sunrise")
    add(session, name="Moon")
    window._load_songs()
    assert window.count_label.text() == "2 songs"
    window.search_edit.setText("sun")
    assert window.count_label.text() == "1 of 2 songs"


def test_single_song_uses_singular(window, session):
    add(session)
    window._load_songs()
    assert window.count_label.text() == "1 song"


def test_empty_state_for_empty_catalogue(window):
    assert window.table.isHidden()
    assert not window.empty_state.isHidden()
    assert window.empty_title.text() == "Start your first song"
    assert not window.empty_button.isHidden()


def test_empty_state_for_no_search_results(window, session):
    add(session, name="Sunrise")
    window._load_songs()
    assert not window.table.isHidden()
    window.search_edit.setText("zzz")
    assert window.table.isHidden()
    assert "No songs match" in window.empty_title.text()
    assert window.empty_button.isHidden()
    window.search_edit.setText("")
    assert not window.table.isHidden()


def test_sort_indicator_follows_sort_column(window, session):
    add(session)
    window._on_header_clicked(col("bpm"))
    assert window.table.horizontalHeader().sortIndicatorSection() == col("bpm")


def test_theme_toggle_emits_signal_and_recolours_links(window, session):
    add(session, link="https://example.com")
    window._load_songs()
    seen = []
    window.theme_changed.connect(seen.append)
    dark_link = window.table.indexWidget(window.model.index(0, col("link"))).text()
    window._toggle_theme()
    light_link = window.table.indexWidget(window.model.index(0, col("link"))).text()
    assert seen == ["light"]
    assert window.btn_theme.text() == "Dark theme"
    assert dark_link != light_link
    assert "underline" in light_link


def test_action_buttons_have_text_and_accessible_names(window, session):
    add(session, name="Alpha")
    window._load_songs()
    container = window.table.indexWidget(window.model.index(0, len(SongTableModel.COLUMNS) - 1))
    buttons = {b.text(): b for b in container.findChildren(__import__("PySide6.QtWidgets", fromlist=["QPushButton"]).QPushButton)}
    assert set(buttons) == {"Edit", "Delete"}
    assert buttons["Delete"].accessibleName() == "Delete Alpha"
    assert buttons["Edit"].height() >= 32


def test_model_hides_link_text_behind_clickable_label(qapp, session):
    model = SongTableModel([add(session, link="https://x.y"), add(session, name="B")])
    assert model.data(model.index(0, col("link"))) is None
    assert model.data(model.index(1, col("link"))) == "-"


def test_all_icon_names_resolve_in_both_themes(qapp):
    from gui import icons, theme
    for name in theme.PALETTES:
        for key in icons.NAMES:
            assert not icons.icon(key, name).isNull(), key


def test_buttons_have_icons_and_text(window, session):
    from PySide6.QtWidgets import QPushButton
    add(session, name="Alpha")
    window._load_songs()
    assert not window.btn_add.icon().isNull() and window.btn_add.text() == "Add song"
    assert not window.search_action.icon().isNull()
    container = window.table.indexWidget(window.model.index(0, len(SongTableModel.COLUMNS) - 1))
    for button in container.findChildren(QPushButton):
        assert not button.icon().isNull()
        assert button.text()  # icons never replace the text


def test_theme_toggle_changes_icon_for_theme_button(window):
    before = window.btn_theme.icon().cacheKey()
    window._toggle_theme()
    assert window.btn_theme.icon().cacheKey() != before


def test_form_buttons_have_icons(window, session):
    from PySide6.QtWidgets import QPushButton
    form = make_form(window, session)
    icon_texts = {b.text() for b in form.findChildren(QPushButton) if not b.icon().isNull()}
    assert {"Save", "Choose cover", "Remove cover"} <= icon_texts
