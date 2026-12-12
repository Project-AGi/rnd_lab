"""A minimal, dependency-free PNG writer (RGB, 8-bit).

Good enough for the render tool: it encodes an in-memory RGB buffer to a
valid PNG file using only the stdlib (struct + zlib). No PIL, no numpy.
"""

from __future__ import annotations

import struct
import zlib


def _chunk(tag: bytes, data: bytes) -> bytes:
    return (struct.pack(">I", len(data)) + tag + data +
            struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def write_png(path: str, width: int, height: int, rgb: bytes) -> None:
    """Write an RGB image (width*height*3 bytes, row-major) to a PNG file."""
    if len(rgb) != width * height * 3:
        raise ValueError(f"rgb buffer is {len(rgb)} bytes, expected {width*height*3}")

    def _row(y: int) -> bytes:
        start = y * width * 3
        # filter byte 0 (None) + raw row
        return b"\x00" + rgb[start:start + width * 3]

    raw = b"".join(_row(y) for y in range(height))
    idat = zlib.compress(raw, 6)

    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(sig)
        f.write(_chunk(b"IHDR", ihdr))
        f.write(_chunk(b"IDAT", idat))
        f.write(_chunk(b"IEND", b""))
