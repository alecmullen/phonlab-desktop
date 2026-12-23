from collections.abc import Callable
from string import Template

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QGuiApplication

THEMES = {
    Qt.ColorScheme.Light: {
        "highlight": "#B3D7FF",
        "highlight_secondary": "#2F6FC4",
        "text_disabled": "#8c8c8c",
    },
    Qt.ColorScheme.Dark: {
        "highlight": "#3F638B",
        "highlight_secondary": "#7B99BA",
        "text_disabled": "#8c8c8c",
    },
}


class ThemeObserver(QObject):
    def __init__(self):
        super().__init__()
        self.style_sheets: list[Template] = []
        self.style_sheet_setters: list[Callable[[str | None], None]] = []

        self.style_hints = QGuiApplication.styleHints()
        if self.style_hints is not None:
            self.style_hints.colorSchemeChanged.connect(self.apply_theme)

    def connect(
        self, set_style_sheet: Callable[[str | None], None], style_sheet: Template
    ):
        self.style_sheets.append(style_sheet)
        self.style_sheet_setters.append(set_style_sheet)

        colors = self._get_colors()
        set_style_sheet(style_sheet.substitute(colors))

    @pyqtSlot()
    def apply_theme(self):
        for setter in self.style_sheet_setters:
            setter(None)
        # Palette may not be updated yet
        QTimer.singleShot(0, self._apply_stylesheet)

    def _get_colors(self) -> dict[str, str]:
        if self.style_hints is not None:
            theme = self.style_hints.colorScheme()
            if theme == Qt.ColorScheme.Unknown:
                theme = Qt.ColorScheme.Light
            return THEMES[theme]
        return {}

    def _apply_stylesheet(self):
        colors = self._get_colors()

        for sheet, setter in zip(self.style_sheets, self.style_sheet_setters):
            style_sheet = sheet.substitute(colors)
            setter(style_sheet)
