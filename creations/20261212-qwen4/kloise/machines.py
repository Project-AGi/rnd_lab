"""kloise.machines — small deterministic presses.

A machine is a pure function: ``(text, params..., seed) -> Paper``. No global
state, no hidden randomness, no clock. The same input always produces the same
sheet, which is what makes these testable and what makes a frame reproducible
when someone else runs it.

Every machine takes the same ``MachineParams`` dataclass and ignores the fields
it cannot use. Machines never write to disk and never open files themselves;
they only know how to mark paper. (``Font`` does read the filesystem to resolve
a font name, which is the one place a machine reaches outside itself.)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

from .paper import Paper
from .press import (
    Font,
    flip_mask,
    gradient_field,
    noise_field,
    resize_mask,
    rotate_mask,
    shift_rows,
    stamp,
)

# --------------------------------------------------------------------------- #
# shared parameters
# --------------------------------------------------------------------------- #
@dataclass
class MachineParams:
    """Shared knobs. Every machine accepts these; most ignore what they cannot use.

    ``size`` is font size in pixels, ``margin`` a border, ``ink`` a density in
    [0, 1], ``tone`` the paper's starting lightness, ``fiber`` its texture,
    ``seed`` the only source of randomness, ``font`` a font name or path, and
    ``colour`` an optional RGB ink colour.
    """

    size: float = 72.0
    margin: int = 40
    ink: float = 0.92
    tone: float = 0.95
    fiber: float = 0.02
    seed: int = 0
    font: str = "dejavu"
    colour: Optional[Tuple[float, float, float]] = None
    tracking: float = 0.0

    def paper(self, width: int, height: int) -> Paper:
        """A sheet for this machine, coloured if the ink is coloured."""
        return Paper(
            width=width,
            height=height,
            tone=self.tone,
            fiber=self.fiber,
            seed=self.seed,
            colour=self.colour is not None,
        )

    def font_for(self, size: Optional[float] = None) -> Font:
        return Font(name=self.font, size=self.size if size is None else size)


@dataclass
class Frame:
    """A machine's output plus the numbers that describe it."""

    paper: Paper
    machine: str
    text: str
    params: Dict[str, object]

    @property
    def width(self) -> int:
        return self.paper.width

    @property
    def height(self) -> int:
        return self.paper.height

    @property
    def ink_coverage(self) -> float:
        return self.paper.ink_coverage()

    def describe(self) -> str:
        return (
            f"{self.machine} {self.text!r} {self.width}x{self.height} "
            f"ink={self.ink_coverage:.3f} contrast={self.paper.contrast():.3f}"
        )


def _finish(machine: str, text: str, params: MachineParams, paper: Paper) -> Frame:
    return Frame(
        paper=paper,
        machine=machine,
        text=text,
        params={
            "size": params.size,
            "margin": params.margin,
            "ink": params.ink,
            "tone": params.tone,
            "fiber": params.fiber,
            "seed": params.seed,
            "font": params.font,
            "tracking": params.tracking,
        },
    )


def _fit(text: str, font: Font, max_width: float, tracking: float = 0.0) -> Tuple[Font, float]:
    """Shrink the font until ``text`` fits ``max_width``. Returns (font, tracking)."""
    size = font.size
    for _ in range(60):
        probe = Font(name=font.name, path=font.path, size=size)
        if probe.advance_of(text, tracking=tracking) <= max_width:
            return probe, tracking
        size *= 0.94
    return Font(name=font.name, path=font.path, size=max(size, 4.0)), tracking


# --------------------------------------------------------------------------- #
# press — the honest machine
# --------------------------------------------------------------------------- #
def press(
    text: str,
    params: Optional[MachineParams] = None,
    width: int = 900,
    height: int = 460,
    align: str = "centre",
    double_strike: bool = False,
    bleed: float = 0.0,
    vignette: float = 0.0,
) -> Frame:
    """Set ``text`` carefully on a sheet and print it once.

    This is the baseline every other machine is measured against: no tricks,
    no distortion, just type on paper with fibre and translucent ink.
    """
    p = params or MachineParams()
    paper = p.paper(width, height)

    font = p.font_for()
    inner_w = width - 2 * p.margin
    font, tracking = _fit(text, font, inner_w, p.tracking)

    raster = font.render(text, tracking=tracking)
    if raster.mask.size == 0:
        return _finish("press", text, p, paper)

    x = p.margin + max(0, (inner_w - raster.width) // 2) if align == "centre" else p.margin
    y = p.margin + max(0, (height - 2 * p.margin - raster.height) // 2)

    mask = _place(paper, raster.mask, x, y)
    paper.ink(mask, density=p.ink, colour=p.colour)
    if double_strike:
        paper.strike(mask, density=p.ink * 0.6)
    if bleed > 0:
        paper.blur(bleed)
    if vignette > 0:
        paper.vignette(vignette)
    return _finish("press", text, p, paper)


# --------------------------------------------------------------------------- #
# rain - letters let go of the baseline
# --------------------------------------------------------------------------- #
def rain(
    text: str,
    params: Optional[MachineParams] = None,
    width: int = 900,
    height: int = 620,
    spread: float = 1.0,
    drift: float = 1.0,
    thinning: float = 0.75,
) -> Frame:
    """Print ``text``, then let each letter fall from the baseline a little.

    Letters keep their order and their horizontal spacing; only their vertical
    position and their ink density change. The fall grows along the line, so the
    word dissolves downward instead of scattering.
    """
    p = params or MachineParams()
    paper = p.paper(width, height)
    font = p.font_for()
    inner_w = width - 2 * p.margin
    font, tracking = _fit(text, font, inner_w, p.tracking)

    line = font.layout(text, tracking=tracking)
    if not line.placements:
        return _finish("rain", text, p, paper)

    # Vertical step between letters, shrunk so the whole fall fits the sheet.
    step = font.line_height * 0.95
    available = max(1.0, height - 2 * p.margin - font.line_height)
    if step * max(len(line) - 1, 1) > available:
        step = available / max(len(line) - 1, 1)

    rng = np.random.default_rng(p.seed & 0xFFFFFFFF)
    tallest = max((pl.glyph.height for pl in line.placements if not pl.glyph.is_empty), default=1)
    widest = max((pl.glyph.width for pl in line.placements if not pl.glyph.is_empty), default=1)
    floor_y = height - p.margin - tallest
    floor_x = width - p.margin - widest

    for index, placement in enumerate(line):
        glyph = placement.glyph
        if glyph.is_empty:
            continue
        t = index / max(len(line) - 1, 1)
        fall = t * available * float(spread)
        fall += float(rng.normal(0.0, step * 0.25 * float(drift)))
        x = min(max(p.margin + placement.x + glyph.bearing_x, p.margin), max(floor_x, p.margin))
        y = min(max(fall + glyph.bearing_y, p.margin), max(floor_y, p.margin))
        mask = _place(paper, glyph.mask, int(round(x)), int(round(y)))
        density = p.ink * float(1.0 - thinning * t)
        paper.ink(mask, density=max(density, 0.0), colour=p.colour)

    return _finish("rain", text, p, paper)


# --------------------------------------------------------------------------- #
# water — a word and its reflection
# --------------------------------------------------------------------------- #
def water(
    text: str,
    params: Optional[MachineParams] = None,
    width: int = 900,
    height: int = 560,
    waterline: float = 0.55,
    squash: float = 0.75,
    wobble: float = 6.0,
    fade: float = 0.55,
) -> Frame:
    """Print ``text`` above a waterline, then print its reflection below it.

    The reflection is the same ink, flipped, squashed, and slid sideways by a
    smooth per-row offset. Rows slide by different amounts, which is what makes
    it read as water instead of as blur.
    """
    p = params or MachineParams()
    paper = p.paper(width, height)
    font = p.font_for()
    inner_w = width - 2 * p.margin
    font, tracking = _fit(text, font, inner_w, p.tracking)

    raster = font.render(text, tracking=tracking)
    if raster.mask.size == 0:
        return _finish("water", text, p, paper)

    line_y = int(round(height * waterline))
    x = p.margin + max(0, (inner_w - raster.width) // 2)
    y = line_y - raster.height

    # the word itself
    paper.ink(_place(paper, raster.mask, x, y), density=p.ink, colour=p.colour)

    # the reflection: flip, squash, wobble, fade with depth
    reflected = flip_mask(raster.mask, vertical=True)
    short_h = max(2, int(round(raster.height * squash)))
    squashed = resize_mask(reflected, short_h)
    offsets = (np.sin(np.linspace(0.0, 4.0 * math.pi, short_h)) * wobble).astype(np.float32)
    wobbling = shift_rows(squashed, offsets)

    region = np.zeros((paper.height, paper.width), dtype=np.float32)
    stamp(region, wobbling, x, line_y + 2, gain=1.0)

    # Fade with depth below the waterline, across the whole sheet.
    rows = np.arange(paper.height, dtype=np.float32)
    depth = np.clip((rows - line_y) / max(short_h, 1), 0.0, 1.0)
    attenuation = (1.0 - float(fade) * depth) ** 1.5
    region *= attenuation[:, None] if region.ndim == 3 else attenuation[:, None]

    paper.ink(region, density=p.ink * 0.85, colour=p.colour)

    paper.blur(0.4)
    return _finish("water", text, p, paper)


def _place(paper: Paper, mask: np.ndarray, x: int, y: int) -> np.ndarray:
    """Return a full-sheet mask with ``mask`` stamped at ``(x, y)``."""
    canvas = np.zeros((paper.height, paper.width), dtype=np.float32)
    stamp(canvas, mask, int(x), int(y))
    return canvas


# --------------------------------------------------------------------------- #
# decay — a line that has lost some of itself
# --------------------------------------------------------------------------- #
def decay(
    text: str,
    params: Optional[MachineParams] = None,
    width: int = 900,
    height: int = 300,
    amount: float = 0.45,
    direction: str = "x",
    grain: float = 2.0,
) -> Frame:
    """Print ``text``, then abrade ``amount`` of it away.

    A smoothed noise field decides which pixels let go; a ramp biases *where*
    in the sheet the loss begins, so the line does not vanish evenly but
    progressively, from one end.
    """
    p = params or MachineParams()
    paper = p.paper(width, height)
    font = p.font_for()
    inner_w = width - 2 * p.margin
    font, tracking = _fit(text, font, inner_w, p.tracking)

    raster = font.render(text, tracking=tracking)
    if raster.mask.size == 0:
        return _finish("decay", text, p, paper)

    x = p.margin + max(0, (inner_w - raster.width) // 2)
    y = p.margin + max(0, (height - 2 * p.margin - raster.height) // 2)
    paper.ink(_place(paper, raster.mask, x, y), density=p.ink, colour=p.colour)

    rng = np.random.default_rng((p.seed ^ 0x5EED) & 0xFFFFFFFF)
    noise = noise_field(rng, (paper.height, paper.width), sigma=grain)
    ramp = gradient_field((paper.height, paper.width), direction=direction)
    loss = np.clip((noise - 0.5) * 2.0 * amount + ramp * amount * 0.8, 0.0, 1.0)
    paper.bleach(loss, amount=1.0)
    paper.blur(0.3)
    return _finish("decay", text, p, paper)


# --------------------------------------------------------------------------- #
# swarm — letters on a curve
# --------------------------------------------------------------------------- #
def swarm(
    text: str,
    params: Optional[MachineParams] = None,
    width: int = 900,
    height: int = 560,
    curve: str = "wave",
    amplitude: float = 0.18,
    rotate: bool = True,
    repeat: int = 1,
) -> Frame:
    """Place every letter along a curve, each rotated to the curve's tangent.

    ``curve`` is ``wave``, ``arc``, ``circle`` or ``spiral``. The letters stay
    in reading order; the curve decides where they sit and which way they face.
    """
    p = params or MachineParams()
    paper = p.paper(width, height)
    font = p.font_for()
    inner_w = width - 2 * p.margin
    font, tracking = _fit(text, font, inner_w, p.tracking)

    line = font.layout(text, tracking=tracking)
    total = font.advance_of(text, tracking=tracking)
    copies = max(1, int(repeat))

    canvas = np.zeros((paper.height, paper.width), dtype=np.float32)
    cx, cy = paper.width / 2.0, paper.height / 2.0
    radius = min(paper.width, paper.height) * 0.36

    for copy in range(copies):
        for index, placement in enumerate(line):
            glyph = placement.glyph
            if glyph.is_empty:
                continue
            t = placement.x / max(total, 1e-6)

            if curve == "arc":
                theta = math.pi * (0.15 + 0.7 * t)
                px = cx + radius * math.cos(theta) * 1.4 - radius * 0.0
                py = cy + radius * math.sin(theta) * 0.9
                tangent = math.atan2(radius * 0.9 * math.cos(theta), -radius * 1.4 * math.sin(theta))
            elif curve == "circle":
                theta = 2.0 * math.pi * t + copy * 0.6
                px = cx + radius * math.cos(theta)
                py = cy + radius * math.sin(theta)
                tangent = theta + math.pi / 2.0
            elif curve == "spiral":
                theta = 2.0 * math.pi * (t * 1.6 + copy * 0.35)
                r = radius * (0.35 + 0.65 * t)
                px = cx + r * math.cos(theta)
                py = cy + r * math.sin(theta)
                tangent = theta + math.pi / 2.0
            else:  # wave
                px = p.margin + t * (paper.width - 2 * p.margin)
                py = cy + amplitude * paper.height * math.sin(2.0 * math.pi * t + copy * 0.8)
                tangent = math.atan2(
                    amplitude * paper.height * 2.0 * math.pi * math.cos(2.0 * math.pi * t),
                    paper.width - 2 * p.margin,
                )

            mask = glyph.mask
            if rotate:
                # The rasterised glyph is already upright in image coordinates,
                # so turning it by the tangent angle keeps its top facing away
                # from the curve. No extra quarter-turn is needed.
                mask = rotate_mask(mask, math.degrees(tangent))
            # Centre the glyph on the curve point, then keep it on the sheet.
            x = int(round(px)) - mask.shape[1] // 2
            y = int(round(py)) - mask.shape[0] // 2
            x = min(max(x, p.margin), max(paper.width - p.margin - mask.shape[1], p.margin))
            y = min(max(y, p.margin), max(paper.height - p.margin - mask.shape[0], p.margin))
            stamp(canvas, mask, x, y, gain=1.0)

    # Every copy is accumulated into one mask, then printed once, so overlapping
    # letters darken exactly as they would on a real press.
    paper.ink(canvas, density=p.ink, colour=p.colour)
    return _finish("swarm", text, p, paper)


# --------------------------------------------------------------------------- #
# stack - a column of lines, each fainter than the one above it
# --------------------------------------------------------------------------- #
def stack(
    text: str,
    params: Optional[MachineParams] = None,
    width: int = 900,
    height: int = 620,
    leading: float = 1.35,
    fade: float = 0.75,
    align: str = "centre",
) -> Frame:
    """Print a column of lines, each fainter than the one above it.

    Each line is set at its own size and density; the first line carries the
    full ink and the last carries almost none.

    The spacing comes from ``Font.line_height``, which is derived from the
    font's real ascent and descent, rather than from a guessed pixel step. This
    machine does *not* use ``Font.render_block``: it needs a different ink
    density per line, and ``render_block`` stamps every line into a single mask,
    which would force them all to the same density.

    ``text`` may contain newlines. Lines that do not fit the sheet width are
    shrunk individually, so one long line does not drag the whole column down.
    """
    p = params or MachineParams()
    paper = p.paper(width, height)

    lines = [line for line in text.split("\n")]
    lines = [line for line in lines if line.strip()] or [""]
    inner_w = width - 2 * p.margin

    # Shrink every line to fit, keeping each line's own size as large as it can be.
    rasters = []
    for line in lines:
        font, tracking = _fit(line, p.font_for(), inner_w, p.tracking)
        rasters.append(font.render(line, tracking=tracking))

    step = p.font_for().line_height * float(leading)
    tallest = max([r.height for r in rasters] + [1])
    pad = p.margin

    # Place the column vertically centred, then print each line at its own density.
    total_h = int(math.ceil(step * (len(rasters) - 1))) + tallest
    top = max(pad, (height - total_h) // 2)

    for index, raster in enumerate(rasters):
        t = index / max(len(rasters) - 1, 1)
        density = p.ink * float(1.0 - fade * t)
        if align == "centre":
            x = pad + max(0, (inner_w - raster.width) // 2)
        elif align == "right":
            x = pad + max(0, inner_w - raster.width)
        else:
            x = pad
        y = int(round(top + index * step))
        mask = _place(paper, raster.mask, x, y)
        paper.ink(mask, density=max(density, 0.02), colour=p.colour)

    return _finish("stack", text, p, paper)



# --------------------------------------------------------------------------- #
# specimen - the engine, printed as its own proof sheet
# --------------------------------------------------------------------------- #
def _rect_outline(width: int, height: int, inset: int, thickness: int = 1) -> np.ndarray:
    """A hairline rectangle, used as a tile border."""
    mask = np.zeros((height, width), dtype=np.float32)
    x0, y0 = inset, inset
    x1, y1 = width - inset, height - inset
    mask[y0 : y0 + thickness, x0:x1] = 1.0
    mask[y1 - thickness : y1, x0:x1] = 1.0
    mask[y0:y1, x0 : x0 + thickness] = 1.0
    mask[y0:y1, x1 - thickness : x1] = 1.0
    return mask


def specimen(
    text: str,
    params: Optional[MachineParams] = None,
    width: int = 1000,
    height: int = 640,
    columns: int = 3,
    caption: float = 0.22,
) -> Frame:
    """Print the same word under every marking operation the sheet supports.

    This is the machine that explains the library. Each tile applies one
    operation - nothing, one coat of ink, a second strike, abrasion, bleed, or
    coloured ink - and is captioned with the name of that operation. The point
    is that ``ink`` and ``strike`` are different marks, and only one of them
    compounds.

    The sheet is always three-channel, because one tile demonstrates coloured
    ink; the other tiles simply print black onto it.
    """
    p = params or MachineParams()
    paper = Paper(
        width=width,
        height=height,
        tone=p.tone,
        fiber=p.fiber,
        seed=p.seed,
        colour=True,
    )

    rows = max(1, (len(TREATMENTS) + columns - 1) // columns)
    gutter = max(12, int(p.margin * 0.4))
    cell_w = (width - 2 * p.margin - gutter * (columns - 1)) // columns
    cell_h = (height - 2 * p.margin - gutter * (rows - 1)) // rows

    label_font = p.font_for(max(p.size * caption, 8.0))
    word_font = p.font_for(p.size * 0.62)
    word_font, _tracking = _fit(text, word_font, cell_w - 2 * gutter, p.tracking)

    for index, (name, apply) in enumerate(TREATMENTS):
        column, row = index % columns, index // columns
        x0 = p.margin + column * (cell_w + gutter)
        y0 = p.margin + row * (cell_h + gutter)

        # the tile border, faintly
        border = _rect_outline(cell_w, cell_h, 0, 1)
        paper.ink(_place(paper, border, x0, y0), density=p.ink * 0.25, colour=p.colour)

        # the word, treated
        raster = word_font.render(text)
        if raster.mask.size:
            tx = x0 + max(gutter, (cell_w - raster.width) // 2)
            ty = y0 + max(gutter, (cell_h - raster.height) // 2) - cell_h * 0.08
            mask = _place(paper, raster.mask, tx, ty)
            apply(paper, mask, p, word_font, cell_w, cell_h)

        # the caption
        label = label_font.render(name)
        if label.mask.size:
            lx = x0 + max(6, (cell_w - label.width) // 2)
            ly = y0 + cell_h - label.height - int(cell_h * 0.12)
            paper.ink(_place(paper, label.mask, lx, ly), density=p.ink * 0.7, colour=p.colour)

    paper.vignette(0.06)
    return _finish("specimen", text, p, paper)


def _treat_nothing(paper: Paper, mask: np.ndarray, p: MachineParams, font: Font, w: int, h: int) -> None:
    """Leave the tile blank: this is what paper looks like before it is marked."""
    return None


def _treat_ink(paper: Paper, mask: np.ndarray, p: MachineParams, font: Font, w: int, h: int) -> None:
    """One coat of ink."""
    paper.ink(mask, density=p.ink, colour=p.colour)


def _treat_strike(paper: Paper, mask: np.ndarray, p: MachineParams, font: Font, w: int, h: int) -> None:
    """Ink, then a second strike over the same letters: the mark compounds."""
    paper.ink(mask, density=p.ink * 0.7, colour=p.colour)
    paper.strike(mask, density=p.ink * 0.7)


def _treat_bleach(paper: Paper, mask: np.ndarray, p: MachineParams, font: Font, w: int, h: int) -> None:
    """Ink, then abrasion: part of the mark is taken back."""
    paper.ink(mask, density=p.ink, colour=p.colour)
    rng = np.random.default_rng((p.seed + 17) & 0xFFFFFFFF)
    loss = noise_field(rng, mask.shape, sigma=2.0)
    paper.bleach(np.clip(loss - 0.35, 0.0, 1.0) * 1.6, amount=1.0)


def _treat_bleed(paper: Paper, mask: np.ndarray, p: MachineParams, font: Font, w: int, h: int) -> None:
    """Ink left to spread in the fibre."""
    paper.ink(mask, density=p.ink, colour=p.colour)
    paper.blur(1.6)


def _treat_colour(paper: Paper, mask: np.ndarray, p: MachineParams, font: Font, w: int, h: int) -> None:
    """Coloured ink: the surface moves toward the colour, not toward black."""
    ink_colour = p.colour if p.colour is not None else (0.12, 0.22, 0.62)
    paper.ink(mask, density=p.ink, colour=ink_colour)
    paper.strike(mask, density=p.ink * 0.35)


#: name -> function(paper, mask, params, font, cell_w, cell_h)
TREATMENTS = [
    ("paper", _treat_nothing),
    ("ink", _treat_ink),
    ("ink + strike", _treat_strike),
    ("ink + bleach", _treat_bleach),
    ("ink + bleed", _treat_bleed),
    ("colour", _treat_colour),
]



# --------------------------------------------------------------------------- #
# registry
# --------------------------------------------------------------------------- #
#: name -> (function, one-line description)
MACHINES: Dict[str, Tuple[Callable[..., Frame], str]] = {
    "press": (press, "set text carefully and print it once"),
    "rain": (rain, "letters let go of the baseline and fall"),
    "water": (water, "text above a waterline, with its reflection below"),
    "decay": (decay, "text printed, then partly abraded away"),
    "swarm": (swarm, "letters placed along a curve, facing its tangent"),
    "stack": (stack, "a column of lines, each fainter than the one above it"),
    "specimen": (specimen, "the same word under every marking operation"),
}


def machine_names() -> List[str]:
    return sorted(MACHINES)


def run(name: str, text: str, params: Optional[MachineParams] = None, **kwargs) -> Frame:
    """Run a machine by name. Raises ``KeyError`` for an unknown name."""
    if name not in MACHINES:
        raise KeyError(f"unknown machine {name!r}; try one of {', '.join(machine_names())}")
    function, _summary = MACHINES[name]
    return function(text, params=params, **kwargs)
