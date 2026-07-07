import sys
from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow

# Color Hunt palette: https://colorhunt.co/palette/121358232f722f578a36ada3
COLOR_DARKEST = "#121358"   # deepest navy - main background, sidebar
COLOR_DARK = "#232F72"      # dark indigo - panels, inputs, table background
COLOR_MID = "#2F578A"       # medium blue - borders, hover states, header
COLOR_ACCENT = "#36ADA3"    # teal - primary accent, buttons, selection

STYLESHEET = f"""
QMainWindow, QDialog, QWidget {{
    background-color: {COLOR_DARKEST};
    color: #f0f0f0;
    font-size: 13px;
}}

#sidebar {{
    background-color: {COLOR_DARKEST};
    border-right: 1px solid {COLOR_MID};
}}

#sidebarTitle, #formTitle {{
    font-size: 20px;
    font-weight: bold;
    color: {COLOR_ACCENT};
    padding-bottom: 10px;
}}

#hintLabel {{
    color: #9aa4c4;
    font-size: 11px;
}}

#statusLabel {{
    color: #f0a04b;
}}

QLineEdit, QTextEdit {{
    background-color: {COLOR_DARK};
    border: 1px solid {COLOR_MID};
    border-radius: 6px;
    padding: 6px 10px;
    color: #f0f0f0;
}}

QLineEdit:focus, QTextEdit:focus {{
    border: 1px solid {COLOR_ACCENT};
}}

QPushButton {{
    background-color: {COLOR_ACCENT};
    border: none;
    border-radius: 6px;
    padding: 8px 14px;
    color: {COLOR_DARKEST};
    font-weight: 600;
}}

QPushButton:hover {{
    background-color: {COLOR_MID};
    color: white;
}}

#cancelButton {{
    background-color: {COLOR_MID};
    color: white;
    font-weight: normal;
}}

#cancelButton:hover {{
    background-color: {COLOR_DARK};
}}

#editButton {{
    background-color: transparent;
    border: 1px solid {COLOR_ACCENT};
    color: {COLOR_ACCENT};
    font-weight: normal;
    padding: 0;
}}

#editButton:hover {{
    background-color: {COLOR_ACCENT};
    color: {COLOR_DARKEST};
}}

/* Delete keeps a warning-red accent on purpose, even outside the palette -
   a destructive action should stay visually distinct from "Edit". */
#deleteButton {{
    background-color: transparent;
    border: 1px solid #c0392b;
    color: #e57368;
    font-weight: normal;
    padding: 0;
}}

#deleteButton:hover {{
    background-color: #c0392b;
    color: white;
}}

QTableView {{
    background-color: {COLOR_DARK};
    alternate-background-color: {COLOR_DARKEST};
    gridline-color: {COLOR_MID};
    selection-background-color: {COLOR_ACCENT};
    selection-color: {COLOR_DARKEST};
    border: none;
}}

QHeaderView::section {{
    background-color: {COLOR_MID};
    color: white;
    padding: 8px;
    border: none;
    font-weight: bold;
}}

QScrollBar:vertical {{
    background: {COLOR_DARKEST};
    width: 12px;
}}

QScrollBar::handle:vertical {{
    background: {COLOR_MID};
    border-radius: 6px;
    min-height: 20px;
}}

QScrollBar::handle:vertical:hover {{
    background: {COLOR_ACCENT};
}}

#linkLabel {{
    color: {COLOR_ACCENT};
}}

#linkLabel:hover {{
    color: white;
}}

#coverPreview {{
    background-color: {COLOR_DARK};
    border: 1px solid {COLOR_MID};
    border-radius: 6px;
    color: #9aa4c4;
    font-size: 11px;
}}

QMessageBox QLabel {{
    color: #f0f0f0;
}}
"""


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)

    window = MainWindow()
    window.showMaximized()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()