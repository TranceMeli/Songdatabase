import pytest

from gui import theme
from gui.theme import PALETTES, contrast_ratio

THEMES = list(PALETTES)


def test_contrast_ratio_reference_values():
    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0)
    assert contrast_ratio("#FFFFFF", "#FFFFFF") == pytest.approx(1.0)


@pytest.mark.parametrize("name", THEMES)
@pytest.mark.parametrize("background", ["surface", "raised"])
def test_body_text_has_at_least_7_to_1(name, background):
    p = PALETTES[name]
    assert contrast_ratio(p["text"], p[background]) >= 7


@pytest.mark.parametrize("name", THEMES)
@pytest.mark.parametrize("background", ["surface", "raised"])
def test_secondary_text_meets_aa(name, background):
    p = PALETTES[name]
    assert contrast_ratio(p["text2"], p[background]) >= 4.5


@pytest.mark.parametrize("name", THEMES)
@pytest.mark.parametrize("background", ["surface", "raised"])
def test_primary_and_danger_text_meet_aa(name, background):
    p = PALETTES[name]
    assert contrast_ratio(p["primary"], p[background]) >= 4.5
    assert contrast_ratio(p["danger"], p[background]) >= 4.5


@pytest.mark.parametrize("name", THEMES)
def test_text_on_primary_button_meets_aa(name):
    p = PALETTES[name]
    assert contrast_ratio(p["on_primary"], p["primary"]) >= 4.5
    assert contrast_ratio(p["on_primary"], p["primary_hover"]) >= 4.5


@pytest.mark.parametrize("name", THEMES)
def test_selected_row_text_meets_aa(name):
    p = PALETTES[name]
    assert contrast_ratio(p["text"], p["selected"]) >= 4.5
    assert contrast_ratio(p["text"], p["hover"]) >= 4.5
    assert contrast_ratio(p["text2"], p["hover"]) >= 4.5


@pytest.mark.parametrize("name", THEMES)
def test_input_borders_and_focus_ring_meet_3_to_1(name):
    p = PALETTES[name]
    # input border (text2) and focus ring (primary) against the surface they sit on
    assert contrast_ratio(p["text2"], p["surface"]) >= 3
    assert contrast_ratio(p["primary"], p["surface"]) >= 3
    assert contrast_ratio(p["primary"], p["raised"]) >= 3


@pytest.mark.parametrize("name", THEMES)
def test_stylesheet_uses_theme_colours_and_guideline_sizes(name):
    css = theme.build_stylesheet(name)
    p = PALETTES[name]
    assert p["surface"] in css and p["primary"] in css
    assert "font-size: 14px" in css
    assert "Segoe UI Variable" in css
    # focus must be visible: a 2px ring on inputs and buttons
    assert "border: 2px solid" in css


def test_other_theme_toggles():
    assert theme.other_theme("dark") == "light"
    assert theme.other_theme("light") == "dark"


def test_unknown_theme_falls_back_to_default():
    assert theme.build_stylesheet("nope") == theme.build_stylesheet(theme.DEFAULT_THEME)


def test_stylesheet_is_accepted_by_qt(qapp):
    for name in THEMES:
        qapp.setStyleSheet(theme.build_stylesheet(name))
    qapp.setStyleSheet("")


@pytest.mark.parametrize("name", THEMES)
def test_link_colour_is_readable_in_every_row_state(name):
    p = PALETTES[name]
    assert contrast_ratio(theme.link_color(name), p["raised"]) >= 4.5
    assert contrast_ratio(theme.link_color(name, selected=True), p["selected"]) >= 4.5


@pytest.mark.parametrize("name", THEMES)
def test_table_header_line_and_row_text_on_table_surface(name):
    p = PALETTES[name]
    assert contrast_ratio(p["text"], p["raised"]) >= 7
    assert contrast_ratio(p["text2"], p["raised"]) >= 4.5


def test_light_primary_is_darker_than_brand_teal():
    # #36ADA3 fails on white; make sure nobody swaps it back in for light mode
    assert contrast_ratio("#36ADA3", PALETTES["light"]["raised"]) < 3
    assert contrast_ratio(PALETTES["light"]["primary"], PALETTES["light"]["raised"]) >= 4.5
    assert PALETTES["dark"]["primary"] == "#36ADA3"
