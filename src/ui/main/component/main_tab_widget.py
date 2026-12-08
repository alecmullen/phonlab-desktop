from PyQt6.QtCore import Qt, QTimer, pyqtSlot
from PyQt6.QtGui import QGuiApplication
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QStyle,
    QTabBar,
    QTabWidget,
    QToolButton,
    QWidget,
)

from res.style import MAIN_TAB_STYLESHEET

CLOSE_BUTTON_SIZE = 18
# Between the close button and the edge of the tab, and between it and the text
CLOSE_BUTTON_EDGE_MARGIN = 8
CLOSE_BUTTON_TEXT_MARGIN = 2


class MainTabWidget(QTabWidget):
    """The tabs of the main window. `tabCloseRequested` is emitted with the tab's
    index, as for a native button."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setDocumentMode(True)

        bar = self.tabBar()
        if bar is not None:
            bar.setUsesScrollButtons(True)
            bar.setElideMode(Qt.TextElideMode.ElideNone)
        self.apply_theme()

        hints = QGuiApplication.styleHints()
        if hints is not None:
            hints.colorSchemeChanged.connect(self.apply_theme)

    @pyqtSlot()
    def apply_theme(self):
        self.setStyleSheet(None)
        # Palette may not be updated yet
        QTimer.singleShot(0, self._apply_stylesheet)

    def _apply_stylesheet(self):
        self.setStyleSheet(MAIN_TAB_STYLESHEET)

    def tabInserted(self, index: int):
        super().tabInserted(index)
        bar = self.tabBar()
        if bar is None:
            return

        side = self._close_button_side(bar)
        is_left = side == QTabBar.ButtonPosition.LeftSide

        button = QToolButton()
        button.setObjectName("tabCloseButton")
        button.setText("×")
        button.setToolTip(self.tr("Close"))
        button.setFixedSize(CLOSE_BUTTON_SIZE, CLOSE_BUTTON_SIZE)
        button.setCursor(Qt.CursorShape.ArrowCursor)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        holder = QWidget()
        layout = QHBoxLayout(holder)
        layout.setContentsMargins(
            CLOSE_BUTTON_EDGE_MARGIN if is_left else CLOSE_BUTTON_TEXT_MARGIN,
            0,
            CLOSE_BUTTON_TEXT_MARGIN if is_left else CLOSE_BUTTON_EDGE_MARGIN,
            0,
        )
        layout.addWidget(button)

        button.clicked.connect(self._on_close_clicked)
        bar.setTabButton(index, side, holder)

    def _close_button_side(self, bar: QTabBar) -> QTabBar.ButtonPosition:
        style = bar.style()
        if style is not None:
            hint = style.styleHint(QStyle.StyleHint.SH_TabBar_CloseButtonPosition)
            if hint == QTabBar.ButtonPosition.LeftSide.value:
                return QTabBar.ButtonPosition.LeftSide
        return QTabBar.ButtonPosition.RightSide

    @pyqtSlot()
    def _on_close_clicked(self):
        """Ask to close the tab whose close button was clicked"""
        button = self.sender()
        bar = self.tabBar()
        if button is None or bar is None:
            return
        holder = button.parent()
        for index in range(self.count()):
            if holder in (
                bar.tabButton(index, QTabBar.ButtonPosition.LeftSide),
                bar.tabButton(index, QTabBar.ButtonPosition.RightSide),
            ):
                self.tabCloseRequested.emit(index)
                return
