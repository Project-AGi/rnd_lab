"""Tests for the state-based CRDTs."""

import pytest

from kindred import GCounter, LWWRegister, ORSet, PNCounter


def test_gcounter_merges_by_maximum():
    left = GCounter({"a": 3})
    right = GCounter({"a": 1, "b": 2})
    merged = left.merge(right)
    assert merged.value() == 5
    assert merged.counts == {"a": 3, "b": 2}


def test_gcounter_merge_is_commutative_and_idempotent():
    left = GCounter({"a": 3})
    right = GCounter({"a": 5, "b": 1})
    assert left.merge(right).value() == right.merge(left).value()
    assert left.merge(right).merge(right).value() == left.merge(right).value()


def test_gcounter_refuses_to_go_down():
    counter = GCounter()
    counter.increment("a", 2)
    with pytest.raises(ValueError):
        counter.increment("a", -1)


def test_pncounter_subtracts_and_merges():
    left = PNCounter({"a": 3})
    left.decrement("a", 1)
    right = PNCounter({"b": 2})
    merged = left.merge(right)
    assert merged.value() == 4
    assert merged.merge(left).value() == merged.value()


def test_lww_register_last_stamp_wins():
    left = LWWRegister("mine")
    left.set("mine", (2, "a"))
    right = LWWRegister("theirs")
    right.set("theirs", (1, "b"))
    assert left.merge(right).value == "mine"
    assert right.merge(left).value == "mine"


def test_lww_register_tie_break_is_identical_everywhere():
    left = LWWRegister("aaa")
    left.set("aaa", (5, "a"))
    right = LWWRegister("bbb")
    right.set("bbb", (5, "b"))
    assert left.merge(right).value == right.merge(left).value == "bbb"


def test_lww_register_handles_uninitialised_state():
    empty = LWWRegister(None, None)
    filled = LWWRegister("x", (1, "a"))
    assert empty.merge(filled).value == "x"
    assert filled.merge(empty).value == "x"


def test_orset_add_then_remove():
    members = ORSet()
    members.add("milk", (1, "a"))
    assert "milk" in members
    members.remove("milk")
    assert "milk" not in members
    assert members.tombstones == {("milk", (1, "a"))}


def test_concurrent_add_survives_concurrent_remove():
    """The reason ORSet exists: a remove cannot undo an unseen add."""
    base = ORSet()
    base.add("milk", (1, "a"))

    remover = ORSet()
    remover.merge(base)
    remover.remove("milk")

    adder = ORSet()
    adder.merge(base)
    adder.add("milk", (2, "b"))  # concurrent with the removal

    merged = remover.merge(adder)
    assert "milk" in merged, "the concurrent add must survive"


def test_orset_merge_is_commutative_and_idempotent():
    left = ORSet()
    left.add("a", (1, "x"))
    left.add("b", (2, "x"))
    right = ORSet()
    right.add("b", (2, "x"))
    right.add("c", (3, "y"))
    right.remove("a")

    assert sorted(map(repr, left.merge(right))) == sorted(map(repr, right.merge(left)))
    assert left.merge(right).merge(right).to_dict() == left.merge(right).to_dict()


def test_orset_round_trips():
    members = ORSet()
    members.add("bread", (4, "laptop"))
    members.remove("bread")
    clone = ORSet.from_dict(members.to_dict())
    assert clone.to_dict() == members.to_dict()
    assert "bread" not in clone
