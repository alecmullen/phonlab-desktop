from ui.time_series.state.time_series_state import (
    TimeSeriesPlanEntry,
    TimeSeriesSourceState,
    from_plan_dict,
    to_plan_dict,
)


def test_plan_entries_survive_a_round_trip_through_what_is_saved():
    entries = [
        TimeSeriesPlanEntry(
            TimeSeriesSourceState("get_f0", settings={"f0_min": 75}, voiced_only=True),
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


def test_settings_are_saved_by_name():
    entry = TimeSeriesPlanEntry(
        TimeSeriesSourceState("get_f0", settings={"f0_min": 75, "step": 0.01})
    )

    assert to_plan_dict(entry)["settings"] == {"f0_min": 75, "step": 0.01}


def test_settings_saved_the_old_way_are_read():
    entry = from_plan_dict({"kind": "function", "name": "get_f0", "f0_min": 75})

    assert entry is not None and entry.source.settings == {"f0_min": 75}


def test_settings_that_are_not_numbers_are_dropped():
    entry = from_plan_dict(
        {
            "kind": "function",
            "name": "get_f0",
            "settings": {"f0_min": "low", "step": 0.01},
        }
    )

    assert entry is not None and entry.source.settings == {"step": 0.01}
