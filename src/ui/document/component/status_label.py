import re

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QFontDatabase, QFontMetrics
from PyQt6.QtWidgets import QLabel, QWidget

PATTERN_CODE_TAGS = r"<code>(.*?)</code>"
HORIZONTAL_PADDING = 25
DEFAULT_PARENT_WIDTH = 100


class StatusLabel(QLabel):
    def __init__(self, text: str, parent: QWidget | None = None):
        super().__init__(text=text, parent=parent)
        self.limit_one_line()

    def setFont(self, a0: QFont):
        super().setFont(a0)
        self.limit_one_line()

    def limit_one_line(self):
        metrics = self.fontMetrics()
        margins = self.contentsMargins()
        limit = int(metrics.lineSpacing() + margins.top() + margins.bottom())
        self.setMaximumHeight(limit)

    def setText(self, a0: str | None):
        metrics = self.fontMetrics()
        text = " ".join(a0.splitlines() if a0 is not None else "")

        # Font metrics will measure all raw text as non-monospaced font, even though
        # <code>-tagged time stamp will be rendered in monospace. Add measured length
        # of timestamp to the limit to prevent ellipsis jitters
        match = next(re.finditer(PATTERN_CODE_TAGS, text, flags=re.DOTALL), None)

        timestamp_raw = match.group() if match else ""
        measured_time_width = metrics.horizontalAdvance(timestamp_raw)

        timestamp_numbers = match.group(1) if match else ""
        mono_metrics = QFontMetrics(
            QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        )
        mono_time_width = mono_metrics.horizontalAdvance(timestamp_numbers)

        parent_widget = self.parentWidget()
        parent_width = parent_widget.width() if parent_widget else DEFAULT_PARENT_WIDTH

        limit = (
            parent_width + measured_time_width - mono_time_width - HORIZONTAL_PADDING
        )

        clipped_text = metrics.elidedText(text, Qt.TextElideMode.ElideRight, limit)
        super().setText(clipped_text)
