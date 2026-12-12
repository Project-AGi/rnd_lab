"""kindred — shared state that survives being offline.

A small CRDT toolkit.  The piece with an opinion is ``SharedText``: a text
document that converges byte-for-byte across replicas that never talked while
they were editing it.

    from kindred import SharedText

    laptop = SharedText("laptop")
    laptop.insert(0, "notes")
    phone = SharedText("phone")
    phone.insert(0, "notes")

    laptop.exchange(phone)          # or: laptop.merge(phone); phone.merge(laptop)
    assert laptop.text == phone.text

Everything here is pure standard library.
"""

from .clock import (
    ROOT,
    LamportClock,
    Stamp,
    format_stamp,
    parse_stamp,
    stamp_to_dict,
)
from .counters import GCounter, LWWRegister, ORSet, PNCounter
from .sequence import RGA
from .shared_text import SharedText

__version__ = "0.1.0"

__all__ = [
    "ROOT",
    "GCounter",
    "LamportClock",
    "LWWRegister",
    "ORSet",
    "PNCounter",
    "RGA",
    "SharedText",
    "Stamp",
    "format_stamp",
    "parse_stamp",
    "stamp_to_dict",
    "__version__",
]
