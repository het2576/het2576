"""Writes pixel art and text to small standalone SVGs.

Small art becomes rows of vector strokes and text becomes vector outlines, so
they stay sharp at any size. Whole scenes are embedded as PNGs, enlarged so
that they stay sharp too. Nothing has to be downloaded by whoever views the
profile.
"""
from __future__ import annotations

import base64
import io
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import uharfbuzz as hb
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from PIL import Image

FONT_DIR = Path(__file__).parent / "fonts"
FONTS = {"pixel": "GeistPixel-Square.woff2", "sans": "Geist-Regular.woff2", "medium": "Geist-Medium.woff2"}

U = 2                      # one art pixel = 2 CSS pixels
PX = U / 0.038             # Geist Pixel at this size sits exactly on the art grid


class Face:
    def __init__(self, key: str):
        tt = TTFont(FONT_DIR / FONTS[key])
        tt.flavor = None
        buf = io.BytesIO()
        tt.save(buf)
        self.upem = tt["head"].unitsPerEm
        self.glyphs, self.order = tt.getGlyphSet(), tt.getGlyphOrder()
        self.hb = hb.Font(hb.Face(buf.getvalue()))

    def shape(self, text: str):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True})
        return list(zip(buf.glyph_infos, buf.glyph_positions))

    @lru_cache(maxsize=None)
    def path(self, gid: int) -> str:
        pen = SVGPathPen(self.glyphs)
        self.glyphs[self.order[gid]].draw(pen)
        return pen.getCommands()


@lru_cache(maxsize=None)
def face(key: str) -> Face:
    return Face(key)


def measure(text: str, size: float, font: str = "sans") -> float:
    f = face(font)
    return sum(p.x_advance for _, p in f.shape(text)) * size / f.upem


def num(n: float) -> str:
    s = f"{n:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _lum(h: str) -> float:
    r, g, b = (int(h[k:k + 2], 16) for k in (1, 3, 5))
    return .3 * r + .59 * g + .11 * b


def strokes(m: np.ndarray) -> str:
    """Boolean mask -> path of horizontal one-pixel strokes."""
    out, px, py = [], 0, 0
    for y in range(m.shape[0]):
        row = np.concatenate([[0], m[y].astype(np.int8), [0]])
        d = np.diff(row)
        for a, b in zip(np.nonzero(d == 1)[0].tolist(), np.nonzero(d == -1)[0].tolist()):
            if not out:
                out.append(f"M{a} {y}.5h{b - a}")
            else:
                dx, dy = a - px, y - py
                out.append(f"m{dx} {dy}h{b - a}" if dy >= 0 else f"m{dx}{dy}h{b - a}")
            px, py = b, y
    return "".join(out)


def art_body(a: np.ndarray, palette: list[str]) -> str:
    """Indexed art as stroke layers. The whole silhouette goes down first in a
    dark tone, then each material's shades from dark to light, every shade
    also covering the lighter ones above it. That way no hairline gaps can
    show between neighbouring pixels at any zoom."""
    from engine import RAMPS
    used = [int(i) for i in np.unique(a) if i >= 0]
    if not used:
        return ""
    group: dict[int, int] = {}
    for g, r in enumerate(RAMPS):
        for i in r:
            group.setdefault(i, g)
    by: dict[int, list[int]] = {}
    for i in used:
        by.setdefault(group.get(i, -1 - i), []).append(i)
    out = []
    if len(by) > 1:
        dark = min(used, key=lambda i: _lum(palette[i]))
        out.append(f'<path stroke="{palette[dark]}" d="{strokes(a >= 0)}"/>')
    for cols in by.values():
        cols.sort(key=lambda i: _lum(palette[i]))
        for j, i in enumerate(cols):
            out.append(f'<path stroke="{palette[i]}" d="{strokes(np.isin(a, cols[j:]))}"/>')
    return "".join(out)


def png(a: np.ndarray, colours: list[str], zoom: int) -> str:
    """Indexed art (-1 is transparent) as a data URI."""
    used = [int(i) for i in np.unique(a) if i >= 0]
    small = np.full(a.shape, len(used), np.uint8)
    for k, i in enumerate(used):
        small[a == i] = k
    im = Image.fromarray(np.repeat(np.repeat(small, zoom, 0), zoom, 1), "P")
    im.putpalette([int(colours[i].lstrip("#")[k:k + 2], 16) for i in used for k in (0, 2, 4)] + [0, 0, 0])
    out = io.BytesIO()
    im.save(out, "PNG", optimize=True, **({"transparency": len(used)} if (a < 0).any() else {}))
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


class Svg:
    def __init__(self, w: float, h: float, title: str, fluid: bool = False):
        """A fluid picture has no size of its own: it fills the column."""
        self.w, self.h, self.title, self.fluid = w, h, title, fluid
        self.defs: dict[str, str] = {}
        self.style: list[str] = []
        self.parts: list[str] = []

    def add(self, s: str) -> None:
        self.parts.append(s)

    def art(self, a: np.ndarray, palette: list[str], x: float = 0, y: float = 0, u: float = U, cls: str = "",
            extra: str = "") -> None:
        c = f' class="{cls}"' if cls else ""
        self.add(f'<g transform="translate({num(x)} {num(y)}) scale({num(u)})"><g{c}{extra}>{art_body(a, palette)}</g></g>')

    def scene(self, a: np.ndarray, colours: list[str], x: float = 0, y: float = 0, cls: str = "", zoom: int = 4) -> None:
        c = f' class="{cls}"' if cls else ""
        self.add(f'<image{c} x="{num(x)}" y="{num(y)}" width="{a.shape[1] * U}" height="{a.shape[0] * U}" '
                 f'style="image-rendering:pixelated" href="{png(a, colours, zoom)}"/>')

    def text(self, s: str, x: float, y: float, size: float, color: str, font: str = "sans", anchor: str = "start") -> float:
        f = face(font)
        run = f.shape(s)
        k = size / f.upem
        width = sum(p.x_advance for _, p in run) * k
        x -= width if anchor == "end" else width / 2 if anchor == "middle" else 0
        if font == "pixel":
            x, y = round(x / U) * U, round(y / U) * U
        uses, pen = [], 0
        for info, pos in run:
            d = f.path(info.codepoint)
            if d:
                ref = f"{font[0]}{info.codepoint}"
                self.defs.setdefault(ref, f'<path id="{ref}" d="{d}"/>')
                uses.append(f'<use href="#{ref}"' + (f' x="{pen + pos.x_offset}"' if pen + pos.x_offset else "") + "/>")
            pen += pos.x_advance
        ks = f"{k:.6f}".rstrip("0")
        self.add(f'<g fill="{color}" stroke="none" transform="translate({num(x)} {num(y)}) scale({ks} -{ks})">{"".join(uses)}</g>')
        return width

    def render(self) -> str:
        t = escape(self.title, {'"': "&quot;"})
        style = f"<style>{''.join(self.style)}</style>" if self.style else ""
        defs = f"<defs>{''.join(self.defs.values())}</defs>" if self.defs else ""
        size = "" if self.fluid else f'width="{num(self.w)}" height="{num(self.h)}" '
        return (f'<svg xmlns="http://www.w3.org/2000/svg" {size}'
                f'viewBox="0 0 {num(self.w)} {num(self.h)}" role="img" aria-label="{t}" fill="none">'
                f'<title>{escape(self.title)}</title>{style}{defs}{"".join(self.parts)}</svg>\n')

    def save(self, path: Path) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(self.render(), encoding="utf-8")
        return path
