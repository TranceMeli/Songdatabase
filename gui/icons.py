"""Icons (Material Design Icons via qtawesome), coloured from the active theme.

Icons only support the text on a button, they never replace it.
"""
import qtawesome as qta

from gui import theme

NAMES = {
    "add": "mdi6.plus",
    "edit": "mdi6.pencil",
    "delete": "mdi6.delete-outline",
    "search": "mdi6.magnify",
    "to_light": "mdi6.white-balance-sunny",
    "to_dark": "mdi6.weather-night",
    "save": "mdi6.check",
    "cover": "mdi6.image-outline",
    "remove": "mdi6.close",
    "link": "mdi6.open-in-new",
}


def icon(key: str, theme_name: str, role: str = "text"):
    """Returns a QIcon for `key`, coloured with palette role `role`.

    Args:
        key: one of NAMES.
        theme_name: "dark" or "light".
        role: palette key, e.g. "text", "text2", "on_primary", "danger".
    """
    palette = theme.PALETTES.get(theme_name, theme.PALETTES[theme.DEFAULT_THEME])
    color = palette[role]
    return qta.icon(NAMES[key], color=color, color_active=color)
