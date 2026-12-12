"""kloise.press — the type.

Everything here is geometry, not opinion. A :class:`Font` resolves a real font
file, rasterises each glyph into a coverage mask with a known advance and a
known position relative to the baseline, and can lay a line out from those
numbers. Supersampling (default 4x, box-filtered down) is how the edges get
their antialiasing, at any size and under any transform.

Glyph masks are stored at ``ss`` times the requested size and are reported in
*font pixels* at the requested size, so callers can place individual glyphs
anywhere, rotate them, or stack them without re-rasterising.
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

import numpy as np

from .paper import _fft_blur

# --------------------------------------------------------------------------- #
# fonts
# --------------------------------------------------------------------------- #
FONT_DIRS = (
    "/usr/share/fonts",
    os.path.expanduser("~/.fonts"),
    os.path.expanduser("~/.local/share/fonts"),
)

#: A short, honest table of fonts that are usually present on a Linux box.
#: Values are filename fragments; the first match in FONT_DIRS wins.
KNOWN_FONTS: Dict[str, Tuple[str, ...]] = {
    "dejavu": ("DejaVuSans.ttf",),
    "dejavu-bold": ("DejaVuSans-Bold.ttf",),
    "dejavu-serif": ("DejaVuSerif.ttf",),
    "dejavu-mono": ("DejaVuSansMono.ttf",),
    "dejavu-mono-bold": ("DejaVuSansMono-Bold.ttf",),
    "liberation": ("LiberationSans-Regular.ttf",),
    "liberation-serif": ("LiberationSerif-Regular.ttf",),
    "noto": ("NotoSans-Regular.ttf",),
    "freefont": ("FreeSans.ttf",),
}

DEFAULT_FONT = "dejavu"
DEFAULT_SS = 4


def list_fonts() -> List[str]:
    """Names accepted by ``Font(name=...)`` on this machine."""
    return sorted(KNOWN_FONTS)


def resolve_font(name: Optional[str] = None, path: Optional[str] = None) -> str:
    """Return an absolute path to a font file.

    ``path`` is used as-is. ``name`` is looked up in :data:`KNOWN_FONTS` and
    then searched for across :data:`FONT_DIRS`. Falls back to Pillow's bundled
    font if nothing is found.
    """
    if path:
        if not os.path.exists(path):
            raise FileNotFoundError(f"no font at {path}")
        return path
    wanted = (name or DEFAULT_FONT).lower()
    fragments = KNOWN_FONTS.get(wanted)
    if fragments is None:
        # allow a bare filename or a direct path
        if os.path.exists(wanted):
            return wanted
        fragments = (wanted,)
    for directory in FONT_DIRS:
        for root, _dirs, files in os.walk(directory):
            for filename in files:
                low = filename.lower()
                if not low.endswith((".ttf", ".otf", ".ttc")):
                    continue
                for fragment in fragments:
                    if fragment.lower() == low or fragment.lower() in low:
                        return os.path.join(root, filename)
    return ""


# --------------------------------------------------------------------------- #
# masks
# --------------------------------------------------------------------------- #
def box_downsample(mask: np.ndarray, factor: int) -> np.ndarray:
    """Average ``factor x factor`` blocks. This is the antialiasing."""
    if factor <= 1:
        return np.asarray(mask, dtype=np.float32)
    m = np.asarray(mask, dtype=np.float32)
    h, w = m.shape
    h2, w2 = (h // factor) * factor, (w // factor) * factor
    cropped = m[:h2, :w2].reshape(h2 // factor, factor, w2 // factor, factor)
    return cropped.mean(axis=(1, 3)).astype(np.float32)


def _to_image(mask: np.ndarray):
    from PIL import Image

    arr = (np.clip(np.asarray(mask, dtype=np.float32), 0.0, 1.0) * 255.0).round().astype(np.uint8)
    return Image.fromarray(arr, mode="L")


def _from_image(image) -> np.ndarray:
    return np.asarray(image, dtype=np.float32) / 255.0


def rotate_mask(mask: np.ndarray, angle_deg: float) -> np.ndarray:
    """Rotate a coverage mask about its centre, expanding the canvas if needed.

    Positive angles are clockwise, matching the y-down screen convention.
    """
    from PIL import Image

    m = np.asarray(mask, dtype=np.float32)
    if abs(angle_deg) < 1e-9:
        return m.copy()
    h, w = m.shape
    theta = math.radians(angle_deg)
    cos, sin = abs(math.cos(theta)), abs(math.sin(theta))
    nw = int(math.ceil(w * cos + h * sin))
    nh = int(math.ceil(h * cos + w * sin))
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    ox, oy = (nw - 1) / 2.0, (nh - 1) / 2.0
    # PIL's AFFINE takes the inverse map (output -> input).
    a, b = math.cos(theta), math.sin(theta)
    d, e = -math.sin(theta), math.cos(theta)
    c = cx - (a * ox + b * oy)
    f = cy - (d * ox + e * oy)
    out = _to_image(m).transform(
        (nw, nh), Image.AFFINE, (a, b, c, d, e, f), resample=Image.BILINEAR, fillcolor=0
    )
    return _from_image(out)


def flip_mask(mask: np.ndarray, vertical: bool = True, horizontal: bool = False) -> np.ndarray:
    m = np.asarray(mask, dtype=np.float32)
    if vertical:
        m = m[::-1, :]
    if horizontal:
        m = m[:, ::-1]
    return np.ascontiguousarray(m)


def shear_mask(mask: np.ndarray, shear_x: float, shear_y: float = 0.0) -> np.ndarray:
    """Shear a mask; ``shear_x`` is x-displacement per unit y."""
    from PIL import Image

    m = np.asarray(mask, dtype=np.float32)
    if abs(shear_x) < 1e-9 and abs(shear_y) < 1e-9:
        return m.copy()
    h, w = m.shape
    max_dx = abs(shear_x) * h
    max_dy = abs(shear_y) * w
    nw, nh = int(math.ceil(w + max_dx)) + 1, int(math.ceil(h + max_dy)) + 1
    # map output -> input for PIL
    a, b = 1.0, -shear_x
    d, e = -shear_y, 1.0
    c = shear_x * (nh / 2.0)
    f = shear_y * (nw / 2.0)
    out = _to_image(m).transform(
        (nw, nh), Image.AFFINE, (a, b, c, d, e, f), resample=Image.BILINEAR, fillcolor=0
    )
    return _from_image(out)


def stamp(dst: np.ndarray, mask: np.ndarray, x: int, y: int, gain: float = 1.0) -> Tuple[int, int]:
    """Additively stamp ``mask`` onto ``dst`` at integer offset ``(x, y)``.

    Coordinates are the top-left corner of ``mask``. Off-sheet pixels are
    dropped, so callers never have to clip. Returns the clipped region.
    """
    m = np.asarray(mask, dtype=np.float32) * float(gain)
    H, W = dst.shape[:2]
    mh, mw = m.shape
    x0, y0 = int(x), int(y)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    sx1, sy1 = min(mw, W - x0), min(mh, H - y0)
    if sx1 <= sx0 or sy1 <= sy0:
        return (0, 0, 0, 0)
    region = dst[y0 + sy0 : y0 + sy1, x0 + sx0 : x0 + sx1]
    region += m[sy0:sy1, sx0:sx1]
    return (x0 + sx0, y0 + sy0, x0 + sx1, y0 + sy1)


def paste(dst: np.ndarray, mask: np.ndarray, x: int, y: int, gain: float = 1.0) -> None:
    """Replace rather than add (used for reflections and opaque overlays)."""
    m = np.asarray(mask, dtype=np.float32) * float(gain)
    H, W = dst.shape[:2]
    mh, mw = m.shape
    x0, y0 = int(x), int(y)
    sx0, sy0 = max(0, -x0), max(0, -y0)
    sx1, sy1 = min(mw, W - x0), min(mh, H - y0)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    dst[y0 + sy0 : y0 + sy1, x0 + sx0 : x0 + sx1] = m[sy0:sy1, sx0:sx1]


# --------------------------------------------------------------------------- #
# Font
# --------------------------------------------------------------------------- #
@dataclass
class Glyph:
    """One glyph: a coverage mask plus where it belongs relative to the pen."""

    char: str
    mask: np.ndarray          # float32 coverage, shape (gh, gw)
    advance: float            # pen movement after this glyph, in font px
    bearing_x: float          # mask left edge relative to the pen x
    bearing_y: float          # mask top edge relative to the baseline
    size: float = 0.0         # the size this mask was rasterised for

    @property
    def height(self) -> int:
        return int(self.mask.shape[0])

    @property
    def width(self) -> int:
        return int(self.mask.shape[1])

    @property
    def is_empty(self) -> bool:
        return bool(self.mask.size == 0 or self.mask.max(initial=0.0) <= 0.0)


@dataclass
class Raster:
    """A rendered run of text: coverage mask plus the geometry that made it."""

    mask: np.ndarray
    width: int
    height: int
    baseline: float           # y of the baseline inside ``mask``
    size: float
    text: str = ""
    advance: float = 0.0      # total pen travel for the text

    @property
    def ink_coverage(self) -> float:
        return float(np.mean(self.mask > 0.5)) if self.mask.size else 0.0

    def bbox(self) -> Tuple[int, int, int, int]:
        """(x0, y0, x1, y1) of anything with coverage, or (-1,...) if empty."""
        if not self.mask.size or self.mask.max() <= 0.0:
            return (-1, -1, -1, -1)
        ys, xs = np.nonzero(self.mask > 0.02)
        return (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)


class Font:
    """A font at a fixed size, with cached glyph masks.

    >>> font = Font(size=32)
    >>> raster = font.render("hello")
    >>> raster.mask.shape == (raster.height, raster.width)
    True
    >>> raster.ink_coverage > 0
    True
    """

    def __init__(
        self,
        name: Optional[str] = None,
        path: Optional[str] = None,
        size: float = 48.0,
        ss: int = DEFAULT_SS,
    ) -> None:
        if size <= 0:
            raise ValueError(f"size must be positive, got {size}")
        self.name = name or DEFAULT_FONT
        self.path = resolve_font(name, path)
        self.size = float(size)
        self.ss = max(1, int(ss))
        self._ft = None
        self._glyphs: Dict[str, Glyph] = {}
        self._kerns: Dict[Tuple[str, str], float] = {}
        self._load()

    # -- loading ----------------------------------------------------------- #
    def _load(self):
        from PIL import ImageFont

        scaled = int(round(self.size * self.ss))
        if self.path:
            self._ft = ImageFont.truetype(self.path, scaled)
        else:
            self._ft = ImageFont.load_default(scaled)
        # getmetrics() and getbbox() both report in *supersampled* pixels,
        # because the font was loaded at size*ss. Divide back down so every
        # public metric is in font pixels, which is what callers expect.
        ascent_ss, descent_ss = self._ft.getmetrics()
        self._ascent = ascent_ss / self.ss
        self._descent = descent_ss / self.ss
        # x-height and cap height, measured from real glyphs, in font px.
        self._x_height = self._measure("x") / self.ss
        self._cap_height = self._measure("H") / self.ss
        return self._ft

    def _measure(self, char: str) -> float:
        try:
            bbox = self._ft.getbbox(char, anchor="ls")
        except TypeError:
            bbox = self._ft.getbbox(char)
        if bbox is None:
            return 0.0
        _x0, y0, _x1, y1 = bbox
        return float(y1 - y0)

    @property
    def ascent(self) -> float:
        """Distance from the baseline up, in font px."""
        return float(self._ascent)

    @property
    def descent(self) -> float:
        """Distance from the baseline down, in font px."""
        return float(self._descent)

    @property
    def line_height(self) -> float:
        return float(self._ascent + self._descent)

    @property
    def x_height(self) -> float:
        return float(self._x_height)

    @property
    def cap_height(self) -> float:
        return float(self._cap_height)

    def scale(self, size: Optional[float] = None) -> "Font":
        """A copy of this font at another size (shares nothing but intent)."""
        return Font(name=self.name, path=self.path, size=self.size if size is None else size, ss=self.ss)

    # -- glyphs ------------------------------------------------------------ #
    def glyph(self, char: str) -> Glyph:
        """Rasterise ``char`` at this font's size, cached.

        The mask is returned at ``ss`` resolution; divide coordinates by
        ``ss`` to get font pixels. ``bearing_y`` is measured from the
        baseline, positive downward.
        """
        cached = self._glyphs.get(char)
        if cached is not None:
            return cached

        ft = self._ft
        ss = self.ss
        try:
            advance = float(ft.getlength(char))
        except Exception:
            advance = float(self.size * ss * 0.5)

        pad = int(round(self.size * ss * 0.35)) + 4
        canvas_w = max(int(math.ceil(advance)) + 2 * pad + 4, 2 * pad + 4)
        canvas_h = int(round(self._ascent + self._descent)) + 2 * pad + 4
        baseline_y = pad + int(round(self._ascent))

        from PIL import Image, ImageDraw

        image = Image.new("L", (canvas_w, canvas_h), 0)
        draw = ImageDraw.Draw(image)
        try:
            draw.text((pad, baseline_y), char, font=ft, fill=255, anchor="ls")
        except (TypeError, ValueError):
            draw.text((pad, baseline_y), char, font=ft, fill=255)
        mask = _from_image(image)

        # If ink touched the padding edge, widen and try once more.
        if mask.size:
            ys, xs = np.nonzero(mask > 0.0)
            if xs.size and (xs.min() <= 0 or ys.min() <= 0 or xs.max() >= canvas_w - 1 or ys.max() >= canvas_h - 1):
                pad *= 2
                canvas_w = max(int(math.ceil(advance)) + 2 * pad + 4, 2 * pad + 4)
                canvas_h = int(round(self._ascent + self._descent)) + 2 * pad + 4
                baseline_y = pad + int(round(self._ascent))
                image = Image.new("L", (canvas_w, canvas_h), 0)
                draw = ImageDraw.Draw(image)
                try:
                    draw.text((pad, baseline_y), char, font=ft, fill=255, anchor="ls")
                except (TypeError, ValueError):
                    draw.text((pad, baseline_y), char, font=ft, fill=255)
                mask = _from_image(image)

        ys, xs = np.nonzero(mask > 0.0)
        if xs.size == 0:
            glyph_mask = np.zeros((1, 1), dtype=np.float32)
            bx = by = 0.0
        else:
            x0, x1 = int(xs.min()), int(xs.max()) + 1
            y0, y1 = int(ys.min()), int(ys.max()) + 1
            glyph_mask = np.ascontiguousarray(mask[y0:y1, x0:x1])
            bx = float(x0 - pad)
            by = float(y0 - baseline_y)

        glyph = Glyph(
            char=char,
            mask=glyph_mask,
            advance=advance / ss,
            bearing_x=bx / ss,
            bearing_y=by / ss,
            size=self.size,
        )
        self._glyphs[char] = glyph
        return glyph

    def glyph_mask(self, char: str, size: Optional[float] = None) -> np.ndarray:
        """Coverage mask for ``char`` at ``size`` (defaults to this font's size)."""
        if size is None or abs(size - self.size) < 1e-9:
            return self.glyph(char).mask
        return self.scale(size).glyph(char).mask

    def advance_of(self, text: str, tracking: float = 0.0, kerning: bool = True) -> float:
        """Total pen travel for ``text`` in font px."""
        return self.layout(text, tracking=tracking, kerning=kerning).advance

    def kern(self, a: str, b: str) -> float:
        """Kerning adjustment between two characters, in font px."""
        if not a or not b:
            return 0.0
        key = (a, b)
        cached = self._kerns.get(key)
        if cached is not None:
            return cached
        try:
            alone = self._ft.getlength(a) + self._ft.getlength(b)
            pair = self._ft.getlength(a + b)
        except Exception:
            value = 0.0
        else:
            value = (pair - alone) / self.ss
        self._kerns[key] = value
        return value

    # -- layout ------------------------------------------------------------ #
    def layout(self, text: str, tracking: float = 0.0, kerning: bool = True) -> "Line":
        """Place every character of ``text`` relative to a pen at the origin."""
        pen = 0.0
        placements: List[Placement] = []
        for index, char in enumerate(text):
            glyph = self.glyph(char)
            placements.append(
                Placement(char=char, x=pen, glyph=glyph, index=index)
            )
            pen += glyph.advance
            if kerning and index + 1 < len(text):
                pen += self.kern(char, text[index + 1])
            if tracking:
                pen += float(tracking)
        return Line(placements=placements, advance=pen, tracking=float(tracking))

    # -- rendering --------------------------------------------------------- #
    def render(self, text: str, tracking: float = 0.0, kerning: bool = True) -> Raster:
        """Render one line of ``text`` into a coverage mask at font resolution."""
        line = self.layout(text, tracking=tracking, kerning=kerning)
        if not line.placements:
            return Raster(
                mask=np.zeros((1, max(1, int(self.size))), dtype=np.float32),
                width=max(1, int(self.size)),
                height=max(1, int(self.size)),
                baseline=self.ascent,
                size=self.size,
                text=text,
                advance=0.0,
            )

        # Work at ss resolution, then box-downsample once at the end.
        ss = self.ss
        pad = int(round(self.size * ss * 0.5)) + 8
        width = int(math.ceil(line.advance * ss)) + 2 * pad + 8
        height = int(math.ceil(self.line_height * ss)) + 2 * pad + 8
        # line_height is in font px; *ss converts it to the supersampled canvas.
        baseline = pad + int(round(self.ascent * ss))
        canvas = np.zeros((height, width), dtype=np.float32)

        for placement in line.placements:
            glyph = placement.glyph
            if glyph.is_empty:
                continue
            mask = glyph.mask
            x = int(round(placement.x * ss)) + int(round(glyph.bearing_x * ss)) + pad
            y = int(round(glyph.bearing_y * ss)) + baseline
            stamp(canvas, mask, x, y, gain=1.0)

        out = box_downsample(canvas, ss) if ss > 1 else canvas
        # Trim to the ink, keeping the baseline coordinate honest.
        ys, xs = np.nonzero(out > 0.0)
        if xs.size == 0:
            return Raster(mask=out, width=out.shape[1], height=out.shape[0],
                          baseline=baseline / ss, size=self.size, text=text,
                          advance=line.advance / ss)
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        trimmed = np.ascontiguousarray(out[y0:y1, x0:x1])
        return Raster(
            mask=trimmed,
            width=int(x1 - x0),
            height=int(y1 - y0),
            baseline=baseline / ss - y0,
            size=self.size,
            text=text,
            advance=line.advance / ss,
        )

    def render_block(
        self,
        text: str,
        tracking: float = 0.0,
        kerning: bool = True,
        leading: float = 1.25,
        align: str = "left",
        margin: float = 0.0,
    ) -> Raster:
        """Render multi-line ``text``. ``leading`` is a multiple of line height."""
        lines = text.split("\n")
        rasters = [self.render(line, tracking=tracking, kerning=kerning) for line in lines]
        step = self.line_height * float(leading)
        width = max([r.width for r in rasters] + [1])
        tallest = max([r.height for r in rasters] + [1])
        pad = int(margin)
        total_w = width + 2 * pad
        total_h = int(math.ceil(step * (len(rasters) - 1))) + tallest + 2 * pad

        canvas = np.zeros((total_h, total_w), dtype=np.float32)
        for index, raster in enumerate(rasters):
            y = pad + int(round(index * step))
            if align == "center":
                x = pad + (width - raster.width) // 2
            elif align == "right":
                x = pad + width - raster.width
            else:
                x = pad
            stamp(canvas, raster.mask, x, y)
        return Raster(
            mask=canvas,
            width=canvas.shape[1],
            height=canvas.shape[0],
            baseline=0.0,
            size=self.size,
            text=text,
            advance=0.0,
        )


@dataclass
class Placement:
    """Where one character belongs, relative to the pen at x=0."""

    char: str
    x: float
    glyph: Glyph
    index: int = 0

    @property
    def is_empty(self) -> bool:
        return self.glyph.is_empty


@dataclass
class Line:
    """A laid-out line: placements plus the total pen travel."""

    placements: List[Placement]
    advance: float
    tracking: float = 0.0

    def __len__(self) -> int:
        return len(self.placements)

    def __iter__(self):
        return iter(self.placements)

    @property
    def text(self) -> str:
        return "".join(p.char for p in self.placements)


# --------------------------------------------------------------------------- #
# field helpers (used by the machines)
# --------------------------------------------------------------------------- #
def resize_mask(mask: np.ndarray, height: int, width: Optional[int] = None) -> np.ndarray:
    """Resample a coverage mask (bilinear). Used for squashed reflections."""
    from PIL import Image

    m = np.asarray(mask, dtype=np.float32)
    h, w = m.shape
    width = int(width) if width is not None else max(1, int(round(w * height / max(h, 1))))
    out = _to_image(m).resize((width, int(height)), Image.BILINEAR)
    return _from_image(out)


def shift_rows(mask: np.ndarray, offsets) -> np.ndarray:
    """Shift each row of ``mask`` horizontally by ``offsets[y]`` pixels.

    This is how a reflection wobbles: the ink stays put vertically but slides
    sideways, which reads as water rather than as blur.
    """
    m = np.asarray(mask, dtype=np.float32)
    h = m.shape[0]
    offsets = np.asarray(offsets, dtype=np.float64)
    out = np.empty_like(m)
    for y in range(h):
        out[y] = np.roll(m[y], int(round(offsets[y])))
    return out


def noise_field(rng: np.random.Generator, shape: Tuple[int, int], sigma: float = 1.0) -> np.ndarray:
    """Smoothed noise in [0, 1] - a field of which pixels let go."""
    field = rng.standard_normal(shape).astype(np.float32)
    blurred = _fft_blur(field, max(sigma, 0.5))
    lo, hi = float(blurred.min()), float(blurred.max())
    if hi - lo < 1e-9:
        return np.zeros(shape, dtype=np.float32)
    return ((blurred - lo) / (hi - lo)).astype(np.float32)


def gradient_field(shape: Tuple[int, int], direction: str = "x") -> np.ndarray:
    """A smooth 0..1 ramp along x, y, radial or diag."""
    h, w = shape
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    if direction == "x":
        return np.repeat(xx, h, axis=0)
    if direction == "y":
        return np.repeat(yy, w, axis=1)
    if direction == "diag":
        return ((xx + yy) / 2.0).astype(np.float32)
    cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
    r = np.sqrt(((yy * h - cy) / max(cy, 1e-6)) ** 2 + ((xx * w - cx) / max(cx, 1e-6)) ** 2)
    return np.clip(r / np.sqrt(2.0), 0.0, 1.0).astype(np.float32)
