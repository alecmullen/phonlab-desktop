from collections.abc import Callable
from string import Template

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QGuiApplication

THEMES = {
    Qt.ColorScheme.Light: {
        "highlight": "#B3D7FF",
        "highlight_secondary": "#2F6FC4",
    },
    Qt.ColorScheme.Dark: {
        "highlight": "#3F638B",
        "highlight_secondary": "#7B99BA",
    },
}


class ThemeObserver(QObject):
    def __init__(self, style_sheet: Template):
        super().__init__()
        self.style_sheet = style_sheet
        self.style_hints = QGuiApplication.styleHints()

    def connect(self, set_style_sheet: Callable[[str | None], None]):
        self.set_style_sheet = set_style_sheet
        if self.style_hints is not None:
            self.style_hints.colorSchemeChanged.connect(self.apply_theme)
        self.apply_theme()

    @pyqtSlot()
    def apply_theme(self):
        self.set_style_sheet(None)
        # Palette may not be updated yet
        QTimer.singleShot(0, self._apply_stylesheet)

    def _apply_stylesheet(self):
        if self.style_hints is not None:
            theme = self.style_hints.colorScheme()
            if theme == Qt.ColorScheme.Unknown:
                theme = Qt.ColorScheme.Light
            colors = THEMES[theme]
            style_sheet = self.style_sheet.substitute(colors)
        self.set_style_sheet(style_sheet)
