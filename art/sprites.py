"""Small sprites used next to the README's own text."""
from __future__ import annotations

import numpy as np

from desk import GREEN, INK, LIGHT, ORANGE, PAPER, RED, SLATE, WOOD
from engine import *  # noqa: F401,F403
from engine import _c, for_light

GOLDEN = ramp("#8a4a1a", "#cc7a26", "#f7a93d", "#ffd074", "#fff0bd")
LIT = (-0.45, 0.72, 0.62)


SCALE = 1.0


def sprite(sc, w, h, target=(0, 0, 0), scale=1.0, **kw):
    k = SCALE
    a = render(sc, int(np.ceil(w * k)) + 2, int(np.ceil(h * k)) + 2, scale * k, target=target, ss=5, band=.5, **kw).idx
    return crop(a)[0]


def at(scale, fn):
    """Render a sprite function at another scale."""
    global SCALE
    old, SCALE = SCALE, scale
    try:
        return fn()
    finally:
        SCALE = old


def cap():
    sc = Scene(light=LIT, elev=26)
    sc.add("skull", lambda p: cyl(p, (0, 3.2, 0), 6.8, 3.6, 1.2), SLATE, amb=.14, dif=.62, ao=.2)
    sc.add("board", lambda p: rbox(rot(p, "y", 40), (0, 7.8, 0), (9.2, .8, 9.2), .4), SLATE,
           tex=lambda p, n, v: (np.where(n[..., 1] > .8, .583, v * .8), np.full(len(p), -1)), amb=.22, dif=.62, edge_hi=1, ao=0)
    sc.add("tassel", lambda p: np.minimum(np.minimum(capsule(p, (0, 9, 0), (9.6, 8.6, 5.2), .75),
                                                     capsule(p, (9.6, 8.6, 5.2), (10, 2.5, 5.6), .75)),
                                          cone(p, (10, 3, 5.6), (10, -1.5, 5.6), 1.0, 1.7)), ORANGE, amb=.45, dif=.55, ao=0)
    return sprite(sc, 28, 20, (0, 4.6, 0))


def badge():
    sc = Scene(light=LIT, elev=0)
    R = lambda p: rot(p, "y", -18)

    def tex(p, n, v):
        q = R(p)
        x, y = q[..., 0], q[..., 1]
        f = q[..., 2] > .3
        flat = np.full(len(x), -1)
        flat = np.where(f & (box2(x, y, 0, 6.6, 8, 2.2) < 0), _c("#e87e35"), flat)
        pic = box2(x, y, -2.4, -.4, 3.0, 3.4)
        flat = np.where(f & (pic < 0), _c("#aebfd3"), flat)
        flat = np.where(f & (np.minimum(circ2(x, y, -2.4, .6, 1.4), box2(x, y, -2.4, -2.9, 2.2, 1.2)) < 0), _c("#4c617e"), flat)
        for yy, w in ((1.6, 2.0), (-.8, 2.0), (-3.0, 1.4), (-6.0, 5.4)):
            flat = np.where(f & (box2(x, y, (3.4 if yy > -5 else 0), yy, w, .55) < 0), _c("#8f7f70"), flat)
        return v, flat
    sc.add("card", lambda p: rbox(R(p), (0, -.5, 0), (7.6, 9.3, .9), .6), PAPER, tex=tex, amb=.30, dif=.66, edge_hi=1, ao=0)
    sc.add("clip", lambda p: rbox(R(p), (0, 10.0, .4), (1.6, 1.6, .9), .4), SLATE, amb=.35, dif=.6, ao=0)
    sc.add("cord", lambda p: np.minimum(capsule(R(p), (0, 11, 0), (-5, 19, 0), .95), capsule(R(p), (0, 11, 0), (5, 19, 0), .95)),
           ORANGE, amb=.34, dif=.6, ao=0)
    return sprite(sc, 22, 28, (0, 3.6, 0))


def bothead():
    import desk
    sc = Scene(light=(-0.45, 0.72, 0.68), elev=0)
    desk.bot(sc, yaw=0)
    return sprite(sc, 32, 28, (desk.RX, 51, 0), .60, only=("skull", "ears", "face", "mast", "tip"))


def cube():
    sc = Scene(light=LIT, elev=26)
    R = lambda p: rot(p, "y", -36)

    def tex(p, n, v):
        q, m = R(p), rot(n, "y", -36)
        flat = np.full(len(q), -1)
        x, y = q[..., 0], q[..., 1]
        f, s = m[..., 2] > .8, m[..., 0] > .8
        v = np.where(f, .70, np.where(s, .34, v))
        # one bold chevron on the front
        b = np.minimum(seg2(x, y, -2.6, 4.4, 2.4, 0, 1.35), seg2(x, y, 2.4, 0, -2.6, -4.4, 1.35))
        flat = np.where(f & (b < 0), _c("#fffdf7"), flat)
        return v, flat
    sc.add("cube", lambda p: rbox(R(p), (0, 0, 0), (8, 8, 8), 1.3), ORANGE, tex=tex, amb=.2, dif=.8, edge_hi=1, ao=0)
    return sprite(sc, 26, 26)


def window():
    sc = Scene(light=LIT, elev=0)
    R = lambda p: rot(p, "y", -20)

    def tex(p, n, v):
        q = R(p)
        x, y = q[..., 0], q[..., 1]
        f = q[..., 2] > .4
        flat = np.full(len(x), -1)
        flat = np.where(f & (y > 5.6), _c("#4c617e"), flat)
        for k, col in ((-9.2, "#d05646"), (-5.9, "#ffb161"), (-2.6, "#74b086")):
            flat = np.where(f & (np.abs(x - k) < .95) & (np.abs(y - 7.4) < .85), _c(col), flat)
        flat = np.where(f & (box2(x, y, -5.2, -.2, 4.6, 3.6) < 0), _c("#e87e35"), flat)
        flat = np.where(f & (box2(x, y, -5.2, -1.8, 4.6, 2.0) < 0) & (y < x * .55 + 1.2), _c("#b84f1f"), flat)
        for yy, w in ((2.4, 3.6), (0, 3.6), (-2.4, 2.4), (-6.2, 9.0)):
            flat = np.where(f & (box2(x, y, (5.2 if yy > -5 else 0), yy, w, .6) < 0), _c("#c0ad97"), flat)
        return np.where(f, .70, v), flat
    sc.add("win", lambda p: rbox(R(p), (0, 0, 0), (12, 9.6, 1.3), .9), PAPER, tex=tex, amb=.3, dif=.66, edge_hi=1, ao=0)
    return sprite(sc, 28, 24)


def server():
    sc = Scene(light=LIT, elev=20)
    R = lambda p: rot(p, "y", -30)
    for i in range(3):
        y0 = 6.8 - i * 6.6

        def tex(p, n, v, y0=y0, i=i):
            q, m = R(p), rot(n, "y", -30)
            x, y = q[..., 0], q[..., 1] - y0
            f = m[..., 2] > .8
            flat = np.full(len(x), -1)
            for k, col in ((-6.8, "#74b086"), (-3.4, "#ffb161" if i == 1 else "#74b086")):
                flat = np.where(f & (np.abs(x - k) < .95) & (np.abs(y) < .8), _c(col), flat)
            flat = np.where(f & (x > 1.0) & (x < 7.4) & (np.abs(y) < .75), _c("#1a2333"), flat)
            return np.where(f, .417, v), flat
        sc.add(f"u{i}", lambda p, y0=y0: rbox(R(p), (0, y0, 0), (9, 2.9, 7.5), .9), SLATE, tex=tex, amb=.2, dif=.72,
               edge_hi=1, ao=.25)
    return sprite(sc, 28, 28, (0, .3, 0))


def database():
    sc = Scene(light=LIT, elev=24)
    for i in range(3):
        y0 = 6.4 - i * 6.2
        sc.add(f"d{i}", lambda p, y0=y0: cyl(p, (0, y0, 0), 9.4, 2.75, 1.0), GREEN, amb=.18, dif=.78, spec=.12, edge_hi=1,
               ao=.3)
    return sprite(sc, 24, 27, (0, 0, 0))


def toolbox():
    sc = Scene(light=LIT, elev=20)
    R = lambda p: rot(p, "y", -28)

    def tex(p, n, v):
        q, m = R(p), rot(n, "y", -28)
        x, y = q[..., 0], q[..., 1]
        f = m[..., 2] > .8
        v = np.where(f, .56, v)
        v = np.where((np.abs(y - 1.6) < .55), v - .3, v)
        flat = np.where(f & (np.abs(np.abs(x) - 5.6) < 1.5) & (np.abs(y - 1.2) < 1.7), _c("#f7efdf"), -1)
        return v, flat
    sc.add("box", lambda p: rbox(R(p), (0, -1, 0), (11, 5.8, 6), 1.2), RED, tex=tex, amb=.2, dif=.75, edge_hi=1, ao=.15)
    sc.add("handle", lambda p: np.minimum(np.minimum(capsule(R(p), (-5, 4, 0), (-5, 9, 0), 1.05), capsule(R(p), (5, 4, 0), (5, 9, 0), 1.05)),
                                          capsule(R(p), (-5, 9, 0), (5, 9, 0), 1.35)), SLATE, amb=.3, dif=.66, edge_hi=1, ao=0)
    return sprite(sc, 28, 24, (0, 1.0, 0))


def calendar():
    sc = Scene(light=LIT, elev=0)
    R = lambda p: rot(p, "y", -22)

    def tex(p, n, v):
        q = R(p)
        x, y = q[..., 0], q[..., 1]
        f = q[..., 2] > 1
        flat = np.where(f & (y > 4.6), _c("#d05646"), -1)
        for r in range(3):
            for c in range(4):
                cx, cy = -6 + c * 4, 1.6 - r * 3.7
                on = (r * 4 + c) in (1, 2, 5, 6, 7, 10)
                flat = np.where(f & (np.abs(x - cx) < 1.25) & (np.abs(y - cy) < 1.15), _c("#e87e35" if on else "#c0ad97"), flat)
        return np.where(f, .70, v), flat
    sc.add("cal", lambda p: rbox(R(p), (0, -.4, 0), (9.6, 9, 2.0), 1.0), PAPER, tex=tex, amb=.3, dif=.64, edge_hi=1, ao=0)
    sc.add("rings", lambda p: np.minimum(capsule(R(p), (-4.6, 7, 0), (-4.6, 10.6, 0), .95), capsule(R(p), (4.6, 7, 0), (4.6, 10.6, 0), .95)),
           SLATE, amb=.4, dif=.55, ao=0)
    return sprite(sc, 26, 25, (0, .6, 0))


def merge():
    sc = Scene(light=LIT, elev=10)
    sc.add("lines", lambda p: np.minimum(np.minimum(capsule(p, (-6, -8, 0), (-6, 8, 0), 1.35), capsule(p, (6.5, 3, 0), (3.0, -1.2, 0), 1.35)),
                                         capsule(p, (3.0, -1.2, 0), (-5.6, -3.4, 0), 1.35)), SLATE, amb=.34, dif=.6, ao=0)
    sc.add("a", lambda p: np.minimum(sphere(p, (-6, 8, 1), 4.1), sphere(p, (-6, -8, 1), 4.1)), GREEN, amb=.22, dif=.76, spec=.3,
           edge_hi=0, ao=0)
    sc.add("b", lambda p: sphere(p, (7, 5.2, 1), 4.1), ORANGE, amb=.24, dif=.74, spec=.3, ao=0)
    return sprite(sc, 26, 27)


def star():
    sc = Scene(light=LIT, elev=8)

    def star2(x, y, R=10.8, r=5.0):
        a = np.arctan2(x, y)
        k = np.pi / 5
        a = np.abs((a + k) % (2 * k) - k)
        l = np.hypot(x, y)
        px, py = l * np.sin(a), l * np.cos(a)
        ax, ay, bx, by = 0.0, R, r * np.sin(k), r * np.cos(k)
        ex, ey = bx - ax, by - ay
        h = np.clip(((px - ax) * ex + (py - ay) * ey) / (ex * ex + ey * ey), 0, 1)
        d = np.hypot(px - ax - h * ex, py - ay - h * ey)
        return np.where(ex * (py - ay) - ey * (px - ax) > 0, d, -d)

    def f(p):
        q = rot(rot(p, "y", -16), "z", 6)
        d2 = star2(q[..., 0], q[..., 1]) * -1 * -1
        inside = np.clip(-d2, 0, 4)
        return np.maximum(d2, np.abs(q[..., 2]) - .8 - inside * .75) * .6
    sc.add("star", f, GOLDEN, amb=.24, dif=.80, spec=.25, edge_hi=0, ao=0)
    return sprite(sc, 25, 25, (0, -.5, 0))


def mail():
    sc = Scene(light=LIT, elev=10)
    R = lambda p: rot(rot(p, "y", -18), "z", -7)

    def tex(p, n, v):
        q = R(p)
        x, y = q[..., 0], q[..., 1]
        f = q[..., 2] > .4
        flap = np.minimum(seg2(x, y, -11, 7, 0, -1.4, .7), seg2(x, y, 11, 7, 0, -1.4, .7))
        flat = np.where(f & (flap < 0), _c("#c0ad97"), -1)
        flat = np.where(f & (np.hypot(x, y + .8) < 2.7), _c("#d05646"), flat)
        flat = np.where(f & (np.hypot(x + .8, y - .1) < .9), _c("#f0967c"), flat)
        return np.where(f, np.where(y > 7 - 8.4 * (1 - np.abs(x) / 11), .90, .70), v), flat
    sc.add("env", lambda p: rbox(R(p), (0, 0, 0), (11.6, 7.8, 1.0), .7), PAPER, tex=tex, amb=.32, dif=.64, edge_hi=1, ao=0)
    return sprite(sc, 28, 22)


def plug():
    sc = Scene(light=LIT, elev=12)
    R = lambda p: rot(p, "z", -38)
    sc.add("body", lambda p: np.minimum(rbox(R(p), (0, -1, 0), (6.4, 5.2, 4.6), 2.2), cyl(R(p), (0, 5.2, 0), 7.4, 1.5, .9)), ORANGE,
           amb=.24, dif=.76, spec=.15, edge_hi=1, ao=.15)
    sc.add("prongs", lambda p: np.minimum(rbox(R(p), (-3.1, 10, 0), (1.15, 4.2, 1.9), .5), rbox(R(p), (3.1, 10, 0), (1.15, 4.2, 1.9), .5)),
           SLATE, amb=.45, dif=.6, edge_hi=1, ao=0)
    sc.add("neck", lambda p: cone(R(p), (0, -6, 0), (0, -10, 0), 3.4, 2.0), SLATE, amb=.2, dif=.6, ao=.1)
    pts = [(0, -10, 0), (-1.5, -14, 0), (-6.5, -15.5, 0), (-9.5, -12, 0), (-13, -11, 0)]
    sc.add("cable", lambda p: np.min([capsule(R(p), a, b, 1.35) for a, b in zip(pts, pts[1:])], axis=0), SLATE, amb=.3, dif=.62, ao=0)
    return sprite(sc, 36, 34, (0, -1, 0))


def gamepad():
    import desk
    sc = desk.props(Scene(light=(-0.45, 0.72, 0.68), elev=9))
    return sprite(sc, 46, 24, (163, 11, 14), 1.0, only=("gamepad",))


# ---------------------------------------------------------------------------
# Link keys: keycaps with the label printed on them
# ---------------------------------------------------------------------------
KEY_H = 26
CUP = ["....s...s......",
       "...s...s.......",
       "....s...s......",
       "...............",
       ".kkkkkkkkkk....",
       "kwwwwwwwwwwkkk.",
       "kwwrrwrrwwek..k",
       "kwwrrrrrwwek..k",
       "kwwwrrrwwwek..k",
       "kwwwwrwwweekkk.",
       "kwwwwwwwweek...",
       ".kwwwwweeek....",
       "..kkkkkkkk....."]


def cup():
    """A small cup with a heart, to put on a key."""
    return bitmap(CUP, {"k": INK, "w": "#fffdf7", "e": "#e4d6bf", "r": "#d05646", "s": "#fffdf7"})


def _rr(w, h, x0, y0, x1, y1, r):
    """Mask of a rectangle with pixel-rounded corners (x1, y1 exclusive)."""
    ys, xs = np.mgrid[0:h, 0:w]
    m = (xs >= x0) & (xs < x1) & (ys >= y0) & (ys < y1)
    dx = np.maximum(np.maximum(x0 + r - xs - .5, xs + .5 - (x1 - r)), 0)
    dy = np.maximum(np.maximum(y0 + r - ys - .5, ys + .5 - (y1 - r)), 0)
    return m & (np.hypot(dx, dy) <= r)


def key(label, rp=SLATE, ink=LIGHT, width=None, icon=None):
    from lettering import ADV, text_mask
    front = 0 if icon is None else icon.shape[1] + 5
    tw = front + ADV * len(label)
    w = width or max(30, tw + 18)
    h = KEY_H
    ys, xs = np.mgrid[0:h, 0:w]
    out = blank(h, w)
    th = bayer(h, w)
    n = len(rp)
    lo, mid = (0, 2) if n == 6 else (0, 2)
    body = _rr(w, h, 0, 1, w, h, 4)
    top = _rr(w, h, 2, 0, w - 2, h - 6, 3.4)
    # skirt: darker towards the bottom and the right
    v = .34 - .16 * (ys / h) - .10 * (xs / w)
    out[body] = np.array(rp)[quantise(v, n, th, .5)][body]
    # cap: lit from the upper left, slightly dished
    v = (mid + .5) / n + .13 * (1 - (xs / w) * .9 - (ys / (h - 6)) * 1.1)
    out[top] = np.array(rp)[quantise(v, n, th, .5)][top]
    above = np.zeros_like(top); above[1:] = top[:-1]
    out[top & ~above] = rp[min(mid + 2, n - 1)]
    left = np.zeros_like(top); left[:, 1:] = top[:, :-1]
    out[top & ~left] = rp[min(mid + 1, n - 1)]
    below = np.zeros_like(top); below[:-1] = top[1:]
    out[top & ~below] = rp[mid - 1]
    m = text_mask(label)
    x0, y0 = (w - tw) // 2, 14 - 10
    if icon is not None:
        paste(out, icon, x0, 3)
    for yy, xx in zip(*np.nonzero(m)):
        out[y0 + yy, x0 + front + xx] = ink
    return out


# ---------------------------------------------------------------------------
# The stack: coloured tracks with a stop for every tool
# ---------------------------------------------------------------------------
TEAL = ramp("#123440", "#1f5a68", "#3f8f98", "#7fc4c0", "#c9ece2")


def track(a, pts, rp):
    """Draw a track, three pixels thick, along straight or 45 degree lines."""
    m = np.zeros(a.shape, bool)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0), 1)
        for k in range(n + 1):
            x, y = x0 + round((x1 - x0) * k / n), y0 + round((y1 - y0) * k / n)
            m[y - 1:y + 2, x - 1:x + 2] = True
    mid = len(rp) // 2
    first = m & ~np.pad(m, ((1, 0), (0, 0)))[:-1]               # top row of the track
    last = m & ~np.pad(m, ((0, 1), (0, 0)))[1:]                 # bottom row
    a[m], a[first], a[last] = rp[mid], rp[min(mid + 1, len(rp) - 1)], rp[mid - 1]


def stop(rp, edge):
    """A stop on a track: white window, coloured frame, a rim in `edge`."""
    a = np.full((7, 7), _c(edge))
    a[1:6, 1:6] = rp[len(rp) // 2]
    a[2:5, 2:5] = _c("#fffdf7")
    a[[0, 0, -1, -1], [0, -1, 0, -1]] = -1
    return a


def ball(r, rp):
    sc = Scene(light=LIT, elev=0)
    sc.add("ball", lambda p: sphere(p, (0, 0, 0), r), rp, amb=.22, dif=.80, spec=.4, ao=0)
    n = int(np.ceil(r)) * 2 + 1
    return render(sc, n, n, 1.0, ss=5, band=.5).idx


# ---------------------------------------------------------------------------
# An owl for hetwho.me, and a letter box for the contact tile
# ---------------------------------------------------------------------------
FEATHER = ramp("#3f1f10", "#6b3a1c", "#9a5a2b", "#c5823f", "#e8b271")
DOWN = ramp("#b5753c", "#dba567", "#f3cf98", "#fdeccb", "#fff8ea")
BEAK = ramp("#a8501c", "#e07d2a", "#f7ae4e", "#fdd98c")
BARK = ramp("#1f0f08", "#3b2012", "#5c3319", "#84502a", "#ab7442")


def owl(eyes=True):
    sc = Scene(light=(-0.50, 0.70, 0.66), elev=6)

    def body(p):
        a = ellipsoid(p, (0, -4, 0), (25, 33, 21))
        h = ellipsoid(p, (0, 29, 2), (27.5, 21, 21))
        d = smin(a, h, 7)
        for s_ in (-1, 1):
            d = smin(d, cone(p, (s_ * 17, 42, 1), (s_ * 25.5, 59, 0), 7, .9), 5)
        return d

    def body_tex(p, n, v):
        x, y = p[..., 0], p[..., 1]
        belly = (n[..., 2] > .30) & (np.hypot(x / 16.5, (y + 10) / 23) < 1)
        # rows of small feather ticks on the belly
        row = np.floor((y + 40) / 6.2)
        u_ = np.abs(((x + 60 + (row % 2) * 4.5) % 9) - 4.5)
        w_ = (y + 40) - row * 6.2
        tick = belly & (np.abs(w_ - (1.2 + u_ * .9)) < 1.0) & (u_ < 2.6)
        # soft barring on the head and flanks
        bar = ~belly & (y < 12) & (np.sin(y * .95 + np.abs(x) * .5) > .82)
        v = np.where(bar, v - .16, v)
        return v, np.where(tick, _c("#b5753c"), -1), np.where(belly, 0, -1)
    sc.add("body", body, FEATHER, tex=body_tex, extra_ramps=[DOWN], amb=.22, dif=.78, edge_hi=1, ao=.3)

    def discs(p):
        return np.minimum(ellipsoid(p, (-11.5, 30, 15.5), (13.5, 14, 8)), ellipsoid(p, (11.5, 30, 15.5), (13.5, 14, 8)))

    def disc_tex(p, n, v):
        x, y = np.abs(p[..., 0]) - 11.5, p[..., 1] - 30
        r_ = np.hypot(x, y)
        return v - .28 * np.clip((r_ - 10.5) / 3, 0, 1), np.full(len(x), -1)
    sc.add("discs", discs, DOWN, tex=disc_tex, amb=.38, dif=.62, ao=.25, edge_hi=0)

    def eye(p):
        return np.minimum(sphere(p, (-11, 30, 18.5), 8.6), sphere(p, (11, 30, 18.5), 8.6))

    def eye_tex(p, n, v):
        x, y = p[..., 0], p[..., 1] - 30
        cx = np.where(x < 0, x + 11, x - 11)
        r_ = np.hypot(cx, y)
        flat = np.where(r_ < 5.4, _c("#1a0c07"), -1)
        flat = np.where(np.hypot(cx + 2.3, y - 2.6) < 1.7, _c("#fff8ea"), flat)
        if not eyes:
            flat = np.where(np.abs(y + 1.2 - .05 * cx ** 2) < 1.0, _c("#3f1f10"), -1)
        return v, flat, np.where(eyes, -1, 0) * np.ones(len(x), int)
    sc.add("eye", eye, ramp("#c9661f", "#f08f2e", "#fbb84f", "#fdd98c"), tex=eye_tex, extra_ramps=[DOWN],
           amb=.55, dif=.42, ao=.15, recv=.4)
    sc.add("beak", lambda p: cone(p, (0, 26, 24), (0, 17.5, 27.5), 4.0, 1.0), BEAK, amb=.35, dif=.72, ao=.1,
           recv=.5)

    def wings(p):
        d = np.full(p.shape[:-1], 1e9, np.float32)
        for s_ in (-1, 1):
            q = rot(p, "z", -7 * s_, (s_ * 23, 8, 0))
            d = np.minimum(d, ellipsoid(q, (s_ * 23, -8, 2), (7.5, 25, 15.5)))
        return d

    def wing_tex(p, n, v):
        y, z = p[..., 1], p[..., 2]
        g = (y * .9 + 60 + np.abs(((z + 40) % 9) - 4.5) * .9) % 8.4
        return np.where(g < 1.7, v - .24, v), np.full(len(y), -1)
    sc.add("wings", wings, FEATHER, tex=wing_tex, amb=.16, dif=.74, edge_hi=1, ao=.35)

    def feet(p):
        d = np.full(p.shape[:-1], 1e9, np.float32)
        for fx in (-10, 10):
            for k in (-1, 0, 1):
                d = np.minimum(d, capsule(p, (fx + k * 4.0, -33, 12), (fx + k * 5.2, -41, 14.5), 2.4))
        return d
    sc.add("feet", feet, BEAK, amb=.35, dif=.7, ao=.2, edge_hi=1)
    sc.add("tail", lambda p: rbox(rot(p, "x", 12), (0, -44, -8), (11, 17, 3.5), 3), FEATHER, amb=.22, dif=.6, ao=.2)

    def branch(p):
        wob = 1.1 * np.sin(p[..., 0] / 9) + .7 * np.sin(p[..., 0] / 4.3 + 1)
        return (capsule(p, (-502, -66, 4), (110, -39, 4), 7.6) + wob) * .8

    def bark_tex(p, n, v):
        x, y = p[..., 0], p[..., 1]
        k = np.floor((y + 80 + 1.2 * np.sin(x / 11)) / 4.2)
        ln = (np.abs(((y + 80 + 1.2 * np.sin(x / 11)) % 4.2) - 2.1) < .75) & (value_noise(x / 15 + k * 5, k * 2.7, 9) > .5)
        return np.where(ln, v - .25, v), np.full(len(x), -1)
    sc.add("branch", branch, BARK, tex=bark_tex, amb=.16, dif=.86, edge_hi=1, ao=.3)
    sc.add("twig", lambda p: cone(p, (48, -40, 4), (78, -14, 8), 3.4, 1.6), BARK, tex=None, amb=.2, dif=.8, edge_hi=1)

    def leaf(cx, cy, cz, ang, L_=12, w_=5.6):
        def f(p):
            q = rot(p - V(cx, cy, cz), "z", ang)
            return ellipsoid(q, (L_, 0, 0), (L_, w_, 2.2))
        return f
    l1, l2, l3 = leaf(77, -14, 8, 68), leaf(74, -18, 8, 4), leaf(64, -27, 8, 118, 9.5, 4.8)

    def leaves(p):
        return np.minimum(np.minimum(l1(p), l2(p)), l3(p))
    sc.add("leaves", leaves, ramp("#8a3a16", "#c25a22", "#ea8c3c", "#f9c074"), amb=.34, dif=.72, edge_hi=1, ao=.15)
    return sc


def moon(R, W, H, cx, cy):
    """A big pale moon, darker towards the lower right, with a few craters."""
    ys, xs = np.mgrid[0:H, 0:W]
    x, y = (xs + .5 - cx) / R, (ys + .5 - cy) / R
    r_ = np.hypot(x, y)
    v = .92 - .62 * np.clip((x * .62 + y * .70 + .15), 0, 1) ** 1.3
    for ax_, ay, ar, d in ((-.42, -.38, .17, .22), (.18, -.62, .10, .2), (.50, -.12, .20, .2),
                           (-.62, .22, .11, .2), (.05, .12, .13, .16), (.32, .52, .14, .2)):
        rr = np.hypot(x - ax_, y - ay) / ar
        v = np.where(rr < 1, v - d * (1 - .5 * rr), v)
        v = np.where((rr >= 1) & (rr < 1.18) & ((x - ax_) + (y - ay) > 0), v + .10, v)
    lv = quantise(v, 4, bayer(H, W), .6)
    rp = np.array(ramp("#e2a255", "#f2c47c", "#fadfa9", "#fdf0d0"))
    out = blank(H, W)
    m = r_ < 1
    out[m] = rp[lv[m]]
    return out


def owl_layers(w, h, scale, target, moon_at):
    kw = dict(W=w, H=h, scale=scale, target=target, ss=5, band=.5)
    a, b = render(owl(True), **kw).idx, render(owl(False), **kw).idx
    return {"moon": moon(moon_at[2], w, h, moon_at[0], moon_at[1]), "owl": a, "blink": np.where(a != b, b, -1)}


PILLAR = ramp("#4a130c", "#7d2415", "#b0391f", "#d9552f", "#f08a5b", "#fbc39b")
IRON = ramp("#120805", "#24110a", "#3f2214", "#643a22", "#94603c")
PAPERR = ramp("#c98d58", "#e6bd8c", "#fbe5c4", "#fff8ea")
BYAW = -28


def _b(p):
    return rot(p, "y", BYAW)


def letterbox():
    sc = Scene(light=(-0.55, 0.62, 0.62), elev=13)

    def body(p):
        return cyl(p, (0, -40, 0), 33, 62, 1.5)

    def body_tex(p, n, v):
        q = _b(p)
        x, y, z = q[..., 0], q[..., 1], q[..., 2]
        s_ = np.arctan2(x, z) * 33                # distance along the curved front
        f = z > 0
        flat = np.full(len(x), -1)
        # collection-times plate
        plate = box2(s_, y, 0, -22, 13, 9.5, 1.5)
        flat = np.where(f & (plate < 0), _c("#fbe5c4"), flat)
        flat = np.where(f & (np.abs(plate) < .9), _c("#7d2415"), flat)
        for k, (w_, yy) in enumerate(((8, -17.5), (9, -21.5), (6, -25.5))):
            flat = np.where(f & (box2(s_, y, -9.5 + w_, yy, w_, .8) < 0), _c("#94603c"), flat)
        # door outline and keyhole
        door = box2(s_, y, 0, -66, 19, 30, 3)
        flat = np.where(f & (np.abs(door) < .8), _c("#7d2415"), flat)
        flat = np.where(f & (np.hypot(s_ - 13.5, y + 60) < 2.0), _c("#24110a"), flat)
        return v, flat
    sc.add("body", body, PILLAR, tex=body_tex, amb=.16, dif=.74, spec=.30, shin=14, ao=.35, edge_hi=1)
    sc.add("ring", lambda p: cyl(p, (0, 20.5, 0), 36, 2.6, 1.6), PILLAR, amb=.18, dif=.80, spec=.3, ao=.3, edge_hi=1)

    def dome(p):
        d = ellipsoid(p, (0, 27, 0), (38, 17, 38))
        d = np.maximum(d, 25.5 - p[..., 1])
        return np.minimum(np.minimum(d, cyl(p, (0, 25.6, 0), 41, 2.4, 1.8)), sphere(p, (0, 46, 0), 4.4)) * .9
    sc.add("dome", dome, PILLAR, amb=.16, dif=.78, spec=.55, shin=22, ao=.2, edge_hi=1)

    # slot with a hood
    sc.add("hood", lambda p: rbox(_b(p), (0, 8.5, 35), (18, 2.6, 6.5), 1.6), PILLAR, amb=.24, dif=.8, spec=.2, ao=.2,
           edge_hi=1)
    sc.add("slot", lambda p: rbox(_b(p), (0, 1, 32.4), (15.5, 5.0, 1.6), 1.0), IRON, amb=.05, dif=.12, ao=0)
    sc.add("lip", lambda p: rbox(_b(p), (0, -5.4, 34), (17, 1.6, 3.4), 1.0), PILLAR, amb=.3, dif=.8, ao=.1, edge_hi=1)
    return sc


def envelope_obj(dz=0.0):
    """A letter on its way into the slot."""
    def loc(p):
        q = _b(p) - V(0, 1.6, 57 + dz)
        return rot(q, "x", 10)

    def sdf(p):
        return rbox(loc(p), (0, 0, 0), (13.5, 1.0, 19), .6)

    def tex(p, n, v):
        q = loc(p)
        x, z = q[..., 0], q[..., 2]
        top = n[..., 1] > .6
        flat = np.where(top & (box2(x, z, 8.2, 12.6, 3.3, 3.9) < 0), _c("#d9552f"), -1)
        return v, flat
    return Obj("letter", sdf, PAPERR, tex=tex, amb=.35, dif=.62, ao=.1, edge_hi=1)


def letterbox_art(w, h, scale, target):
    sc = letterbox()
    sc.objs.append(envelope_obj())
    return render(sc, w, h, scale, target=target, ss=4, band=.5).idx


# ---------------------------------------------------------------------------
# A mug of coffee in front of the rising sun, for the coffee tile
# ---------------------------------------------------------------------------
MUG_H, MUG_ZOOM, STEAM_FRAMES = 86, .9, 8
HEART = ["..rrr...rrr..",
         ".rhhrr.rrrrr.",
         "rhhrrrrrrrrrd",
         "rhrrrrrrrrrrd",
         "rrrrrrrrrrrdd",
         ".rrrrrrrrrdd.",
         "..rrrrrrrdd..",
         "...rrrrrdd...",
         "....rrrdd....",
         ".....rdd.....",
         "......d......"]


def mug(side, cookie, counter):
    """side: where the handle is, 1 for right and -1 for left. cookie: its
    place on the counter (x, z). counter: where the wood starts and ends."""
    sc = Scene(light=(-0.52, 0.66, 0.62), elev=17)

    def body(p):
        out = frustum(p, (0, 3.5, 0), (0, 45, 0), 18.5, 23, 3.0)
        hollow = frustum(p, (0, 9, 0), (0, 60, 0), 15.8, 22.4, 2)
        return np.maximum(out, -hollow) * .95
    sc.add("mug", body, PAPER, amb=.20, dif=.78, spec=.18, shin=18, edge_hi=1, ao=.28)

    def handle(p):
        x, y, z = p[..., 0] * side, p[..., 1], p[..., 2]
        ring = np.abs(box2(x, y, 25, 25.5, 11.5, 11.5, 9))
        return np.maximum(np.hypot(ring, z * .72) - 3.3, 19.5 - x) * .9
    sc.add("handle", handle, PAPER, amb=.18, dif=.78, spec=.15, edge_hi=1, ao=.25)

    def coffee_tex(p, n, v):
        r = np.hypot(p[..., 0], p[..., 2])
        shine = (r > 9.5) & (r < 13) & (p[..., 0] * .8 - p[..., 2] * .6 < -5.5)
        return np.where(r > 18.6, .84, np.where(r > 17, .62, np.where(shine, .55, .30))), np.full(len(r), -1)
    sc.add("coffee", lambda p: cyl(p, (0, 39.5, 0), 21, 1.0, .2), ramp("#1f0d07", "#3a1a0e", "#6b3517", "#a8642f", "#dba567"),
           tex=coffee_tex, ao=0, recv=0)

    def saucer(p):
        dish = frustum(p, (0, 3.6, 0), (0, 9.4, 0), 17, 40, .4)
        return np.maximum(frustum(p, (0, .6, 0), (0, 5.2, 0), 17, 37, .9), -dish) * .7
    sc.add("saucer", saucer, ORANGE, amb=.22, dif=.74, spec=.15, edge_hi=1, ao=.25)

    cx, cz = cookie
    chips = [(-4.5, 5.5, 1.7), (3.8, 6.6, 1.5), (.2, 1.2, 1.9), (-6.2, -2.4, 1.5), (5.6, -1.4, 1.7), (-1.5, -6.2, 1.6), (4.0, -6.6, 1.3)]

    def lean(p):
        q = rot(rot(p, "x", -16, (cx, 0, cz)), "y", -14 if cx > 0 else 14, (cx, 0, cz))
        return q - V(cx, 11.5, cz)

    def cookie_sdf(p):
        q = lean(p)
        return cyl(q, (0, 0, 0), 11.2, 2.3, 1.7, "z") + .35 * np.sin(np.arctan2(q[..., 1], q[..., 0]) * 7 + 1)

    def cookie_tex(p, n, v):
        q = lean(p)
        x, y, f = q[..., 0], q[..., 1], q[..., 2] > .4
        flat = np.full(len(x), -1)
        for u, w, r in chips:
            flat = np.where(f & (np.hypot(x - u, y - w) < r), _c("#3a1a0e"), flat)
            flat = np.where(f & (np.hypot(x - u + .5, y - w - .6) < .6), _c("#6b3517"), flat)
        return v, flat
    sc.add("cookie", cookie_sdf, ramp("#6b3a1c", "#9a5a2b", "#c98a45", "#e8b271", "#f7d49c"), tex=cookie_tex, amb=.26, dif=.72,
           edge_hi=1, ao=.2)

    def wood_tex(p, n, v):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        top = n[..., 1] > .7
        w = np.where(top, z, y * 1.6) + 1.2 * np.sin(x / 37) + .7 * np.sin(x / 11)
        k = np.floor(w / 4.6)
        ln = (np.abs(w - k * 4.6 - 2.3) < .62) & (value_noise(x / 24 + k * 9, k * 2.3, 6) > .55)
        base = np.where(top, np.where(v > .5, .70, .42), .50)
        return np.where(ln, base - .2, base), np.full(len(x), -1)
    a, b = counter
    sc.add("counter", lambda p: rbox(p, ((a + b) / 2, -4.5, 0), ((b - a) / 2, 4.5, 40), 1.6), WOOD, tex=wood_tex, ao=0, edge_hi=1)
    return sc


def sun(w, h, cx, cy, r):
    """A flat evening sun, a little darker towards the lower right."""
    ys, xs = np.mgrid[0:h, 0:w]
    x, y = (xs + .5 - cx) / r, (ys + .5 - cy) / r
    v = .80 - .50 * np.clip(x * .45 + y * .75 + .35, 0, 1.4)
    out, m = blank(h, w), np.hypot(x, y) < 1
    out[m] = np.array(ramp("#a8441a", "#d8652a", "#ee8638", "#ffa950"))[quantise(v, 4, bayer(h, w), .7)][m]
    return out


def steam(w, h, cx, base, tall, frame, frames=STEAM_FRAMES):
    """Three ribbons winding upwards. The first frame follows on the last."""
    ys, xs = np.mgrid[0:h, 0:w]
    up, x, ph = base - ys - .5, xs + .5 - cx, frame / frames
    dens = np.zeros((h, w))
    for x0, off, top, thick in ((-10.5, .10, .80, 1.0), (0, .55, 1.0, 1.25), (10.5, .95, .72, .95)):
        t = up / (tall * top)                                      # 0 at the coffee, 1 where the ribbon ends
        k = np.clip(t, 0, 1)
        mid = x0 + (.8 + 2.6 * k) * np.sin(2 * np.pi * (up / 27 - ph + off)) + 1.2 * k
        half = thick * (1.2 + 1.9 * np.sin(np.pi * k ** .75))
        d = np.clip((1 - np.abs(x - mid) / (half + .8)) * 1.9, 0, 1) * np.clip(t * 6, 0, 1) * np.clip((1 - k) * 1.9, 0, 1)
        dens = np.maximum(dens, np.where((t > 0) & (t < 1), d, 0))
    out, th = blank(h, w), bayer(h, w)
    out[dens > .16 + .52 * th] = _c("#ffe1ab")
    out[dens > .46 + .50 * th] = _c("#fffdf7")
    return out


def mug_layers(w, cx, side, cookie, counter):
    """Everything on the coffee tile, MUG_H rows tall, with the mug at cx."""
    h, k = MUG_H, MUG_ZOOM
    still = sun(w, h, cx, 41, 37)
    paste(still, render(mug(side, cookie, counter), w, h, k, target=((w / 2 - cx) / k, 28.5, 0), ss=4, band=.5).idx)
    paste(still, bitmap(HEART, {"r": "#d05646", "d": "#97322a", "h": "#f0967c"}), cx - 8, 43)
    return {"still": still, "steam": [steam(w, h, cx, 31, 32, i) for i in range(STEAM_FRAMES)]}


# ---------------------------------------------------------------------------
# Campfire: rendered logs, procedural flame
# ---------------------------------------------------------------------------
FW, FH, FLAME_FRAMES = 34, 36, 6


def fire_logs(big=False):
    sc = Scene(light=(-0.3, 0.75, 0.6), elev=16)

    def ends(p, n, v, a, b):
        u = norm(V(*b) - V(*a))
        e = np.abs(n @ u) > .75
        rings = np.zeros(len(v), bool)
        if big:
            d = p - V(*a)
            rad = np.linalg.norm(d - (d @ u)[..., None] * u, axis=-1)
            rings = e & (np.abs((rad % 2.4) - 1.2) < .5)
        return np.where(e, np.where(rings, .55, .86), v), np.full(len(v), -1)
    logs = [((-11, 2.8, 4), (9, 5.4, -4)), ((11, 2.8, 4), (-9, 5.4, -4))]
    w, h, k, tgt = FW, FH, 1.0, (0, 15.6, 0)
    if big:
        w, h, k, tgt = BW, BH, 2.0, (0, 17.6, 0)
        rng = np.random.RandomState(2)
        for i in range(11):                                # a ring of stones
            a_ = np.pi * 2 * i / 11 + .28
            r_ = 2.3 + rng.rand() * .9
            c_ = (17.2 * np.cos(a_), 1.3, 12.5 * np.sin(a_))
            sc.add(f"stone{i}", lambda p, c_=c_, r_=r_: ellipsoid(p, c_, (r_ * 1.25, r_ * .95, r_)), SLATE, amb=.26, dif=.62,
                   edge_hi=1, ao=.3)
    for i, (a, b) in enumerate(logs):
        sc.add(f"log{i}", lambda p, a=a, b=b: frustum(p, a, b, 2.9, 2.6, .6), WOOD,
               tex=lambda p, n, v, a=a, b=b: ends(p, n, v, a, b), amb=.24, dif=.66, edge_hi=1, ao=.3)
    return render(sc, w, h, k, target=tgt, ss=5, band=.5).idx


BW, BH = 88, 84


def flame(frame, frames=FLAME_FRAMES, seed=5, big=False):
    """A looping flame: noise scrolls upward through a teardrop."""
    w, h, base, tall, half = (BW, BH, 68.0, 60.0, 21.0) if big else (FW, FH, 29.0, 26.0, 10.5)
    ys, xs = np.mgrid[0:h, 0:w]
    y = (base - ys - .5) / tall                      # 0 at the logs, 1 at the tip
    x = (xs + .5 - w / 2) / half
    ph = frame / frames
    yy = np.clip(y, 0, 1.2)

    def loop(sx, sy, s):                            # noise that repeats after one loop
        a = value_noise(x * sx + 7, (y - ph) * sy + 20, s)
        b = value_noise(x * sx + 7, (y - ph + 1) * sy + 20, s)
        return a * (1 - ph) + b * ph
    sway = .34 * np.sin(2 * np.pi * (y * .9 - ph)) * yy ** 1.2
    width = 1.02 * np.sqrt(np.clip(yy * 5 + .25, 0, 1)) * np.clip(1 - yy, 0, 1) ** .62
    n = loop(1.7, 4.2, seed) - .5
    if big:
        n = n * .8 + (loop(3.6, 8.0, seed + 1) - .5) * .5
    r = np.abs(x + sway) / np.maximum(width, 1e-3) + n * .75 * yy
    heat = np.clip(1.12 - r, 0, 1) * (1 - .42 * yy)
    heat = np.where((y > 0) & (y < 1), heat, 0)
    rp = np.array(ramp("#b0341c", "#e2632a", "#ff9a3d", "#ffcb66", "#fff3c4"))
    lv = quantise(np.clip(heat * 1.18 - .10, 0, 1), 5, bayer(h, w), .55)
    out = blank(h, w)
    on = heat > .10
    out[on] = rp[lv[on]]
    # sparks
    rng = np.random.RandomState(seed)
    for k in range(11 if big else 5):
        sx, off = rng.randint(int(w * .24), int(w * .76)), rng.rand()
        t = (ph + off) % 1
        yy_ = int(base - tall * .5 - t * tall * .72)
        xx_ = int(sx + 2.2 * np.sin(2 * np.pi * (t + off)))
        if 0 <= yy_ < h and 0 <= xx_ < w and t < .85 and out[yy_, xx_] < 0:
            out[yy_, xx_] = _c("#ff9a3d" if t < .5 else "#e2632a")
    return out


def glow(w, h, cx, cy, r, strength=.34):
    """Firelight on whatever is behind it, as sparse dither."""
    ys, xs = np.mgrid[0:h, 0:w]
    d = np.hypot((xs - cx) / 1.25, ys - cy) / r
    out = blank(h, w)
    out[(strength * np.clip(1 - d, 0, 1)) > bayer(h, w)] = _c("#b84f1f")
    return out


ALL = {"cap": cap, "badge": badge, "bot": bothead, "cube": cube, "window": window, "server": server, "database": database,
       "toolbox": toolbox, "gamepad": gamepad, "plug": plug, "calendar": calendar, "merge": merge, "star": star, "mail": mail}
