import sys
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from gui import theme
from gui.main_window import MainWindow


def initial_theme(app: QApplication) -> str:
    """Saved choice first, then the system colour scheme, then dark."""
    saved = QSettings("SongDatabase", "SongDatabase").value("theme")
    if saved in theme.PALETTES:
        return saved
    try:
        scheme = app.styleHints().colorScheme()
        if scheme == Qt.ColorScheme.Light:
            return "light"
    except AttributeError:
        pass
    return theme.DEFAULT_THEME


def main():
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent / "assets" / "icon.png")))

    def apply_theme(name: str):
        app.setStyleSheet(theme.build_stylesheet(name))
        QSettings("SongDatabase", "SongDatabase").setValue("theme", name)

    current = initial_theme(app)
    app.setStyleSheet(theme.build_stylesheet(current))

    window = MainWindow(theme_name=current)
    window.theme_changed.connect(apply_theme)
    window.showMaximized()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
