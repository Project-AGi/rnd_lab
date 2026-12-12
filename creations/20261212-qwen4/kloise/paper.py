"""kloise.paper — the sheet.

A :class:`Paper` is a float surface in ``[0, 1]`` where ``0.0`` is full black
and ``1.0`` is untouched paper. The inversion is deliberate: it matches how ink
behaves (it takes light away) and it makes the composite operations below
trivial and physically sensible.

Two kinds of marking exist, and the difference matters:

* :meth:`Paper.ink` blends toward an ink colour. It is what printing looks
  like when you lay one coat down.
* :meth:`Paper.strike` multiplies the surface by ``1 - density*mask``. This is
  what overlapping coats look like: a letter struck twice is *darker* than one
  struck once, never the same. Opaque pasting would destroy that, which is why
  this module exists instead of ``ImageDraw.text``.

In between, :meth:`Paper.bleach` moves the surface back toward paper white —
abrasion, erasure, a page that has been handled too much.

The surface is born with fibre: low-frequency mottling plus fine grain, both
derived from ``seed``, so a sheet is reproducible and slightly imperfect.

Operations are in-place where they can be and return the Paper, so they chain.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Sequence, Tuple

import numpy as np

BLACK = 0.0
WHITE = 1.0

_LUMA = np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _as_mask(mask, shape: Tuple[int, int]) -> np.ndarray:
    """Coerce *mask* to a float32 array of shape ``shape`` in [0, 1]."""
    m = np.asarray(mask, dtype=np.float32)
    if m.ndim == 3 and m.shape[-1] in (3, 4):
        m = m[..., :3] @ _LUMA
    if m.ndim != 2:
        raise ValueError(f"mask must be 2-D (or RGB), got shape {m.shape}")
    if m.shape != shape:
        raise ValueError(f"mask shape {m.shape} does not match sheet {shape}")
    return np.clip(m, 0.0, 1.0)


def _as_colour(color, channels: int) -> np.ndarray:
    """Coerce *color* to a float32 vector broadcastable over the surface."""
    if color is None:
        return np.zeros(0, dtype=np.float32)
    c = np.asarray(color, dtype=np.float32)
    if c.ndim == 0:
        c = np.full((channels,), float(c), dtype=np.float32)
    elif c.ndim == 1:
        if channels == 3 and c.size == 1:
            c = np.repeat(c, 3)
        elif c.size != channels:
            raise ValueError(f"colour has {c.size} channels, sheet has {channels}")
    else:
        raise ValueError(f"colour must be scalar or 1-D, got shape {c.shape}")
    return c


def _fft_blur(arr: np.ndarray, sigma: float) -> np.ndarray:
    """Gaussian blur via FFT. Works on HxW and HxWxC."""
    if sigma <= 0:
        return np.asarray(arr, dtype=np.float32)
    h, w = arr.shape[-2], arr.shape[-1]
    # rfft2 keeps full-resolution rows and half-resolution columns.
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    kernel = np.exp(-2.0 * (np.pi ** 2) * sigma ** 2 * (fy ** 2 + fx ** 2))
    spec = np.fft.rfft2(arr, axes=(-2, -1)) * kernel
    # np.fft.irfft takes a single axis, so undo the two transforms in turn.
    real = np.fft.irfft(spec, n=w, axis=-1)
    out = np.fft.irfft(real, n=h, axis=-2)
    return np.asarray(out, dtype=np.float32)


def _max_filter(mask: np.ndarray, radius: int) -> np.ndarray:
    """Dilate a float mask by a square structuring element (numpy, no scipy)."""
    if radius <= 0:
        return mask
    out = mask.copy()
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            shifted = np.roll(np.roll(mask, dy, axis=0), dx, axis=1)
            if dy > 0:
                shifted[:dy] = 0.0
            elif dy < 0:
                shifted[dy:] = 0.0
            if dx > 0:
                shifted[:, :dx] = 0.0
            elif dx < 0:
                shifted[:, dx:] = 0.0
            np.maximum(out, shifted, out=out)
    return out


def _min_filter(mask: np.ndarray, radius: int) -> np.ndarray:
    """Erode a float mask by a square structuring element."""
    if radius <= 0:
        return mask
    return 1.0 - _max_filter(1.0 - mask, radius)


# --------------------------------------------------------------------------- #
# Paper
# --------------------------------------------------------------------------- #
@dataclass
class Paper:
    """A sheet: ``width`` x ``height`` pixels of paper with fibre and grain.

    ``tone`` is the starting lightness of the sheet (0 black .. 1 white);
    ``fiber`` is how much texture it carries (0 = dead flat, 0.15 = rag paper);
    ``seed`` fixes the texture; ``colour`` selects a 3-channel surface.

    >>> sheet = Paper(240, 120, tone=0.94, fiber=0.03, seed=7)
    >>> before = sheet.mean()
    >>> _ = sheet.ink(np.ones((120, 240), dtype=np.float32), density=0.5)
    >>> sheet.mean() < before
    True
    """

    width: int
    height: int
    tone: float = 0.94
    fiber: float = 0.02
    seed: int = 0
    colour: bool = False

    surface: Optional[np.ndarray] = field(default=None, repr=False, compare=False)

    def __post_init__(self) -> None:
        if self.width < 1 or self.height < 1:
            raise ValueError("paper must have positive size")
        if not 0.0 <= self.tone <= 1.0:
            raise ValueError(f"tone must be in [0,1], got {self.tone}")
        if self.fiber < 0:
            raise ValueError(f"fiber must be >= 0, got {self.fiber}")
        shape = (self.height, self.width, 3) if self.colour else (self.height, self.width)
        if self.surface is None:
            self.surface = self._new_sheet(shape)
        else:
            s = np.asarray(self.surface, dtype=np.float32)
            if s.shape != shape:
                raise ValueError(f"surface shape {s.shape} does not match {shape}")
            self.surface = s

    # -- construction ------------------------------------------------------ #
    @property
    def shape(self) -> Tuple[int, ...]:
        return tuple(self.surface.shape)  # type: ignore[return-value]

    @property
    def channels(self) -> int:
        s = self.surface
        return 1 if s is None or s.ndim == 2 else int(s.shape[-1])

    def _new_sheet(self, shape: Tuple[int, ...]) -> np.ndarray:
        rng = np.random.default_rng(int(self.seed) & 0xFFFFFFFF)
        sheet = np.full(shape, float(self.tone), dtype=np.float32)
        if self.fiber > 0:
            base = rng.standard_normal(shape[:2]).astype(np.float32)
            mottle = _fft_blur(base, max(2.0, shape[0] / 40.0))
            mottle /= max(float(np.abs(mottle).max()), 1e-6)
            grain = rng.standard_normal(shape[:2]).astype(np.float32)
            texture = self.fiber * (0.85 * mottle + 0.15 * grain)
            sheet += texture[..., None] if shape[-1] == 3 else texture
        return np.clip(sheet, 0.0, 1.0).astype(np.float32)

    def copy(self) -> "Paper":
        return Paper(
            width=self.width,
            height=self.height,
            tone=float(self.tone),
            fiber=float(self.fiber),
            seed=int(self.seed),
            colour=bool(self.colour),
            surface=self.surface.copy(),
        )

    # -- marking ----------------------------------------------------------- #
    def ink(self, mask, density: float = 1.0, colour: Optional[Sequence[float]] = None) -> "Paper":
        """Lay a translucent coat of ink. ``density`` scales coverage."""
        m = _as_mask(mask, self.surface.shape[:2])  # type: ignore[union-attr]
        a = np.clip(m * float(density), 0.0, 1.0)
        c = _as_colour(colour, self.channels)
        if c.size == 0:
            target = np.float32(BLACK)
        else:
            target = c.reshape((1, 1, -1)) if self.channels == 3 else c[0]
        s = self.surface
        if self.channels == 3:
            s *= 1.0 - a[..., None]
            s += target * a[..., None]
        else:
            s *= 1.0 - a
            s += target * a
        np.clip(s, 0.0, 1.0, out=s)
        return self

    def strike(self, mask, density: float = 1.0) -> "Paper":
        """Multiply the surface by ``1 - density*mask``: a second coat of ink.

        Overlapping marks compound, and a strike can never lighten the sheet.
        That is what makes double-struck type read as ink rather than as opaque
        paste.

        Note the honest relationship to :meth:`ink`: for *black* ink the two are
        the same operation, because black absorbs proportionally
        (``s*(1-a) + 0*a == s*(1-a)``). They diverge only when the ink has a
        colour: ``ink`` moves the surface toward that colour, while ``strike``
        keeps darkening toward black. Use ``strike`` when you want a second
        pass of the same darkening, and ``ink`` when you want a colour.
        """
        m = _as_mask(mask, self.surface.shape[:2])  # type: ignore[union-attr]
        a = np.clip(m * float(density), 0.0, 1.0)
        if self.channels == 3:
            a = a[..., None]
        s = self.surface
        s *= 1.0 - a
        np.clip(s, 0.0, 1.0, out=s)
        return self

    def bleach(self, mask, amount: float = 1.0) -> "Paper":
        """Abrade the surface back toward paper white."""
        m = _as_mask(mask, self.surface.shape[:2])  # type: ignore[union-attr]
        a = np.clip(m * float(amount), 0.0, 1.0)
        if self.channels == 3:
            a = a[..., None]
        s = self.surface
        s += (WHITE - s) * a
        np.clip(s, 0.0, 1.0, out=s)
        return self

    # -- physics ----------------------------------------------------------- #
    def blur(self, sigma: float) -> "Paper":
        """Diffuse everything on the sheet (ink bleeding into the fibre)."""
        self.surface = _fft_blur(self.surface, float(sigma)).astype(np.float32)  # type: ignore[arg-type]
        np.clip(self.surface, 0.0, 1.0, out=self.surface)
        return self

    def dilate(self, radius: int) -> "Paper":
        """Thicken the ink (heavy impression, or a wet sheet)."""
        dark = _max_filter(1.0 - self.surface, int(radius))  # type: ignore[arg-type]
        self.surface = (1.0 - dark).astype(np.float32)
        return self

    def erode(self, radius: int) -> "Paper":
        """Thin the ink."""
        dark = _min_filter(1.0 - self.surface, int(radius))  # type: ignore[arg-type]
        self.surface = (1.0 - dark).astype(np.float32)
        return self

    def vignette(self, strength: float = 0.25) -> "Paper":
        """Darken the edges of the sheet, as if it had been handled a lot."""
        h, w = self.height, self.width
        yy = (np.arange(h, dtype=np.float32) - (h - 1) / 2) / max(h / 2, 1e-6)
        xx = (np.arange(w, dtype=np.float32) - (w - 1) / 2) / max(w / 2, 1e-6)
        r = np.sqrt(yy[:, None] ** 2 + xx[None, :] ** 2) / np.sqrt(2.0)
        fall = np.clip(r, 0.0, 1.0) ** 2 * float(strength)
        s = self.surface
        s *= 1.0 - fall[..., None] if self.channels == 3 else (1.0 - fall)
        np.clip(s, 0.0, 1.0, out=s)
        return self

    def invert(self) -> "Paper":
        self.surface = (1.0 - self.surface).astype(np.float32)  # type: ignore[union-attr]
        return self

    # -- measurement ------------------------------------------------------- #
    def mean(self) -> float:
        return float(np.mean(self.surface))  # type: ignore[arg-type]

    def ink_coverage(self, threshold: float = 0.5) -> float:
        """Fraction of the sheet darker than ``threshold``."""
        return float(np.mean(np.asarray(self.surface) < threshold))  # type: ignore[arg-type]

    def contrast(self) -> float:
        s = np.asarray(self.surface).reshape(-1)
        return float(s.max() - s.min())

    def is_blank(self) -> bool:
        return bool(np.allclose(self.surface, self.tone, atol=1e-3))  # type: ignore[arg-type]

    # -- io ---------------------------------------------------------------- #
    def save(self, path: str) -> str:
        from PIL import Image  # local import: keeps this module numpy-only

        arr = (np.clip(np.asarray(self.surface, dtype=np.float32), 0.0, 1.0) * 255).round().astype(np.uint8)
        Image.fromarray(arr, mode="L" if arr.ndim == 2 else "RGB").save(path)
        return path

    @classmethod
    def from_surface(cls, surface, tone: Optional[float] = None, **kw) -> "Paper":
        s = np.asarray(surface, dtype=np.float32)
        if s.ndim == 2:
            h, w = s.shape
            colour = False
        elif s.ndim == 3 and s.shape[-1] in (1, 3):
            h, w = s.shape[:2]
            colour = s.shape[-1] == 3
        else:
            raise ValueError(f"cannot read surface of shape {s.shape}")
        return cls(
            width=w,
            height=h,
            tone=float(s.mean()) if tone is None else float(tone),
            colour=colour,
            surface=np.clip(s, 0.0, 1.0).astype(np.float32),
            **kw,
        )


# --------------------------------------------------------------------------- #
# module-level io (handy for scripts)
# --------------------------------------------------------------------------- #
def load_surface(path: str) -> np.ndarray:
    """Read a PNG into a float32 surface in [0, 1]."""
    from PIL import Image

    arr = np.asarray(Image.open(path), dtype=np.float32) / 255.0
    return arr if arr.ndim == 2 else arr[..., :3]


def save_surface(surface, path: str) -> str:
    from PIL import Image

    arr = (np.clip(np.asarray(surface, dtype=np.float32), 0.0, 1.0) * 255).round().astype(np.uint8)
    Image.fromarray(arr, mode="L" if arr.ndim == 2 else "RGB").save(path)
    return path
