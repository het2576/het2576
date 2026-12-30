"""A stage for lit 2D pixel scenes.

Surfaces have a colour, lamps and signs give off light, and the finished
picture is dithered down to one small palette, shared with the rest of the
page. One array cell is one art pixel.

Whatever is drawn with a glow keeps exactly the colour it was given; KEEP is
a glow too weak to light anything, for things that only need that.
"""
from __future__ import annotations

from functools import lru_cache

import numpy as np

from engine import BAYER
from lettering import text_mask

COLOURS = """070c15 0b1320 101b2c 151b23 16263c 1d3550 27486a 34607f 4b7d95 78a3ac a9c7c3
1a2333 2f3e57 4c617e 768dab aebfd3 e3ebf4 8f7f70 c0ad97 e4d6bf f7efdf fffdf7
4a1c0f 7c3015 b84f1f e87e35 ffb161 ffe1ab 24140d 3d2419 623b28 8c5938 b67f51 ddb07d
10251f 16352c 275646 418265 74b086 c0dfa6 3a1210 5b1c19 97322a d05646 f0967c
f6f8fa eef3f8 d6e3ef c0d4e6 8a4a1a cc7a26 f7a93d ffd074 fff0bd 123440 1f5a68 3f8f98 7fc4c0 c9ece2
2a1e1d 372723 463129 573d33 222d42 293751 34455f 3f526f 546a8b 667fa7 8ea7c4 a8b6c3 8f5f49 a8735a c78a67""".split()


def rgb(h) -> np.ndarray:
    if not isinstance(h, str):
        return np.asarray(h, float)
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255


def mix(a, b, t):
    return rgb(a) * (1 - t) + rgb(b) * t


PRGB = np.array([rgb(h) for h in COLOURS])
KEEP = 1e-4


@lru_cache(maxsize=None)
def letters(s: str):
    """Mask of a word, and how many rows of it are above the baseline."""
    m = text_mask(s)
    ys, xs = np.nonzero(m)
    return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 10 - ys.min()


def width(s: str) -> int:
    return letters(s)[0].shape[1]


def oklab(c):
    """Colours in a space where distance matches what the eye sees."""
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    m = np.cbrt(c @ np.array([[.4122214708, .2119034982, .0883024619], [.5363325363, .6806995451, .2817188376],
                              [.0514459929, .1073969566, .6299787005]]))
    return m @ np.array([[.2104542553, 1.9779984951, .0259040371], [.793617785, -2.428592205, .7827717662],
                         [-.0040720468, .4505937099, -.808675766]])


def to_palette(img: np.ndarray, band=.55) -> np.ndarray:
    """RGB picture (0..1) to palette indices, dithering between two close
    colours wherever the wanted one is not in the palette."""
    H, W, _ = img.shape
    key = np.round(np.clip(img, 0, 1) * 85).astype(np.int32)
    u, inv = np.unique(key.reshape(-1, 3), axis=0, return_inverse=True)
    inv = inv.ravel()
    lab, P = oklab(u / 85), oklab(PRGB)
    i, j = np.triu_indices(len(P), 1)
    d = P[j] - P[i]
    dd = (d ** 2).sum(1)
    ok = dd < .16 ** 2
    i, j, d, dd = i[ok], j[ok], d[ok], dd[ok]
    bi, bj, bt = np.zeros(len(u), int), np.zeros(len(u), int), np.zeros(len(u))
    for s in range(0, len(u), 2000):
        q = lab[s:s + 2000, None, :] - P[i][None]
        t = np.clip((q * d[None]).sum(-1) / dd[None], 0, 1)
        e = ((q - t[..., None] * d[None]) ** 2).sum(-1) + .108 * dd[None] * t * (1 - t)
        k = e.argmin(1)
        bi[s:s + 2000], bj[s:s + 2000], bt[s:s + 2000] = i[k], j[k], t[np.arange(len(k)), k]
    t = np.clip((bt - .5) / band + .5, 0, 1)[inv].reshape(H, W)
    ys, xs = np.mgrid[0:H, 0:W]
    return np.where(t > BAYER[ys % 4, xs % 4], bj[inv].reshape(H, W), bi[inv].reshape(H, W))


def blur(a, s):
    r = int(3 * s) + 1
    k = np.exp(-.5 * (np.arange(-r, r + 1) / s) ** 2)
    k /= k.sum()
    p = np.pad(a, ((r, r), (0, 0), (0, 0)))
    a = sum(w * p[n:n + a.shape[0]] for n, w in enumerate(k))
    p = np.pad(a, ((0, 0), (r, r), (0, 0)))
    return sum(w * p[:, n:n + a.shape[1]] for n, w in enumerate(k))


class Stage:
    def __init__(self, w: int, h: int):
        self.w, self.h = w, h
        self.alb = np.zeros((h, w, 3))         # colour of each surface
        self.emi = np.zeros((h, w, 3))         # light it gives off, seen as it is
        self.lamp = np.zeros((h, w, 3))        # light from sources that are not seen
        self.air = np.ones((h, w), bool)       # sky: lamps do not light it
        self.rng = np.random.RandomState(7)

    def clip(self, x, y, w, h):
        x0, y0, x1, y1 = max(int(x), 0), max(int(y), 0), min(int(x + w), self.w), min(int(y + h), self.h)
        return slice(y0, max(y0, y1)), slice(x0, max(x0, x1))

    def rect(self, x, y, w, h, col, glow=0.0):
        s, c = self.clip(x, y, w, h), rgb(col)
        self.alb[s], self.air[s], self.emi[s] = c, False, c * glow
        return s

    def mask(self, m, x, y, col, glow=0.0):
        x, y, c = int(round(x)), int(round(y)), rgb(col)
        H, W = m.shape
        y0, x0, y1, x1 = max(y, 0), max(x, 0), min(y + H, self.h), min(x + W, self.w)
        if y0 >= y1 or x0 >= x1:
            return
        mm = m[y0 - y:y1 - y, x0 - x:x1 - x]
        self.alb[y0:y1, x0:x1][mm], self.emi[y0:y1, x0:x1][mm], self.air[y0:y1, x0:x1][mm] = c, c * glow, False

    def dots(self, pts, col, glow=0.0):
        for x, y in pts:
            self.rect(x, y, 1, 1, col, glow)

    def shade(self, x, y, w, h, k):
        """Darken (k < 1) or lighten what is already there."""
        s = self.clip(x, y, w, h)
        self.alb[s] = np.clip(self.alb[s] * k, 0, 1)

    def bitmap(self, rows, x, y, key):
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch in key:
                    self.rect(x + c, y + r, 1, 1, key[ch], KEEP)

    def word(self, s, x, y, col, glow=0.0):
        """Write s with its left edge at x and its baseline at y."""
        m, up = letters(s)
        self.mask(m, x, y - up, col, glow)

    def light(self, amb, gain=1.0, haze=.12) -> np.ndarray:
        """Let everything that shines light up its surroundings."""
        src = self.emi + self.lamp
        L = .55 * blur(src, 2.2) + 1.1 * blur(src, 6) + 1.5 * blur(src, 15) + .9 * blur(src, 34)
        out = np.where(self.air[..., None], self.alb + haze * L, self.alb * (amb + gain * L))
        shines = self.emi.max(-1, keepdims=True) > 0           # what shines keeps exactly its own colour
        return np.clip(np.where(shines, self.alb, out), 0, 1)
