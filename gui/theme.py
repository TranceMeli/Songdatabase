"""Colour palettes and the application stylesheet.

Follows the UI/UX guidelines: semantic colour roles, one primary colour,
text contrast >= 4.5:1 (body text >= 7:1), >= 3:1 for borders and focus,
14 px body text, an 8 px spacing grid, and separate dark/light palettes.
"""

FONT_FAMILY = '"Segoe UI Variable", "Segoe UI", "Inter", "Roboto", sans-serif'

# Slate neutrals with the project's teal as the single primary colour.
# Dark keeps the brand teal #36ADA3; light uses the darker teal-700 #0F766E,
# because #36ADA3 only reaches 2.7:1 on white.
PALETTES = {
    "dark": {
        "surface": "#0F172A",       # app background
        "raised": "#1E293B",        # sidebar, table, table header
        "text": "#F1F5F9",
        "text2": "#94A3B8",         # secondary text, input borders
        "border": "#334155",        # dividers
        "border_strong": "#475569", # table header line
        "primary": "#36ADA3",
        "on_primary": "#0F172A",
        "primary_hover": "#5CC4BA",
        "danger": "#F87171",
        "selected": "#134E4A",
        "hover": "#2A3547",
    },
    "light": {
        "surface": "#F8FAFC",
        "raised": "#FFFFFF",
        "text": "#0F172A",
        "text2": "#475569",
        "border": "#E2E8F0",
        "border_strong": "#CBD5E1",
        "primary": "#0F766E",
        "on_primary": "#FFFFFF",
        "primary_hover": "#115E59",
        "danger": "#B91C1C",
        "selected": "#CCFBF1",
        "hover": "#F1F5F9",
    },
}

def link_color(theme: str, selected: bool = False) -> str:
    """Returns the link colour for a table row.

    Teal on the dark selection colour is only 3.5:1, so links in the selected
    row switch to the normal text colour (they stay underlined).
    """
    p = PALETTES.get(theme, PALETTES[DEFAULT_THEME])
    if selected and contrast_ratio(p["primary"], p["selected"]) < 4.5:
        return p["text"]
    return p["primary"]


DEFAULT_THEME = "dark"


def other_theme(name: str) -> str:
    return "light" if name == "dark" else "dark"


def _channel(value: int) -> float:
    c = value / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4


def luminance(hex_color: str) -> float:
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * _channel(r) + 0.7152 * _channel(g) + 0.0722 * _channel(b)


def contrast_ratio(a: str, b: str) -> float:
    """WCAG contrast ratio between two #RRGGBB colours (1.0 to 21.0)."""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def build_stylesheet(theme: str = DEFAULT_THEME) -> str:
    c = PALETTES.get(theme, PALETTES[DEFAULT_THEME])
    return f"""
* {{
    font-family: {FONT_FAMILY};
    font-size: 14px;
}}

QMainWindow, QDialog, QWidget {{
    background-color: {c['surface']};
    color: {c['text']};
}}

QLabel, #actionsCell {{
    background: transparent;
}}

#sidebar {{
    background-color: {c['raised']};
    border-right: 1px solid {c['border']};
}}

#sidebarTitle {{
    font-size: 18px;
    font-weight: 600;
    padding-bottom: 12px;
}}

#formTitle {{
    font-size: 22px;
    font-weight: 600;
    padding-bottom: 8px;
}}

#emptyTitle {{
    font-size: 18px;
    font-weight: 600;
}}

#hintLabel, #countLabel, #emptyBody, #fieldLabel {{
    color: {c['text2']};
    font-size: 13px;
}}

#fieldLabel {{
    font-size: 12px;
    font-weight: 600;
}}

#errorLabel {{
    color: {c['danger']};
    font-size: 13px;
}}

#statusLabel {{
    color: {c['danger']};
}}

QLineEdit, QTextEdit {{
    background-color: {c['surface']};
    border: 1px solid {c['text2']};
    border-radius: 6px;
    padding: 7px 11px;
    min-height: 24px;
    color: {c['text']};
    selection-background-color: {c['primary']};
    selection-color: {c['on_primary']};
}}

QLineEdit:hover, QTextEdit:hover {{
    border-color: {c['text']};
}}

QLineEdit:focus, QTextEdit:focus {{
    border: 2px solid {c['primary']};
    padding: 6px 10px;
}}

QLineEdit[invalid="true"], QTextEdit[invalid="true"] {{
    border: 2px solid {c['danger']};
    padding: 6px 10px;
}}

/* Primary action: filled. Only one per view. */
QPushButton {{
    background-color: {c['primary']};
    border: 2px solid {c['primary']};
    border-radius: 6px;
    padding: 6px 16px;
    min-height: 20px;
    color: {c['on_primary']};
    font-weight: 600;
}}

QPushButton:hover {{
    background-color: {c['primary_hover']};
    border-color: {c['primary_hover']};
}}

QPushButton:focus {{
    border: 2px solid {c['text']};
}}

/* Secondary: outlined */
#cancelButton, #editButton {{
    background-color: transparent;
    border: 1px solid {c['text2']};
    color: {c['text']};
    font-weight: 500;
}}

#cancelButton:hover, #editButton:hover {{
    background-color: {c['hover']};
    border-color: {c['text']};
}}

#cancelButton:focus, #editButton:focus, #deleteButton:focus {{
    border: 2px solid {c['primary']};
}}

/* Destructive: red text plus the word "Delete", never colour alone */
#deleteButton {{
    background-color: transparent;
    border: 1px solid transparent;
    color: {c['danger']};
    font-weight: 500;
}}

#deleteButton:hover {{
    border-color: {c['danger']};
}}

#editButton, #deleteButton {{
    padding: 0 8px;
    min-height: 0;
}}

#themeButton {{
    background-color: transparent;
    border: 1px solid {c['text2']};
    color: {c['text']};
    font-weight: 500;
}}

#themeButton:hover {{
    background-color: {c['hover']};
}}

QTableView {{
    background-color: {c['raised']};
    border: 1px solid {c['border']};
    border-radius: 6px;
    gridline-color: {c['border']};
    selection-background-color: {c['selected']};
    selection-color: {c['text']};
}}

QTableView::item {{
    padding: 0 8px;
    border-bottom: 1px solid {c['border']};
}}

QTableView::item:selected {{
    background-color: {c['selected']};
    color: {c['text']};
}}

QTableView:focus {{
    border: 2px solid {c['primary']};
}}

QHeaderView::section {{
    background-color: {c['raised']};
    color: {c['text2']};
    padding: 0 8px;
    min-height: 36px;
    border: none;
    border-bottom: 1px solid {c['border_strong']};
    font-size: 12px;
    font-weight: 600;
}}

QHeaderView::section:hover {{
    color: {c['text']};
}}

QScrollBar:vertical {{
    background: {c['raised']};
    width: 12px;
}}

QScrollBar::handle:vertical {{
    background: {c['text2']};
    border-radius: 6px;
    min-height: 24px;
}}

QScrollBar::add-line, QScrollBar::sub-line {{
    height: 0;
    width: 0;
}}

#coverPreview {{
    background-color: {c['raised']};
    border: 1px solid {c['border']};
    border-radius: 6px;
    color: {c['text2']};
    font-size: 12px;
}}

QToolTip, QMessageBox QLabel {{
    color: {c['text']};
}}
"""
