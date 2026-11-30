from database import crud


def make(session, **overrides):
    data = {"name": "Alpha", "artist": "Meli", "genre": "Trance", "bpm": 138}
    data.update(overrides)
    return crud.create_song(session, data)


def test_create_populates_id_and_fields(session):
    song = make(session)
    assert song.id is not None
    assert (song.name, song.artist, song.bpm) == ("Alpha", "Meli", 138)
    assert song.created_at is not None


def test_create_ignores_unknown_fields(session):
    song = make(session, id=999, bogus="x")
    assert song.id != 999


def test_get_all_songs_sorted_by_name_by_default(session):
    make(session, name="Charlie")
    make(session, name="Alpha")
    make(session, name="Bravo")
    assert [s.name for s in crud.get_all_songs(session)] == ["Alpha", "Bravo", "Charlie"]


def test_get_all_songs_custom_order_and_invalid_fallback(session):
    make(session, name="A", bpm=150)
    make(session, name="B", bpm=120)
    assert [s.bpm for s in crud.get_all_songs(session, order_by="bpm")] == [120, 150]
    # Unknown / non-column names must not blow up or leak attributes.
    assert [s.name for s in crud.get_all_songs(session, order_by="to_dict")] == ["A", "B"]


def test_search_matches_name_artist_genre_case_insensitive(session):
    make(session, name="Sunrise", artist="X", genre="Techno")
    make(session, name="Other", artist="Morgeneule", genre="House")
    make(session, name="Third", artist="Y", genre="Trance")
    assert [s.name for s in crud.search_songs(session, "SUN")] == ["Sunrise"]
    assert [s.name for s in crud.search_songs(session, "morgen")] == ["Other"]
    assert [s.name for s in crud.search_songs(session, "trance")] == ["Third"]


def test_search_treats_wildcards_literally(session):
    make(session, name="100% Pure")
    make(session, name="Plain")
    make(session, name="under_score")
    assert [s.name for s in crud.search_songs(session, "%")] == ["100% Pure"]
    assert [s.name for s in crud.search_songs(session, "_")] == ["under_score"]


def test_search_respects_order(session):
    make(session, name="Ab", bpm=150)
    make(session, name="Aa", bpm=120)
    assert [s.bpm for s in crud.search_songs(session, "a", order_by="bpm")] == [120, 150]


def test_update_song_changes_fields(session):
    song = make(session)
    updated = crud.update_song(session, song.id, {"name": "Beta", "bpm": None})
    assert updated.name == "Beta"
    assert updated.bpm is None


def test_update_song_ignores_protected_fields(session):
    song = make(session)
    original_id = song.id
    crud.update_song(session, original_id, {"id": 12345, "name": "Beta"})
    assert crud.get_all_songs(session)[0].id == original_id


def test_update_missing_song_returns_none(session):
    assert crud.update_song(session, 404, {"name": "x"}) is None


def test_delete_song(session):
    song = make(session)
    assert crud.delete_song(session, song.id) is True
    assert crud.get_all_songs(session) == []


def test_delete_missing_song_returns_false(session):
    assert crud.delete_song(session, 404) is False


def test_delete_removes_cover_file(session, covers_dir):
    cover = covers_dir / "a.jpg"
    cover.write_bytes(b"x")
    song = make(session, cover_path=str(cover))
    crud.delete_song(session, song.id)
    assert not cover.exists()


def test_delete_resolves_legacy_relative_cover_path(session, covers_dir):
    cover = covers_dir / "legacy.jpg"
    cover.write_bytes(b"x")
    song = make(session, cover_path="covers/legacy.jpg")
    crud.delete_song(session, song.id)
    assert not cover.exists()


def test_delete_never_removes_files_outside_covers(session, tmp_path):
    outside = tmp_path / "precious.txt"
    outside.write_text("keep me")
    song = make(session, cover_path=str(outside))
    crud.delete_song(session, song.id)
    assert outside.exists()


def test_replacing_cover_removes_old_file(session, covers_dir):
    old = covers_dir / "old.jpg"
    old.write_bytes(b"x")
    song = make(session, cover_path=str(old))
    crud.update_song(session, song.id, {"cover_path": str(covers_dir / "new.jpg")})
    assert not old.exists()


def test_filter_by_genre_and_bpm(session):
    make(session, name="A", genre="Trance", bpm=138)
    make(session, name="B", genre="Trance", bpm=0)
    make(session, name="C", genre="House", bpm=124)
    assert [s.name for s in crud.filter_songs(session, genre="trance")] == ["A", "B"]
    assert [s.name for s in crud.filter_songs(session, min_bpm=130)] == ["A"]
    assert [s.name for s in crud.filter_songs(session, max_bpm=0)] == ["B"]
    assert [s.name for s in crud.filter_songs(session, min_bpm=120, max_bpm=130)] == ["C"]


def test_to_dict_contains_all_fields(session):
    d = make(session, link="https://x.y").to_dict()
    assert d["link"] == "https://x.y"
    assert {"id", "name", "artist", "bpm", "story", "cover_path"} <= d.keys()
