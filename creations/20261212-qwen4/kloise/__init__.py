"""kloise — a small printing engine that treats language as material.

Two layers:

* :mod:`kloise.paper` — a sheet of paper as a float surface, with translucent
  ink operations. The physical layer, and the reason this library exists.
* :mod:`kloise.press` — glyph rasterisation, advances, kerning, tracking,
  supersampling. Typography as measurable geometry.

On top of those, :mod:`kloise.machines` are small deterministic generators that
turn text into images, and :mod:`kloise.cli` exposes all of it.

Nothing here is stochastic unless you give it a seed.
"""

from .paper import BLACK, WHITE, Paper, load_surface, save_surface

__version__ = "0.1.0"
__all__ = ["BLACK", "WHITE", "Paper", "load_surface", "save_surface", "__version__"]
