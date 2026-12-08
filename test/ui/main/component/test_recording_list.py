from pytestqt.qtbot import QtBot

from ui.main.component.recording_list import RecordingList


def make_list(qtbot: QtBot, *stems: str) -> RecordingList:
    recordings = RecordingList()
    qtbot.addWidget(recordings)
    recordings.set_recordings(list(stems))
    return recordings


def test_lists_the_recordings_it_is_given(qtbot: QtBot):
    assert make_list(qtbot, "a", "b").recordings() == ["a", "b"]


def test_clicking_a_recording_requests_it(qtbot: QtBot):
    recordings = make_list(qtbot, "a", "b")
    requested: list[str] = []
    recordings.recording_requested.connect(requested.append)

    recordings.list_widget.itemClicked.emit(recordings.list_widget.item(1))

    assert requested == ["b"]


def test_marking_a_recording_does_not_request_it(qtbot: QtBot):
    recordings = make_list(qtbot, "a", "b")
    requested: list[str] = []
    recordings.recording_requested.connect(requested.append)

    recordings.select("b")

    assert recordings.selected_recording() == "b"
    assert requested == []


def test_marking_nothing_or_an_unlisted_recording_clears_the_mark(qtbot: QtBot):
    recordings = make_list(qtbot, "a", "b")
    recordings.select("a")

    recordings.select("other")
    assert recordings.selected_recording() is None

    recordings.select("a")
    recordings.select(None)
    assert recordings.selected_recording() is None


def test_replacing_the_list_keeps_the_mark_if_the_recording_remains(qtbot: QtBot):
    recordings = make_list(qtbot, "a", "b")
    recordings.select("b")

    recordings.set_recordings(["b", "c"])
    assert recordings.selected_recording() == "b"

    recordings.set_recordings(["c"])
    assert recordings.selected_recording() is None
