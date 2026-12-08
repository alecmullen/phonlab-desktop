from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QLabel, QTabBar, QToolButton, QWidget
from pytestqt.qtbot import QtBot

from ui.main.component.main_tab_widget import CLOSE_BUTTON_EDGE_MARGIN, MainTabWidget


def make_tabs(qtbot: QtBot, *names: str) -> MainTabWidget:
    tabs = MainTabWidget()
    qtbot.addWidget(tabs)
    for name in names:
        tabs.addTab(QLabel(name), name)
    return tabs


def close_button_of(
    tabs: MainTabWidget, index: int
) -> tuple[QWidget | None, QToolButton | None]:
    bar = tabs.tabBar()
    for side in (QTabBar.ButtonPosition.LeftSide, QTabBar.ButtonPosition.RightSide):
        holder = bar.tabButton(index, side)
        if holder is not None:
            return holder, holder.findChild(QToolButton)
    return None, None


def test_every_tab_gets_a_close_button(qtbot: QtBot):
    tabs = make_tabs(qtbot, "one", "two")

    assert all(close_button_of(tabs, i)[1] is not None for i in range(2))


def test_the_close_button_is_padded_from_the_edge_of_the_tab(qtbot: QtBot):
    tabs = make_tabs(qtbot, "one")

    holder, _ = close_button_of(tabs, 0)

    margins = holder.layout().contentsMargins()
    assert max(margins.left(), margins.right()) == CLOSE_BUTTON_EDGE_MARGIN


def test_clicking_a_close_button_requests_closing_its_tab(qtbot: QtBot):
    tabs = make_tabs(qtbot, "one", "two", "three")
    requested: list[int] = []
    tabs.tabCloseRequested.connect(requested.append)

    close_button_of(tabs, 1)[1].click()

    assert requested == [1]


def test_a_close_button_follows_its_tab_when_tabs_move(qtbot: QtBot):
    tabs = make_tabs(qtbot, "one", "two", "three")
    requested: list[int] = []
    tabs.tabCloseRequested.connect(requested.append)
    button = close_button_of(tabs, 2)[1]

    tabs.removeTab(0)
    button.click()

    assert requested == [1]


def test_many_tabs_scroll_instead_of_being_squeezed(qtbot: QtBot):
    tabs = make_tabs(qtbot, *(f"recording_{i}.wav" for i in range(30)))
    tabs.resize(500, 100)
    tabs.show()
    bar = tabs.tabBar()

    assert bar.usesScrollButtons()
    assert bar.elideMode() == Qt.TextElideMode.ElideNone
    # The tabs keep the width their names need, so they run past the bar
    assert bar.tabRect(bar.count() - 1).right() > bar.width()
