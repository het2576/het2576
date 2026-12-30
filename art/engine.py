"""A tiny renderer for dithered pixel art.

Scenes are built from 3D shapes (signed distance functions), lit once, and
then reduced to a handful of flat colours. Where one shade turns into the
next, a 4x4 ordered (Bayer) dither draws the transition. The result is an
indexed image: one array cell per art pixel, -1 for transparent.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

import numpy as np

# --------------------------------------------------------------------------
# Palette
# --------------------------------------------------------------------------

PALETTE: list[str] = []


def _c(hexcol: str) -> int:
    hexcol = hexcol.lower()
    if hexcol not in PALETTE:
        PALETTE.append(hexcol)
    return PALETTE.index(hexcol)


RAMPS: list[list[int]] = []


def ramp(*cols: str) -> list[int]:
    r = [_c(c) for c in cols]
    RAMPS.append(r)
    return r


BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16


def bayer(h: int, w: int, ox: int = 0, oy: int = 0) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w]
    return BAYER[(yy + oy) % 4, (xx + ox) % 4]


# --------------------------------------------------------------------------
# Vector helpers
# --------------------------------------------------------------------------

def V(*a) -> np.ndarray:
    return np.array(a, dtype=np.float32)


def norm(v: np.ndarray) -> np.ndarray:
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def rot(p: np.ndarray, axis: str, deg: float, about=(0, 0, 0)) -> np.ndarray:
    """Rotate the *object* by deg about a point (i.e. rotate samples back)."""
    a = np.radians(-deg)
    c, s = np.cos(a), np.sin(a)
    q = p - V(*about)
    x, y, z = q[..., 0], q[..., 1], q[..., 2]
    if axis == "y":
        r = np.stack([c * x + s * z, y, -s * x + c * z], -1)
    elif axis == "x":
        r = np.stack([x, c * y - s * z, s * y + c * z], -1)
    else:
        r = np.stack([c * x - s * y, s * x + c * y, z], -1)
    return (r + V(*about)).astype(np.float32)


# --------------------------------------------------------------------------
# Distance functions
# --------------------------------------------------------------------------

def sphere(p, c, r):
    return np.linalg.norm(p - V(*c), axis=-1) - r


def ellipsoid(p, c, r):
    q = p - V(*c)
    r = V(*r)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-6)


def rbox(p, c, half, r=0.0):
    q = np.abs(p - V(*c)) - (V(*half) - r)
    return (np.linalg.norm(np.maximum(q, 0), axis=-1)
            + np.minimum(np.max(q, axis=-1), 0) - r)


def cyl(p, c, radius, half, r=0.0, axis="y"):
    q = p - V(*c)
    i = "xyz".index(axis)
    o = [k for k in range(3) if k != i]
    d = np.stack([np.hypot(q[..., o[0]], q[..., o[1]]) - radius + r, np.abs(q[..., i]) - half + r], -1)
    return (np.minimum(np.max(d, axis=-1), 0)
            + np.linalg.norm(np.maximum(d, 0), axis=-1) - r)


def capsule(p, a, b, r):
    a, b = V(*a), V(*b)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return np.linalg.norm(pa - h[..., None] * ba, axis=-1) - r


def cone(p, a, b, ra, rb):
    """Round-ended cone from a (radius ra) to b (radius rb)."""
    a, b = V(*a), V(*b)
    pa, ba = p - a, b - a
    h = np.clip((pa @ ba) / (ba @ ba), 0, 1)
    return (np.linalg.norm(pa - h[..., None] * ba, axis=-1) - (ra + (rb - ra) * h)) * 0.9


def frustum(p, a, b, ra, rb, r=0.0):
    """Flat-ended cone from a (radius ra) to b (radius rb)."""
    a, b = V(*a), V(*b)
    ba = b - a
    L = float(np.linalg.norm(ba))
    u = ba / L
    t = (p - a) @ u
    rad = np.linalg.norm((p - a) - t[..., None] * u, axis=-1)
    k = np.clip(t / L, 0, 1)
    cs = L / np.hypot(L, ra - rb)
    d1 = (rad - (ra + (rb - ra) * k)) * cs + r
    d2 = np.abs(t - L / 2) - L / 2 + r
    return (np.minimum(np.maximum(d1, d2), 0)
            + np.hypot(np.maximum(d1, 0), np.maximum(d2, 0)) - r)


def torus(p, c, R, r, axis="y"):
    q = p - V(*c)
    i = "xyz".index(axis)
    o = [k for k in range(3) if k != i]
    return np.hypot(np.hypot(q[..., o[0]], q[..., o[1]]) - R, q[..., i]) - r


def extrude(d2, z, half, r=0.0):
    w = np.stack([d2 + r, np.abs(z) - half + r], -1)
    return np.minimum(np.max(w, axis=-1), 0) + np.linalg.norm(np.maximum(w, 0), axis=-1) - r


# 2D distance helpers (x, y arrays)
def box2(x, y, cx, cy, hx, hy, r=0.0):
    qx, qy = np.abs(x - cx) - hx + r, np.abs(y - cy) - hy + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def seg2(x, y, ax, ay, bx, by, r=0.0):
    bxa, bya = bx - ax, by - ay
    h = np.clip(((x - ax) * bxa + (y - ay) * bya) / (bxa * bxa + bya * bya), 0, 1)
    return np.hypot(x - ax - h * bxa, y - ay - h * bya) - r


def circ2(x, y, cx, cy, r):
    return np.hypot(x - cx, y - cy) - r


def smin(a, b, k):
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0, 1)
    return b * (1 - h) + a * h - k * h * (1 - h)


def value_noise(x, y, seed=0):
    """Smooth 2D noise in 0..1 with a period of about one unit."""
    rng = np.random.RandomState(seed)
    tab = rng.rand(64, 64)
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    g = lambda i, j: tab[(yi + j) % 64, (xi + i) % 64]
    return (g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy


# --------------------------------------------------------------------------
# Scene
# --------------------------------------------------------------------------

@dataclass
class Obj:
    name: str
    sdf: Callable
    ramp: list[int]
    amb: float = 0.22
    dif: float = 0.80
    spec: float = 0.0
    shin: float = 24.0
    # tex(p, n, v) -> (v, flat) or (v, flat, ramp_choice): flat is an array of
    # palette indices (-1 = use the ramp); ramp_choice picks from extra_ramps.
    tex: Callable | None = None
    extra_ramps: list[list[int]] = field(default_factory=list)
    edge_hi: int = 0      # brighten light-facing silhouette pixels by n steps
    edge_lo: int = 0      # darken the opposite side
    cast: bool = True     # casts shadows
    recv: float = 1.0     # how strongly shadows darken it
    ao: float = 0.35
    xr: tuple | None = None   # (xmin, xmax) of the object: lets rays skip it


@dataclass
class Scene:
    objs: list[Obj] = field(default_factory=list)
    light: tuple = (-0.55, 0.75, 0.62)
    elev: float = 16.0

    def add(self, name, sdf, ramp_, **kw):
        self.objs.append(Obj(name, sdf, ramp_, **kw))
        return self


@dataclass
class Render:
    idx: np.ndarray       # palette index per art pixel, -1 transparent
    obj: np.ndarray       # object index per art pixel, -1 none
    depth: np.ndarray


def _march(sc: Scene, objs, o, f, tmax, steps=110):
    n = len(o)
    t = np.zeros(n, np.float32)
    hit = np.full(n, -1, np.int32)
    act = np.arange(n)
    fixed_x = abs(float(f[0])) < 1e-6      # camera rays never change x
    for _ in range(steps):
        if len(act) == 0:
            break
        p = o[act] + t[act, None] * f
        best = np.full(len(act), 1e9, np.float32)
        who = np.zeros(len(act), np.int32)
        for k, ob in objs:
            if ob.xr is not None:
                x = p[:, 0]
                lb = np.maximum(ob.xr[0] - x, x - ob.xr[1])
                near = np.nonzero(lb < (0 if fixed_x else best))[0]
                if len(near) == 0:
                    continue
                dn = ob.sdf(p[near])
                m = dn < best[near]
                best[near[m]] = dn[m]
                who[near[m]] = k
                continue
            d = ob.sdf(p)
            m = d < best
            best[m] = d[m]
            who[m] = k
        done = best < 0.02
        hit[act[done]] = who[done]
        t[act] += np.clip(best, 0.004, 60) * 0.92
        act = act[(~done) & (t[act] < tmax)]
    return t, hit


def _normal(ob: Obj, p):
    e = 0.05
    n = np.empty_like(p)
    for i in range(3):
        d = np.zeros(3, np.float32)
        d[i] = e
        n[:, i] = ob.sdf(p + d) - ob.sdf(p - d)
    return norm(n)


def render(sc: Scene, W: int, H: int, scale: float = 1.0, target=(0, 0, 0), only=None,
           ss: int = 3, band: float = 0.62, ox: int = 0, oy: int = 0, shadows: bool = True,
           hide=()) -> Render:
    """Render W x H art pixels. scale = art pixels per world unit; target is
    the world point at the centre of the image. only/hide pick objects by
    name (objects that are hidden still don't cast shadows)."""
    th = np.radians(sc.elev)
    f = V(0, -np.sin(th), -np.cos(th))
    u = V(0, np.cos(th), -np.sin(th))
    r = V(1, 0, 0)
    L = norm(V(*sc.light))
    objs = [(k, ob) for k, ob in enumerate(sc.objs)
            if (only is None or ob.name in only) and ob.name not in hide]
    ys, xs = np.mgrid[0:H * ss, 0:W * ss]
    X = ((xs.ravel() + 0.5) / ss - W / 2) / scale
    Y = (H / 2 - (ys.ravel() + 0.5) / ss) / scale
    far = 400.0
    o = (V(*target) + X[:, None] * r + Y[:, None] * u - far * f).astype(np.float32)
    t, hit = _march(sc, objs, o, f, 2 * far)
    n_s = len(o)
    val = np.zeros(n_s, np.float32)
    cls = np.full(n_s, -1, np.int32)          # class = ramp id or 10000 + flat colour
    ramps: list[list[int]] = []
    ramp_id = {}

    def rid(rp):
        key = tuple(rp)
        if key not in ramp_id:
            ramp_id[key] = len(ramps)
            ramps.append(list(rp))
        return ramp_id[key]

    for k, ob in objs:
        m = np.nonzero(hit == k)[0]
        if len(m) == 0:
            continue
        p = o[m] + t[m, None] * f
        nrm = _normal(ob, p)
        ndl = np.clip(nrm @ L, 0, 1)
        sh = np.ones(len(m), np.float32)
        if shadows:
            lit = np.nonzero(ndl > 0.02)[0]
            if len(lit):
                casters = [(kk, oo) for kk, oo in objs if oo.cast]
                so = p[lit] + nrm[lit] * 0.6
                _, sh_hit = _march(sc, casters, so, L, 160.0, steps=60)
                sh[lit[sh_hit >= 0]] = 1 - ob.recv
        occ = np.zeros(len(m), np.float32)
        if ob.ao:
            for h, w in ((2.0, 0.5), (5.0, 0.3), (9.0, 0.2)):
                q = p + nrm * h
                d = np.full(len(m), 1e9, np.float32)
                for _, oo in objs:
                    if oo.xr is not None:
                        near = np.nonzero((q[:, 0] > oo.xr[0] - 10) & (q[:, 0] < oo.xr[1] + 10))[0]
                        if len(near):
                            d[near] = np.minimum(d[near], oo.sdf(q[near]))
                        continue
                    d = np.minimum(d, oo.sdf(q))
                occ += w * np.clip((h - d) / h, 0, 1)
        v = (ob.amb + ob.dif * ndl * sh) * (1 - ob.ao * occ)
        if ob.spec:
            hv = norm(L - f)
            v = v + ob.spec * np.clip(nrm @ hv, 0, 1) ** ob.shin * sh
        flat = None
        choice = None
        if ob.tex:
            out = ob.tex(p, nrm, v)
            v, flat = out[0], out[1]
            choice = out[2] if len(out) > 2 else None
        c = np.full(len(m), rid(ob.ramp), np.int32)
        if choice is not None:
            for i, rp in enumerate(ob.extra_ramps):
                c[choice == i] = rid(rp)
        if flat is not None:
            c = np.where(flat >= 0, 10000 + flat, c)
        val[m] = v
        cls[m] = c

    # majority vote per art pixel -----------------------------------------
    def cells(a):
        return a.reshape(H, ss, W, ss).swapaxes(1, 2).reshape(H, W, ss * ss)

    C, VL, HO, T = cells(cls), cells(val), cells(hit), cells(t)
    classes = np.unique(cls)
    counts = np.stack([(C == c).sum(-1) for c in classes], -1)
    win = classes[np.argmax(counts, -1)]
    same = C == win[..., None]
    mean = np.where(same, VL, 0).sum(-1) / np.maximum(same.sum(-1), 1)
    objn = np.where(win >= 0, np.where(same, HO, -1).max(-1), -1)
    depth = np.where(win >= 0, np.where(same, T, 0).sum(-1) / np.maximum(same.sum(-1), 1), 1e6)

    # quantise -------------------------------------------------------------
    th4 = bayer(H, W, ox, oy)
    level = np.zeros((H, W), np.int32)
    nlev = np.ones((H, W), np.int32)
    idx = np.full((H, W), -1, np.int32)
    for c in classes:
        if c < 0:
            continue
        m = win == c
        if c >= 10000:
            idx[m] = c - 10000
            continue
        rp = ramps[c]
        level[m] = quantise(mean, len(rp), th4, band)[m]
        nlev[m] = len(rp)
    # crisp light/dark edges ------------------------------------------------
    sx = -1 if L[0] < 0 else 1
    nb = lambda a, dy, dx, fill: _shift(a, dy, dx, fill)
    gap = 5.0
    lit_edge = ((nb(depth, 0, sx, 1e6) > depth + gap) | (nb(depth, -1, 0, 1e6) > depth + gap))
    dark_edge = ((nb(depth, 0, -sx, 1e6) > depth + gap) | (nb(depth, 1, 0, 1e6) > depth + gap))
    for k, ob in objs:
        m = (objn == k) & (win < 10000) & (win >= 0)
        if ob.edge_lo:
            level[m & dark_edge] -= ob.edge_lo
        if ob.edge_hi:
            level[m & lit_edge] += ob.edge_hi
    level = np.clip(level, 0, nlev - 1)
    for c in classes:
        if 0 <= c < 10000:
            m = win == c
            idx[m] = np.array(ramps[c])[level[m]]
    return Render(idx, objn, depth)


def _shift(a, dy, dx, fill):
    """Value of the neighbour at (y + dy, x + dx)."""
    out = np.full_like(a, fill)
    H, W = a.shape
    ys, xs = slice(max(0, -dy), min(H, H - dy)), slice(max(0, -dx), min(W, W - dx))
    yt, xt = slice(max(0, dy), min(H, H + dy)), slice(max(0, dx), min(W, W + dx))
    out[ys, xs] = a[yt, xt]
    return out


def quantise(v, n, th, band=0.62):
    """Value 0..1 -> level 0..n-1. band is the share of each step that is
    dithered; the rest stays flat."""
    t = np.clip(v, 0, 0.9999) * n - 0.5
    base = np.floor(t)
    fr = t - base
    fr = np.clip((fr - 0.5) / max(band, 1e-6) + 0.5, 0, 1)
    return np.clip(base + (fr > th), 0, n - 1).astype(np.int32)


# --------------------------------------------------------------------------
# Compositing and output
# --------------------------------------------------------------------------

def blank(h, w):
    return np.full((h, w), -1, np.int32)


def paste(dst, src, x=0, y=0):
    """Paste src over dst (transparent pixels skipped), clipped to dst."""
    H, W = dst.shape
    h, w = src.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    if x0 >= x1 or y0 >= y1:
        return dst
    s = src[y0 - y:y1 - y, x0 - x:x1 - x]
    d = dst[y0:y1, x0:x1]
    d[s >= 0] = s[s >= 0]
    return dst


def crop(a):
    """Trim transparent borders. Returns (trimmed, x, y)."""
    ys, xs = np.nonzero(a >= 0)
    if len(ys) == 0:
        return a[:1, :1], 0, 0
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], int(xs.min()), int(ys.min())


def bitmap(rows: list[str], key: dict[str, str | int]) -> np.ndarray:
    """Hand-drawn sprite: one character per pixel, key maps chars to colours."""
    w = max(len(r) for r in rows)
    out = blank(len(rows), w)
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in key:
                k = key[ch]
                out[y, x] = _c(k) if isinstance(k, str) else k
    return out


def for_light(a: np.ndarray) -> np.ndarray:
    """Variant for GitHub's light theme: near-white materials drop a shade and
    bright silhouette pixels get a soft outline, so nothing melts into the
    white page."""
    swap = {"#fffdf7": "#f7efdf", "#f7efdf": "#ecdfc9", "#e4d6bf": "#d5c3a7", "#c0ad97": "#b09a80",
            "#e3ebf4": "#c9d6e6", "#ffe1ab": "#ffd593"}
    out = a.copy()
    for k, v in swap.items():
        if k in PALETTE:
            out[a == PALETTE.index(k)] = _c(v)
    empty = a < 0
    rim = np.zeros(a.shape, bool)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        rim |= _shift(empty.astype(np.int8), dy, dx, 1).astype(bool)
    rim &= ~empty
    for i in np.unique(out[rim]):
        if i < 0:
            continue
        r, g, b = rgb(int(i))
        if .3 * r + .59 * g + .11 * b > 205:
            out[rim & (out == i)] = _c("#%02x%02x%02x" % tuple(round(v * k) for v, k in zip((r, g, b), (.80, .76, .72) if r >= b else (.72, .76, .82))))
    return out


def mix(stops: list[str], t: float) -> str:
    """Colour at position t (0..1) along evenly spaced hex stops."""
    t = max(0.0, min(1.0, t)) * (len(stops) - 1)
    i = min(int(t), len(stops) - 2)
    a, b = ([int(stops[k][j:j + 2], 16) for j in (1, 3, 5)] for k in (i, i + 1))
    return "#" + "".join(f"{round(x + (y - x) * (t - i)):02x}" for x, y in zip(a, b))


def rgb(i: int) -> tuple[int, int, int]:
    h = PALETTE[i]
    return tuple(int(h[k:k + 2], 16) for k in (1, 3, 5))


def to_png(a: np.ndarray, path, zoom: int = 1, bg: str | None = None):
    from PIL import Image
    H, W = a.shape
    img = np.zeros((H, W, 4), np.uint8)
    if bg:
        img[..., :3] = [int(bg[k:k + 2], 16) for k in (1, 3, 5)]
        img[..., 3] = 255
    for i in np.unique(a):
        if i >= 0:
            img[a == i] = (*rgb(int(i)), 255)
    im = Image.fromarray(img, "RGBA")
    if zoom > 1:
        im = im.resize((W * zoom, H * zoom), Image.NEAREST)
    im.save(path)
