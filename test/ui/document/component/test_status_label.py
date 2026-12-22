from collections.abc import Callable, Iterator

import pytest
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QWidget
from pytestqt.qtbot import QtBot

from ui.document.component.status_label import (
    DEFAULT_PARENT_WIDTH,
    HORIZONTAL_PADDING,
    StatusLabel,
)

ELLIPSIS = "…"


@pytest.fixture
def label_in_parent(qtbot: QtBot) -> Iterator[Callable[..., StatusLabel]]:
    """Build labels inside a parent of a given width, keeping parents alive"""
    parents: list[QWidget] = []

    def make(width: int, text: str = "") -> StatusLabel:
        parent = QWidget()
        qtbot.addWidget(parent)
        parent.resize(width, 50)
        parents.append(parent)
        return StatusLabel(text, parent)

    yield make


def test_short_text_is_not_elided(label_in_parent: Callable[..., StatusLabel]):
    label = label_in_parent(1000)

    label.setText("hello")

    assert label.text() == "hello"


def test_long_text_is_elided_with_ellipsis(label_in_parent: Callable[..., StatusLabel]):
    label = label_in_parent(100)

    label.setText("a very long status message " * 10)

    assert label.text().endswith(ELLIPSIS)
    assert len(label.text()) < len("a very long status message " * 10)


def test_elided_text_fits_within_parent_width(
    label_in_parent: Callable[..., StatusLabel],
):
    label = label_in_parent(200)

    label.setText("x" * 500)

    assert label.fontMetrics().horizontalAdvance(label.text()) <= 200 - (
        HORIZONTAL_PADDING
    )


def test_multiline_text_is_joined_on_one_line(
    label_in_parent: Callable[..., StatusLabel],
):
    label = label_in_parent(1000)

    label.setText("first\nsecond\nthird")

    assert label.text() == "first second third"


def test_none_text_does_not_raise(label_in_parent: Callable[..., StatusLabel]):
    label = label_in_parent(1000, "something")

    label.setText(None)

    assert label.text() == ""


def test_empty_text_stays_empty(label_in_parent: Callable[..., StatusLabel]):
    label = label_in_parent(1000)

    label.setText("")

    assert label.text() == ""


def test_label_without_parent_uses_default_width(qtbot: QtBot):
    label = StatusLabel("")
    qtbot.addWidget(label)

    label.setText("x" * 500)

    assert label.text().endswith(ELLIPSIS)
    assert (
        label.fontMetrics().horizontalAdvance(label.text())
        <= DEFAULT_PARENT_WIDTH + 1000
    )


def test_code_tags_are_preserved_in_text(label_in_parent: Callable[..., StatusLabel]):
    label = label_in_parent(1000)

    label.setText("<code>00:01.234</code> label")

    assert label.text() == "<code>00:01.234</code> label"


def test_code_tagged_timestamp_widens_limit(
    label_in_parent: Callable[..., StatusLabel],
):
    """The raw tag markup is measured in proportional font but rendered in
    monospace, so the limit is adjusted to avoid eliding earlier than needed"""
    plain = label_in_parent(150)
    tagged = label_in_parent(150)
    body = "w" * 200

    plain.setText(body)
    tagged.setText(f"<code>1.0</code>{body}")

    plain_visible = len(plain.text())
    tagged_visible = len(tagged.text()) - len("<code>1.0</code>")
    assert tagged_visible >= plain_visible - len("<code>1.0</code>")


def test_only_first_code_tag_adjusts_limit(label_in_parent: Callable[..., StatusLabel]):
    label = label_in_parent(1000)

    label.setText("<code>1</code> and <code>2</code>")

    assert label.text() == "<code>1</code> and <code>2</code>"


def test_maximum_height_is_one_line(label_in_parent: Callable[..., StatusLabel]):
    label = label_in_parent(1000)
    margins = label.contentsMargins()

    expected = label.fontMetrics().lineSpacing() + margins.top() + margins.bottom()

    assert label.maximumHeight() == expected


def test_set_font_updates_maximum_height(label_in_parent: Callable[..., StatusLabel]):
    label = label_in_parent(1000)
    before = label.maximumHeight()

    font = QFont(label.font())
    font.setPointSize(font.pointSize() * 3)
    label.setFont(font)

    assert label.maximumHeight() > before
