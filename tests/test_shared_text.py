"""Tests for SharedText: editing, merging, persistence, and convergence."""

import json

import pytest

from kindred import ROOT, SharedText


def make(text="", *nodes):
    """Build replicas that all start from the same ``text``.

    Each replica types the text itself, so they do not share operations —
    which is exactly the situation a CRDT has to survive.
    """
    replicas = [SharedText(node) for node in nodes or ("a",)]
    for replica in replicas:
        if text:
            replica.insert(0, text)
    if len(replicas) == 1:
        return replicas[0], []
    return replicas[0], replicas[1]


def test_insert_at_the_begining():
    doc, _ = make()
    doc.insert(0, "hello")
    assert doc.text == "hello"


def test_insert_in_the_middle_keeps_the_text_readable():
    doc, _ = make("hello world")
    doc.insert(5, " big")
    assert doc.text == "hello big world"


def test_append_and_delete():
    doc, _ = make("abcdef")
    doc.append("gh")
    assert doc.text == "abcdefgh"
    doc.delete(0)
    assert doc.text == "bcdefgh"
    doc.delete_range(1, 4)   # removes "cde"
    assert doc.text == "bfgh"
    doc.clear()
    assert doc.text == ""


def test_index_out_of_range_is_an_error():
    doc, _ = make("abc")
    with pytest.raises(IndexError):
        doc.insert(9, "x")
    with pytest.raises(IndexError):
        doc.delete(3)
    with pytest.raises(ValueError):
        doc.delete_range(2, 1)


def test_typing_a_word_stays_in_order():
    doc, _ = make("")
    doc.insert(0, "kindred")
    assert doc.text == "kindred"


def test_two_replicas_converge_after_concurrent_edits():
    laptop, phone = make("groceries", "laptop", "phone")
    laptop.insert(len(laptop), "\nmilk")
    phone.insert(len(phone), "\neggs")
    laptop.exchange(phone)
    assert laptop.text == phone.text
    assert laptop.text.count("\n") == 2


def test_merge_is_commutative_and_idempotent():
    laptop, phone = make("base", "laptop", "phone")
    laptop.insert(len(laptop), "-a")
    phone.insert(len(phone), "-b")

    laptop.merge(phone)
    phone.merge(laptop)
    assert laptop.text == phone.text

    # applying the same batch twice must not change anything
    once = laptop.text
    laptop.receive(phone.ops.values())
    assert laptop.text == once


def test_receiving_the_same_operations_twice_changes_nothing():
    laptop, phone = make("hello", "laptop", "phone")
    phone.insert(len(phone), "!")
    before = laptop.text
    laptop.receive(phone.ops.values())
    first = laptop.text
    laptop.receive(phone.ops.values())
    assert laptop.text == first, "re-applying the same batch must be a no-op"
    assert first != before
    phone.merge(laptop)
    assert laptop.text == phone.text
    assert len(laptop.ops) == len(phone.ops)


def test_operations_may_arrive_in_any_order():
    laptop, phone = make("", "laptop", "phone")
    laptop.insert(0, "abc")
    phone.insert(0, "xyz")
    shuffled = list(laptop.ops.values()) + list(phone.ops.values())
    forward = SharedText("witness")
    forward.receive(shuffled)
    reversed_order = SharedText("witness2")
    reversed_order.receive(list(reversed(shuffled)))
    assert reversed_order.text == forward.text
    assert len(reversed_order.ops) == len(shuffled)


def test_out_of_order_delivery_does_not_lose_an_insert():
    """A child may arrive before its parent; it must be applied once the parent lands."""
    laptop, phone = make("ab", "laptop", "phone")
    phone.insert(1, "Z")
    inserts = [op for op in phone.ops.values() if not op["deleted"]]
    child = inserts[-1]
    witness = SharedText("witness")
    witness.receive([child])          # the child arrives first: its parent is unknown
    assert witness.text == ""
    assert witness.stats()["pending"] == 1
    witness.receive(list(phone.ops.values()))   # the rest arrives later
    assert witness.text == phone.text
    assert witness.stats()["pending"] == 0


def test_round_trip_through_disk():
    doc, _ = make("hello world", "laptop")
    doc.insert(5, " there")
    doc.delete(0)
    clone = SharedText.from_dict(json.loads(json.dumps(doc.to_dict())))
    assert clone.text == doc.text
    clone.exchange(doc)
    assert clone.text == doc.text


def test_compact_snapshot_round_trips_and_still_merges():
    doc, other = make("hello world", "laptop", "phone")
    doc.insert(5, " big")
    other.insert(len(other), "!")
    doc.exchange(other)

    snapshot = SharedText.from_dict(doc.to_dict(compact=True))
    assert snapshot.text == doc.text
    snapshot.exchange(doc)
    assert snapshot.text == doc.text
    snapshot.exchange(other)
    assert snapshot.text == doc.text == other.text


def test_snapshot_keeps_parents_of_deleted_nodes():
    doc, _ = make("abcdef", "laptop")
    doc.delete(2)                      # delete 'c'
    doc.insert(2, "X")                 # insert where 'c' used to be
    assert doc.text == "abXdef"

    snapshot = SharedText.from_dict(doc.to_dict(compact=True))
    assert snapshot.text == "abXdef"

    # A later edit next to the tombstone must land in the same place on both.
    doc.insert(4, "Y")                 # between 'X' and 'd'
    assert doc.text == "abXdYef"
    snapshot.insert(4, "Y")
    assert snapshot.text == "abXdYef"

    # and the two must agree after a merge
    snapshot.exchange(doc)
    assert snapshot.text == doc.text



def test_check_catches_an_inconsistent_document():
    doc, _ = make("hello", "laptop")
    doc.insert(5, " world")
    doc.delete(1)
    doc.check()

    victim = doc.live_ids()[1]
    doc.rga.nodes[victim][0] = ""                  # scramble: empty a live node
    with pytest.raises(AssertionError):
        doc.check()
    doc.rga.nodes[victim][0] = "e"
    doc.check()

    doc.rga.nodes[victim][2].append(victim)        # scramble: duplicate a child
    with pytest.raises(AssertionError):
        doc.check()
    doc.rga.nodes[victim][2].pop()
    doc.check()

    doc.rga.roots.pop()                            # scramble: lose a root
    with pytest.raises(AssertionError):
        doc.check()


def test_stats_count_operations_and_tombstones():
    doc, phone = make("abc", "laptop", "phone")
    phone.insert(1, "Z")
    doc.receive(list(phone.ops.values()))
    stats = doc.stats()
    assert stats["pending"] == 0
    assert stats["ops"] == len(doc.ops)
    assert stats["live"] == len(doc)
    doc.delete(1)
    assert doc.stats()["deleted_characters"] == 1


def test_equality_compares_text_and_shape():
    left, right = make("abc", "laptop", "phone")
    assert left == right
    right.append("d")
    assert left != right
    assert left != "abc"


def test_version_is_the_greatest_stamp():
    doc, _ = make("abc", "laptop")
    assert doc.version() == (3, "laptop")
    assert SharedText("empty").version() == (0, "")


def test_insert_returns_the_stamps_it_created():
    doc, _ = make("abc", "laptop")
    stamps = doc.insert(1, "XY")
    assert len(stamps) == 2
    assert doc.text == "aXYbc"
    assert set(stamps) <= set(doc.ops)
    assert all(doc.ops[stamp]["src"] == "laptop" for stamp in stamps)


def test_delete_returns_the_stamp_of_the_deletion():
    doc, _ = make("abc", "laptop")
    stamp = doc.delete(1)
    assert doc.ops[stamp]["deleted"] is True
    assert doc.text == "ac"
