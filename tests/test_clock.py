"""Tests for Lamport clocks and stamp handling."""

import pytest

from kindred.clock import (
    ROOT,
    LamportClock,
    format_stamp,
    parse_stamp,
    stamp_to_dict,
)


def test_stamps_increase_and_carry_the_node():
    clock = LamportClock("laptop")
    assert clock.now() == (1, "laptop")
    assert clock.now() == (2, "laptop")
    assert clock.counter == 2


def test_clock_needs_a_node_id():
    with pytest.raises(ValueError):
        LamportClock("")


def test_observe_moves_the_clock_forward_only():
    clock = LamportClock("laptop", 10)
    clock.observe((3, "phone"))
    assert clock.counter == 10, "a smaller stamp must not pull the clock back"
    clock.observe((25, "phone"))
    assert clock.counter == 25


def test_observe_all_takes_the_largest():
    clock = LamportClock("laptop")
    clock.observe_all([(4, "a"), (9, "b"), (2, "c")])
    assert clock.counter == 9


def test_round_trip_of_every_stamp_form():
    for value in [(7, "phone"), "7:phone", {"c": 7, "n": "phone"}]:
        stamp = parse_stamp(value)
        assert stamp == (7, "phone")
        assert parse_stamp(stamp_to_dict(stamp)) == stamp
        assert parse_stamp(format_stamp(stamp)) == stamp


def test_root_stamp_has_no_node():
    assert ROOT == (0, "")
    assert format_stamp(ROOT) == "0:root"
    assert parse_stamp("root") == ROOT
    assert parse_stamp("0:root") == ROOT


def test_stamp_ordering_is_total_and_stable():
    stamps = [(2, "a"), (1, "b"), (2, "a"), (10, "z")]
    assert sorted(set(stamps)) == [(1, "b"), (2, "a"), (10, "z")]


def test_clock_round_trips():
    clock = LamportClock("phone", 4)
    clone = LamportClock.from_dict(clock.to_dict())
    assert clone.node == "phone" and clone.counter == 4
    assert clone.now() == (5, "phone")


def test_bad_stamp_raises():
    with pytest.raises(TypeError):
        parse_stamp(13.5)
