"""Pixel lettering: one font pixel per art pixel."""
from __future__ import annotations

import io
from functools import lru_cache
from pathlib import Path

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

FONT_DIR = Path(__file__).resolve().parent.parent / "scripts" / "fonts"
SIZE, ADV = 11, 7          # Departure Mono: at this size one font pixel is one art pixel


@lru_cache(maxsize=None)
def _font():
    tt = TTFont(FONT_DIR / "DepartureMono-400.woff2")
    tt.flavor = None
    buf = io.BytesIO()
    tt.save(buf)
    buf.seek(0)
    return ImageFont.truetype(buf, SIZE)


def text_mask(s: str) -> np.ndarray:
    """Boolean mask, 14 rows tall, baseline on row 10."""
    f = _font()
    w = int(np.ceil(f.getlength(s))) + 2
    im = Image.new("1", (w, 14), 0)
    d = ImageDraw.Draw(im)
    d.fontmode = "1"
    d.text((0, 10), s, font=f, fill=1, anchor="ls")
    return np.array(im, bool)


def stamp(a: np.ndarray, s: str, x: int, baseline: int, color: int) -> int:
    """Write s into indexed art a. Returns the x after the text."""
    m = text_mask(s)
    y0 = baseline - 10
    for yy, xx in zip(*np.nonzero(m)):
        Y, X = y0 + yy, x + xx
        if 0 <= Y < a.shape[0] and 0 <= X < a.shape[1]:
            a[Y, X] = color
    return x + ADV * len(s)
