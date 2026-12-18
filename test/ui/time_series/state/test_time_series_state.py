from ui.time_series.state.time_series_state import (
    TimeSeriesPlanEntry,
    TimeSeriesSourceState,
    from_plan_dict,
    to_plan_dict,
)


def test_plan_entries_survive_a_round_trip_through_what_is_saved():
    entries = [
        TimeSeriesPlanEntry(
            TimeSeriesSourceState("get_f0", f0_min=75, voiced_only=True),
            False,
            ("f0", "HNR"),
        ),
        TimeSeriesPlanEntry(TimeSeriesSourceState("pitch"), True, ("col1",)),
        None,
    ]

    assert [from_plan_dict(to_plan_dict(entry)) for entry in entries] == entries


def test_a_file_kind_alone_gives_the_default_settings():
    assert from_plan_dict({"kind": "file", "name": "pitch"}) == TimeSeriesPlanEntry(
        TimeSeriesSourceState("pitch"), True, ()
    )


def test_what_cannot_be_read_is_no_entry():
    assert from_plan_dict({"kind": "multichannel", "name": "x"}) is None
    assert from_plan_dict({"kind": "function"}) is None
    assert from_plan_dict({"kind": "function", "name": "get_f0", "bogus": 1}) == (
        TimeSeriesPlanEntry(TimeSeriesSourceState("get_f0"))
    )
