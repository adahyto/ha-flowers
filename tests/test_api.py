"""The answer of the service, good and bad."""

from datetime import UTC, datetime

import pytest

from custom_components.flowers_doner_cloud.api import FlowersError, parse


def test_reads_the_list(answer) -> None:
    """Every value in its place."""
    home = parse(answer)
    assert home.name == "Green sill"
    assert [(p.plant, p.do, p.ml, p.late) for p in home.waiting] == [
        (12, "water", 400, True),
        (7, "refresh", None, False),
        (31, "water", 100, False),
    ]
    assert home.waiting[2].room is None
    assert home.done[0].event == 901
    assert home.next == datetime(2027, 1, 2, 9, tzinfo=UTC)


def test_fields_added_later_do_not_matter(answer) -> None:
    """The service may add, never take away."""
    answer["new"] = answer["waiting"][0]["new"] = 1
    assert len(parse(answer).waiting) == 3


def test_an_empty_home(answer) -> None:
    """No plants, no dates."""
    home = parse({**answer, "waiting": [], "done": [], "next": None})
    assert home.waiting == home.done == ()
    assert home.next is None


@pytest.mark.parametrize(
    "bad",
    [
        {"plant": "12"},
        {"plant": True},
        {"plant": 0},
        {"name": ""},
        {"name": None},
        {"do": "sing"},
        {"ml": "a lot"},
        {"due": "tomorrow"},
        {"due": "2026-12-29T09:00:00"},
        {"due": None},
    ],
)
def test_a_senseless_row_spoils_the_answer(answer, bad) -> None:
    """Better the last good list than one with a plant missing."""
    answer["waiting"][0].update(bad)
    with pytest.raises(FlowersError):
        parse(answer)


@pytest.mark.parametrize("bad", [None, [], "x", {}, {"home": "A"}, {"home": "A", "waiting": None}])
def test_not_a_list_at_all(bad) -> None:
    """For example the page of a proxy."""
    with pytest.raises(FlowersError):
        parse(bad)
