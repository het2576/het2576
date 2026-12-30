"""Draw the board: one image holding the whole bento grid.

Words come from profile.toml, numbers from GitHub (see stats.py). There is a
wide version for desktops and a tall one for phones with exactly the same
things on it, each in GitHub's dark and light colours.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import tomllib
from collections import deque
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "art"), str(ROOT / "scripts")]

import sprites as sp  # noqa: E402
import street  # noqa: E402
from desk import GREEN, INK, ORANGE, PAPER, RED, SLATE  # noqa: E402
from engine import PALETTE, blank, for_light, mix, paste  # noqa: E402
from stage import COLOURS  # noqa: E402
from svg import PX, U, Svg, measure, num, strokes  # noqa: E402

# Phones get a drawing 480 wide that fills the screen, so on a typical phone
# it shows at three quarters of its size. K makes up for that in small text.
WIDE, PHONE, K = 828, 480, 1.32
FOOT = 6                   # empty space below a picture; with GitHub's own 6 it makes the gap between two tiles
THEME = {
    "dark": {"ink": "#f0f6fc", "muted": "#9198a1", "tile": "#151b23", "line": "#30363d"},
    "light": {"ink": "#1f2328", "muted": "#59636e", "tile": "#f6f8fa", "line": "#d1d9e0"},
}
# the contribution graph: from no contributions to the most
SHADES = {
    "dark": ["#21282f", "#b3511f", "#ee8638", "#ffba74", "#ffecd6"],
    "light": ["#e6eaee", "#ffc797", "#f58f45", "#d2581b", "#8a360f"],
}
# the attention map: from a glance to a stare
EMBERS = {
    "dark": ["#6b2a14", "#c04d1a", "#ff9238", "#ffeaa9"],
    "light": ["#ffd392", "#f5983b", "#cb511a", "#6f2310"],
}


def wrap(text: str, max_w: float, size: float, font: str = "sans") -> list[str]:
    """Wrap to the fewest lines that fit, with the lines as even as possible."""
    def greedy(limit):
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if cur and measure(trial, size, font) > limit:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        return lines + ([cur] if cur else [])
    best = greedy(max_w)
    limit = max_w
    while limit > max_w * .5:
        limit -= 6
        trial = greedy(limit)
        if len(trial) > len(best) or max(measure(t, size, font) for t in trial) > max_w:
            break
        best = trial
    return best


@lru_cache(maxsize=None)
def pic(name: str, scale: float):
    return sp.at(scale, sp.ALL[name])


@lru_cache(maxsize=None)
def fire():
    return sp.fire_logs(True), [sp.flame(i, big=True) for i in range(sp.FLAME_FRAMES)]


class Board(Svg):
    def __init__(self, w: float, h: float, title: str, theme: str, phone: bool = False):
        super().__init__(w, h, title, fluid=phone)
        self.theme, self.phone, self.c = theme, phone, THEME[theme]
        self.k = K if phone else 1.0
        self.pad = 26 if phone else 24
        self.tone = for_light if theme == "light" else (lambda a: a)

    # a tile with pixel-rounded corners -------------------------------------
    @staticmethod
    def shape(x, y, w, h, insets) -> str:
        n, tr = len(insets), []
        for k, i in enumerate(insets):
            tr += [(x + w - i * U, y + k * U), (x + w - i * U, y + (k + 1) * U)]
        tr.append((x + w, y + n * U))
        br = [(px, 2 * y + h - py) for px, py in reversed(tr)]
        bl = [(2 * x + w - px, py) for px, py in reversed(br)]
        tl = [(2 * x + w - px, py) for px, py in reversed(tr)]
        return "M" + "L".join(f"{num(a)} {num(b)}" for a, b in tr + br + bl + tl) + "z"

    def tile(self, x: float, y: float, w: float, h: float, border_only=False) -> None:
        outer, inside = self.shape(x, y, w, h, [3, 1, 1]), self.shape(x + U, y + U, w - 2 * U, h - 2 * U, [2, 1])
        if border_only:
            self.add(f'<path fill="{self.c["line"]}" fill-rule="evenodd" d="{outer}{inside}"/>')
        else:
            self.add(f'<path fill="{self.c["line"]}" d="{outer}"/><path fill="{self.c["tile"]}" d="{inside}"/>')

    def pixels(self, a, x, y, cls="", tone=True):
        self.art(self.tone(a) if tone else a, PALETTE, x, y, cls=cls)

    def cycle(self, frames, name, step):
        """Show frames, given as (art, x, y), one after the other, for ever."""
        n = len(frames)
        for i, (f, x, y) in enumerate(frames):
            self.pixels(f, x, y, cls=f"{name} {name}-{i}", tone=False)
        self.style.append(f".{name}{{opacity:0;animation:{name} {num(n * step)}s step-end infinite}}"
                          f"@keyframes {name}{{0%{{opacity:1}}{num(100 / n)}%{{opacity:0}}}}"
                          + "".join(f".{name}-{i}{{animation-delay:{num(i * step - n * step)}s}}" for i in range(n))
                          + f"@media(prefers-reduced-motion:reduce){{.{name}{{animation:none}}.{name}-0{{opacity:1}}}}")

    def cells(self, col, empty, size, x, y):
        """One square of the graph, on its own."""
        self.add(f'<g transform="translate({num(x)} {num(y)}) scale({U})">' + "".join(
            f'<path stroke="{c}" d="{strokes(m)}"/>' for c, m in square(col, self.theme, empty, size)) + "</g>")


# --------------------------------------------------------------------------
# Tiles
# --------------------------------------------------------------------------

def hero(b: Board, p: dict, x, y, w) -> float:
    cfg = p["hero"]
    pad = b.pad if b.phone else 30
    size, small = (31, 19.5) if b.phone else (27, 15)
    text = wrap(" ".join(cfg["text"]), w - 2 * pad, small) if b.phone else cfg["text"]
    step = small * 1.53
    block = 1.3 * size * len(cfg["lead"]) + 14 + step * len(text)
    n = len(cfg["tokens"])
    cell, pitch, tag = (17, 19, 15.5) if b.phone else (9, 10, 11)
    side = (n * pitch - (pitch - cell)) * U
    above = max(measure(t, tag) for t in cfg["tokens"]) * .82 + 14          # the slanted words on top
    h = round((pad + block + 14 + above + side + pad) / U) * U if b.phone else 224
    b.tile(x, y, w, h)
    cy = y + (pad - 4 if b.phone else (h - block) / 2) + size * .92
    for line in cfg["lead"]:
        b.text(line, x + pad, cy, size, b.c["ink"], "medium")
        cy += 1.3 * size
    cy += 10 - size * .92 + small
    for line in text:
        b.text(line, x + pad, cy, small, b.c["muted"])
        cy += step
    attention(b, cfg, x + w - pad - (14 if b.phone else 0), y + h - (pad + 2 if b.phone else 24), cell, pitch, tag)
    return h


def attention(b: Board, cfg: dict, right, bottom, cell, pitch, tag) -> None:
    """The attention map, one row per word, filled in like text being
    generated."""
    tokens, weights = cfg["tokens"], cfg["attention"]
    n = len(tokens)
    side = (n * pitch - (pitch - cell)) * U
    gx, gy = round((right - side) / U) * U, round((bottom - side) / U) * U
    ramp = EMBERS[b.theme]
    for i, tok in enumerate(tokens):
        mid = i * pitch * U + cell * U / 2
        b.text(tok, gx - 10, gy + mid + tag * .36, tag, b.c["muted"], anchor="end")
        cx, cy = gx + mid, gy - 8
        k = len(b.parts)
        b.text(tok, cx, cy, tag, b.c["muted"])
        g = b.parts.pop(k)
        b.add(f'<g transform="rotate(-55 {num(cx)} {num(cy)})">{g}</g>')
    dots = "".join(f'<path d="M{j * pitch + cell // 2} {i * pitch + cell / 2}h1"/>' for i in range(n) for j in range(i + 1, n))
    b.add(f'<g transform="translate({gx} {gy}) scale({U})"><g stroke="{b.c["line"]}">{dots}</g>')
    for i, row in enumerate(weights):
        squares = ""
        for j, v in enumerate(row[:i + 1]):
            layers = square(mix(ramp, max(0.0, min(1.0, v)) ** .8), b.theme, False, cell)
            squares += f'<g transform="translate({j * pitch} {i * pitch})">' + "".join(
                f'<path stroke="{c}" d="{strokes(m)}"/>' for c, m in layers) + "</g>"
        b.add(f'<g class="at" style="animation-delay:{.4 + i * .17:.2f}s">{squares}</g>')
    b.add("</g>")
    b.style.append(".at{animation:at .36s steps(3,end) both}@keyframes at{from{opacity:0}}"
                   "@media(prefers-reduced-motion:reduce){.at{animation:none}}")


def now(b: Board, p: dict, x, y, w, h=None) -> float:
    rows, pitch = p["now"], 70 if b.phone else 54
    h = h or pitch * len(rows) + 40
    b.tile(x, y, w, h)
    cy = y + (h - pitch * len(rows)) / 2 + pitch / 2
    for r in rows:
        a = pic(r["icon"], 1.0 if b.phone else .8)
        b.pixels(a, round((x + b.pad + (36 if b.phone else 30) - a.shape[1]) / U) * U, round((cy - a.shape[0]) / U) * U)
        tx = x + b.pad + (90 if b.phone else 78)
        b.text(r["label"], tx, cy - 6 * b.k, 13 * b.k, b.c["muted"])
        size = 15.5 * b.k
        while measure(r["value"], size) > x + w - 18 - tx and size > 11.5:
            size -= .25
        b.text(r["value"], tx, cy + 14 * b.k, size, b.c["ink"])
        cy += pitch
    return h


def streak(b: Board, d: dict, x, y, w, h) -> None:
    """The campfire: burning while the streak lasts."""
    b.tile(x, y, w, h)
    logs, frames = fire()
    aw, ah, lit = sp.BW, sp.BH, d["streak"] > 0
    fx = x + (w - b.pad - aw * U + 8 if b.phone else round((w - aw * U) / 2 / U) * U)
    fy = y + h - ah * U - 14
    if lit:
        gw, gh = int(w / U) - 4, int(h / U) - 4
        g = sp.glow(gw, gh, (fx - x) / U + aw / 2 - 2, (fy - y) / U + 56, 52, .30 if b.theme == "dark" else .22)
        b.pixels(g, x + 4, y + 4, tone=False)
    tx, ty = x + b.pad, y + (h / 2 - 2 if b.phone else 60)
    levels = d["levels"]
    for i in range(14):
        lv = levels.get((d["today"] - dt.timedelta(days=13 - i)).isoformat(), 0)
        b.cells(SHADES[b.theme][lv], lv == 0, CELL, tx + i * 8 * U, ty + (24 if b.phone else 16))
    b.pixels(logs, fx, fy)
    if lit:
        b.cycle([(f, fx, fy) for f in frames], "f", .11)
    else:
        cx = fx + aw * U / 2
        b.add(f'<path stroke="{b.c["muted"]}" stroke-width="2" d="M{num(cx - 2)} {num(fy + ah * U * .5)}h2m4-8h2m-8-8h2m4-8h2m-8-8h2"/>')
    nw = b.text(str(d["streak"]), tx - 2, ty, PX, b.c["ink"], "pixel")
    b.text("day streak", tx + nw + 10, ty - 19 * (1.12 if b.phone else 1), 15 * b.k, b.c["ink"], "medium")
    b.text(f'longest {d["longest"]} days', tx + nw + 10, ty, 13 * b.k, b.c["muted"])


@lru_cache(maxsize=None)
def town(groups: str, w: int, night: bool):
    g, both = json.loads(groups), (int(WIDE // U), int(PHONE // U))
    now, later = (street.pictures(g, w, night, frame=f, widths=both) for f in (0, 1))
    return [(a, b, moves) for (a, moves), (b, _) in zip(now, later)]


def stack(b: Board, p: dict, x, y, w, gap) -> float:
    """The street with every tool's name on a sign. Where one street is too
    narrow for all buildings, each further one is a tile of its own."""
    css = {"window": "0%{opacity:0}61%{opacity:1}78%{opacity:0}", "bot": "0%{opacity:0}46%{opacity:1}49.5%{opacity:0}91%{opacity:1}94.5%{opacity:0}",
           "cat": "0%{opacity:0}30%{opacity:1}37%{opacity:0}44%{opacity:1}51%{opacity:0}", "star": "0%{opacity:0}50%{opacity:1}"}
    span, used, n, top = {"window": 17, "bot": 4.6, "cat": 6.4, "star": 3.4}, set(), 0, y
    for a, later, moves in town(json.dumps(p["stack"]), int(w // U), b.theme == "dark"):
        a = a.copy()
        H, W = a.shape
        for yy, i in ((0, 3), (1, 1), (2, 1)):                  # the tile's corners
            a[[yy, H - 1 - yy], :i] = a[[yy, H - 1 - yy], W - i:] = -1
        b.scene(a, COLOURS, x, y)
        for kind, mx, my, mw, mh in moves:
            s = (slice(max(my - 1, 0), my + mh + 2), slice(max(mx - 1, 0), mx + mw + 2))
            diff = np.where(later[s] != a[s], later[s], -1)
            if (diff >= 0).any():
                b.scene(diff, COLOURS, x + s[1].start * U, y + s[0].start * U, cls=f"mv {kind}{n}")
                b.style.append(f".{kind}{n}{{animation:{kind} {num(span[kind] + 1.7 * (n % 3))}s step-end {num(-2.3 * n)}s infinite}}")
                used.add(kind)
                n += 1
        b.tile(x, y, w, H * U, border_only=True)
        y += H * U + gap
    b.style.append(".mv{opacity:0}" + "".join(f"@keyframes {k}{{{v}}}" for k, v in css.items() if k in used)
                   + "@media(prefers-reduced-motion:reduce){.mv{animation:none!important}}")
    return y - gap - top


# languages: a row of toy blocks -------------------------------------------
BLOCKS = [SLATE, sp.GOLDEN, GREEN, RED, ORANGE, PAPER]


def block(rp, w=7, h=10):
    n, m = len(rp), len(rp) // 2
    a = np.full((h, w), rp[m])
    a[0, :], a[:, 0] = rp[min(m + 1, n - 1)], rp[min(m + 1, n - 1)]
    a[0, 0:3] = rp[n - 1]
    a[-1, :], a[:, -1] = rp[m - 1], rp[m - 1]
    a[-1, -3:] = rp[max(m - 2, 0)]
    for yy, xx in ((h - 2, w - 3), (h - 3, w - 2), (h - 2, w - 5)):
        a[yy, xx] = rp[m - 1]
    return a


def languages(b: Board, d: dict, skip: set, x, y, w, h=None) -> float:
    kept = {k: v for k, v in d["languages"].items() if k not in skip}
    total = sum(kept.values()) or 1
    top = [(k, v / total) for k, v in sorted(kept.items(), key=lambda kv: -kv[1]) if v / total >= .01][:len(BLOCKS)]
    pad, size, sq = b.pad, 14 * (1.26 if b.phone else 1), 18 * (1.15 if b.phone else 1)
    legend, lx, line = [], 0.0, 0
    for (name, share), rp in zip(top, BLOCKS):
        pct = f"{share * 100:.0f}%" if share >= .1 else f"{share * 100:.1f}%"
        lw = sq + measure(name, size, "medium") + 6 + measure(pct, size)
        if lx and lx + lw > w - 2 * pad:
            lx, line = 0.0, line + 1
        legend.append((name, pct, rp, lx, line))
        lx += lw + (16 if b.phone else 20)
    step = 24 * b.k
    need = 28 + 20 + 32 * b.k + step * line + 24
    h = h or need
    b.tile(x, y, w, h)
    oy = y + (h - need) / 2 + 28
    n = (int(w - 2 * pad) // U + 1) // 8
    raw = [share * n for _, share in top]
    counts = [max(int(r), 1) for r in raw]
    for i in sorted(range(len(raw)), key=lambda i: -(raw[i] - int(raw[i]))):
        if sum(counts) >= n:
            break
        counts[i] += 1
    row, k = blank(10, n * 8), 0
    for rp, c in zip(BLOCKS, counts):
        for _ in range(c):
            paste(row, block(rp), k * 8, 0)
            k += 1
    b.pixels(row, x + pad, round(oy / U) * U)
    for name, pct, rp, lx, ln in legend:
        ty = oy + 20 + 30 * b.k + step * ln
        b.pixels(block(rp, 6, 6), x + pad + lx, round((ty - 6 - size * .36) / U) * U)
        lw = b.text(name, x + pad + lx + sq, ty, size, b.c["ink"], "medium")
        b.text(pct, x + pad + lx + sq + lw + 6, ty, size, b.c["muted"])
    return h


def counts(b: Board, d: dict, x, y, w, h) -> None:
    b.tile(x, y, w, h)
    for i, (icon, value, label) in enumerate((("merge", d["prs"], "pull requests"), ("star", d["stars"], "star" if d["stars"] == 1 else "stars"))):
        ox = x + b.pad - 2 + i * (w * .54)
        a = pic(icon, 1.0 if b.phone else .82)
        s = 46 + (12 if b.phone else 0)
        b.pixels(a, round((ox + (22 if b.phone else 18) - a.shape[1]) / U) * U, round((y + h / 2 - a.shape[0]) / U) * U)
        b.text(f"{value:,}", ox + s, y + h / 2 + 7, PX if value < 100 or b.phone else PX / 2, b.c["ink"], "pixel")
        b.text(label, ox + s + 2, y + h / 2 + 7 + 20 * b.k, 13 * b.k, b.c["muted"])


# --------------------------------------------------------------------------
# Contribution graph and the snake
# --------------------------------------------------------------------------
CELL, PITCH = 6, 7


def square(col: str, theme: str, empty: bool, size: int = CELL):
    """One contribution square: flat colour, a lit edge, a dithered corner."""
    def shade(c, k):
        r = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
        r = [round(v + (255 - v) * k) if k > 0 else round(v * (1 + k)) for v in r]
        return "#" + "".join(f"{v:02x}" for v in r)
    full = np.ones((size, size), bool)
    full[[0, 0, -1, -1], [0, -1, 0, -1]] = False
    if empty:
        return [(col, full)]
    ys, xs = np.mgrid[0:size, 0:size]
    hi, lo = np.zeros_like(full), np.zeros_like(full)
    hi[0, 1:-1] = hi[1:-1, 0] = True
    reach = max(size // 2 - 1, 2)
    lo |= ((size - 1 - ys) + (size - 1 - xs) <= reach + 1) & ((xs + ys) % 2 == 0)
    lo[-1, 1:-1] = lo[1:-1, -1] = True
    lo &= full & ~hi
    dark = theme == "dark"
    return [(col, full), (shade(col, .20 if dark else .35), hi), (shade(col, -.20 if dark else -.12), lo)]


LONG = 8                   # squares the snake needs to disappear at the side


def follow(route, cells: dict):
    """The way of the classic contribution snake (see stats.py): the palest
    squares first, then the brighter ones, level by level."""
    if not route:
        return None
    (x0, y0), (x1, y1) = route[0], route[-1]
    seen = {tuple(c) for c in route}
    food = {c for c, lv in cells.items() if lv > 0}
    if len(food & seen) < .9 * len(food):                      # drawn for some other graph
        return None
    return [(x0 - k, y0) for k in range(LONG, 0, -1)] + [tuple(c) for c in route] + [(x1 - k, y1) for k in range(1, LONG + 1)]


def hunt(cells: dict, cols: int):
    """A way of our own, should the classic one be missing: always on to the
    nearest square of the palest level that is left."""
    left, pos = {c: lv for c, lv in cells.items() if lv > 0}, (0, -1)
    route = [(-k, -1) for k in range(LONG, -1, -1)]

    def nearest(level):
        seen, q = {pos: None}, deque([pos])
        while q:
            c = q.popleft()
            if left.get(c) == level:
                out = []
                while c != pos:
                    out.append(c)
                    c = seen[c]
                return out[::-1]
            for dx, dy in ((1, 0), (0, 1), (0, -1), (-1, 0)):
                nx = (c[0] + dx, c[1] + dy)
                if nx not in seen and 0 <= nx[0] < cols and 0 <= nx[1] < 7 and left.get(nx, 0) <= level:
                    seen[nx] = c
                    q.append(nx)
        return None

    level = 1
    while left:
        if level not in left.values():
            level += 1
            continue
        way = nearest(level)
        if way is None:                                        # walled in by brighter squares
            way = [min((c for c, lv in left.items() if lv == level), key=lambda c: abs(c[0] - pos[0]) + abs(c[1] - pos[1]))]
            x, y = pos
            tx, ty = way[0]
            way = [(x + (1 if tx > x else -1) * k, y) for k in range(1, abs(tx - x) + 1)] + [(tx, y + (1 if ty > y else -1) * k) for k in range(1, abs(ty - y) + 1)]
        for c in way:
            route.append(c)
            left.pop(c, None)
        pos = route[-1]
    step = 1 if pos[0] > cols / 2 else -1                      # leave through the nearest side
    while -LONG < pos[0] < cols + LONG:
        pos = (pos[0] + step, pos[1])
        route.append(pos)
    return route


G = {"b": "#418265", "c": "#74b086", "d": "#c0dfa6", "w": "#fffdf7", "k": "#0f1522", "r": "#d05646"}       # the snake: outline, skin, spots, eyes, tongue
SNAKE = {
    "h": ["..bbbbb....", ".bcccwwb...", "bccccwkcb..", "bcdcccccb..", "bcddccccbrr", "bcdcccccb..", "bccccwkcb..", ".bcccwwb...",
          "..bbbbb...."],
    "7": [".bbbbb.", "bccccbb", "bcddccb", "bcdccbb", "bccccbb", "bbcbbbb", ".bbbbb."],
    "6": [".bbbb.", "bcccbb", "bcdccb", "bccbcb", "bbccbb", ".bbbb."],
    "5": [".bbb.", "bccbb", "bcdcb", "bbcbb", ".bbb."],
    "3": [".b.", "bcb", ".b."],
}


def graph(b: Board, d: dict, x, y, w) -> float:
    """A year of days, always in one piece. Phones get the same drawing, only
    smaller, so that the whole year fits next to each other."""
    pad, today, levels, weeks = b.pad, d["today"], d["levels"], 53
    long = weeks * PITCH - 1                                    # art pixels from the first to the last week
    side, tag = (31, 12.5) if b.phone else (34, 12)             # room for the weekday names, size of all small names
    zoom = (w - 2 * pad - side) / long if b.phone else U        # size of one art pixel
    gx = x + pad + side + (0 if b.phone else round((w - 2 * pad - side - long * U) / 2 / U) * U)
    first = today - dt.timedelta(days=(today.weekday() + 1) % 7 + 7 * (weeks - 1))      # a Sunday
    cells = {}
    for i in range(weeks * 7):
        day = first + dt.timedelta(days=i)
        if day <= today:
            cells[(i // 7, i % 7)] = levels.get(day.isoformat(), 0)
    head = 62
    gy = y + head + 42
    h = round((head + 42 + (7 * PITCH - 1) * zoom + (60 if b.phone else 26)) / U) * U
    b.tile(x, y, w, h)
    nw = b.text(f'{d["year"]:,}', x + pad - 2, y + head, PX, b.c["ink"], "pixel")
    b.text("contributions", x + pad + nw + 10, y + head - 19 * (1.12 if b.phone else 1), 15 * b.k, b.c["ink"], "medium")
    b.text(f'{d.get("span", "in the last year")}, {d["all"]:,} all time', x + pad + nw + 10, y + head, 13 * b.k, b.c["muted"])
    last = -99
    for k in range(weeks - 2):
        day = first + dt.timedelta(days=7 * k)
        if day.day <= 7 and k * PITCH - last > 22:
            b.text(day.strftime("%b"), gx + k * PITCH * zoom, gy - 10, tag, b.c["muted"])
            last = k * PITCH
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        b.text(name, gx - (7 if b.phone else 10), gy + (r * PITCH + CELL / 2) * zoom + tag * .36, tag, b.c["muted"], anchor="end")

    for lv in range(5):
        b.defs[f"l{lv}"] = f'<g id="l{lv}">' + "".join(
            f'<path stroke="{c}" d="{strokes(m)}"/>' for c, m in square(SHADES[b.theme][lv], b.theme, lv == 0)) + "</g>"
    use = lambda lv, c, inner="": f'<use href="#l{lv}" x="{c[0] * PITCH}" y="{c[1] * PITCH}"' + (f">{inner}</use>" if inner else "/>")
    small = 12 * (1.3 if b.phone else 1)
    ly = y + (h - 24 if b.phone else head)                      # the key to the shades
    lx = b.w - (b.w - x - w) - pad - measure("More", small)
    b.text("More", lx, ly, small, b.c["muted"])
    lx = round((lx - 8 - 5 * PITCH * U) / U) * U
    b.add(f'<g transform="translate({num(lx)} {num(round((ly - 5 - small * .4) / U) * U)}) scale({U})">'
          + "".join(f'<use href="#l{lv}" x="{lv * PITCH}"/>' for lv in range(5)) + "</g>")
    b.text("Less", lx - 7, ly, small, b.c["muted"], anchor="end")

    route = follow(d.get("route"), cells) or hunt(cells, weeks)
    eaten = {}
    for k, c in enumerate(route):
        eaten.setdefault(c, k)
    path = squeeze("M" + "L".join(f"{num(c * PITCH + CELL / 2)} {num(r * PITCH + CELL / 2)}" for c, r in route))
    step = .1                                                   # seconds per square
    run = (len(route) - 1) * step
    dur = run + 1.6
    still = "".join(use(lv, c) for c, lv in cells.items() if lv)
    moving = "".join(use(lv, c, f'<animate attributeName="opacity" values="1;0" keyTimes="0;{eaten[c] * step / dur:.4f}" '
                                f'calcMode="discrete" dur="{num(dur)}s" repeatCount="indefinite"/>' if c in eaten else "") for c, lv in cells.items() if lv)
    b.defs["way"] = f'<path id="way" d="{path}"/>'
    for k, rows in SNAKE.items():
        rh, rw = len(rows), len(rows[0])
        layers = "".join(f'<path stroke="{col}" d="{strokes(np.array([[ch == key for ch in r] for r in rows]))}"/>'
                         for key, col in G.items() if any(key in r for r in rows))
        b.defs[f"sn-{k}"] = f'<g id="sn-{k}"><g transform="translate({num(-(4.5 if k == "h" else rw / 2))} {num(-rh / 2)})">{layers}</g></g>'
    frac, seg = run / dur, ""
    body = "7776653"                                            # four squares long, like the classic
    for i in range(len(body), -1, -1):
        k = body[i - 1] if i else "h"
        seg += (f'<use href="#sn-{k}"><animateMotion dur="{num(dur)}s" begin="{num(i * .06 - dur) if i else 0}s" repeatCount="indefinite" '
                f'calcMode="linear" keyPoints="0;1;1" keyTimes="0;{frac:.4f};1"{"" if i else " rotate=" + chr(34) + "auto" + chr(34)}>'
                f'<mpath href="#way"/></animateMotion></use>')
    b.defs["gc"] = (f'<clipPath id="gc"><rect x="{num((x + U - gx) / zoom)}" y="-9" width="{num((w - 2 * U) / zoom)}" '
                    f'height="{7 * PITCH + 18}"/></clipPath>')
    b.add(f'<g transform="translate({num(gx)} {num(gy)}) scale({zoom:.4f})" clip-path="url(#gc)">{"".join(use(0, c) for c in cells)}'
          f'<g class="st">{still}</g><g class="mo">{moving}{seg}</g></g>')
    b.style.append(".st{display:none}@media(prefers-reduced-motion:reduce){.st{display:inline}.mo{display:none}}")
    return h


def squeeze(path: str) -> str:
    """Join steps in the same direction and write them relative to the last."""
    out = []
    for sub in path[1:].split("M"):
        pts = [tuple(map(float, q.split())) for q in sub.split("L")]
        keep = [pts[0]] + [q for p, q, r in zip(pts, pts[1:], pts[2:]) if not (p[0] == q[0] == r[0] or p[1] == q[1] == r[1])
                           or (q[0] - p[0]) * (r[0] - q[0]) + (q[1] - p[1]) * (r[1] - q[1]) < 0] + pts[-1:]
        s = f"M{num(keep[0][0])} {num(keep[0][1])}"
        for p, q in zip(keep, keep[1:]):
            s += f"h{num(q[0] - p[0])}" if p[1] == q[1] else f"v{num(q[1] - p[1])}"
        out.append(s)
    return "".join(out)


# --------------------------------------------------------------------------
# Layouts
# --------------------------------------------------------------------------

def alt(p: dict, d: dict) -> str:
    return " ".join([*p["hero"]["lead"], *p["hero"]["text"], *(f'{r["label"]}: {r["value"]}.' for r in p["now"]),
                     *(f'{g["name"]}: {", ".join(g["items"])}.' for g in p["stack"]),
                     f'{d["streak"]} day streak, longest {d["longest"]} days. {d["year"]:,} contributions {d.get("span", "in the last year")}. '
                     f'{d["prs"]} pull requests, {d["stars"]} stars.'])


def wide(p: dict, d: dict, theme: str) -> Board:
    w, gap, side = WIDE, 12, 272
    b = Board(w, 0, alt(p, d), theme)
    skip = set(p.get("stats", {}).get("skip_languages", []))
    main, y = w - side - gap, 0.0
    y += hero(b, p, 0, y, w) + gap
    h = now(b, p, 0, y, main, 268)
    streak(b, d, main + gap, y, side, h)
    y += h + gap
    y += stack(b, p, 0, y, w, gap) + gap
    h = languages(b, d, skip, 0, y, main)
    counts(b, d, main + gap, y, side, h)
    y += h + gap
    b.h = y + graph(b, d, 0, y, w) + FOOT
    return b


def tall(p: dict, d: dict, theme: str) -> Board:
    """The same tiles in the same order, for phones."""
    w, gap = PHONE, 14
    b = Board(w, 0, alt(p, d), theme, phone=True)
    skip = set(p.get("stats", {}).get("skip_languages", []))
    y = 0.0
    y += hero(b, p, 0, y, w) + gap
    y += now(b, p, 0, y, w) + gap
    streak(b, d, 0, y, w, 206)
    y += 206 + gap
    y += stack(b, p, 0, y, w, gap) + gap
    y += languages(b, d, skip, 0, y, w) + gap
    counts(b, d, 0, y, w, 118)
    y += 118 + gap
    b.h = y + graph(b, d, 0, y, w) + FOOT
    return b


# The tiles below the board are links, so each is an image of its own ----------

def contact(p: dict, theme: str, w: float, tile_w: float, phone=False) -> Board:
    c, h = p["contact"], 196 if phone else 164
    b = Board(w, h + (FOOT if phone else 0), f'{c["title"]} {c["note"]} {c["email"]}', theme, phone)
    b.tile(0, 0, tile_w, h)
    b.pixels(box_art(124, h // U - 2), tile_w - U - 124 * U, U)
    x = b.pad if phone else 30
    lines = wrap(c["title"], 225, 25, "medium") if phone else [c["title"]]
    y = 58
    for line in lines:
        b.text(line, x, y, 25 if phone else 21, b.c["ink"], "medium")
        y += 32 if phone else 25
    b.text(c["note"], x, y + (0 if phone else 1), 15 * b.k, b.c["muted"])
    size = 15 * b.k
    while phone and measure(c["email"], size, "medium") > 238:
        size -= .25
    b.text(c["email"], x, h - (28 if phone else 30), size, b.c["ink"], "medium")
    return b


@lru_cache(maxsize=None)
def box_art(w: int, h: int):
    return sp.letterbox_art(w, h, .90, (-w / 2 / .9 + 45, 7 - (h - 80) / 1.8, 0))


@lru_cache(maxsize=None)
def owl_art(w: int, h: int):
    return sp.owl_layers(w, h, .72, (-w / 2 / .72 + 50, 9 + (h - 80) / 1.44, 0), (w - 36, 38 + h - 80, 31))


def portfolio(p: dict, theme: str, w: float, tile_w: float, phone=False) -> Board:
    c, h = p["portfolio"], 196 if phone else 164
    b = Board(w, h, f'{c["title"]}: {" ".join(c["note"])}', theme, phone)
    x0 = w - tile_w
    b.tile(x0, 0, tile_w, h)
    L = owl_art(int(tile_w // U) - 2, h // U - 2)
    for k in ("moon", "owl"):
        b.pixels(L[k], x0 + U, U)
    b.pixels(L["blink"], x0 + U, U, cls="bl")
    b.style.append(".bl{opacity:0;animation:bl 5.2s step-end infinite}@keyframes bl{0%{opacity:0}46%{opacity:1}49%{opacity:0}"
                   "93%{opacity:1}96%{opacity:0}}@media(prefers-reduced-motion:reduce){.bl{animation:none}}")
    b.text(c["title"], x0 + b.pad, 62 if phone else 52, 25 if phone else 19, b.c["ink"], "medium")
    for i, line in enumerate(c["note"]):
        b.text(line, x0 + b.pad, (92 if phone else 76) + 19 * b.k * i, 13.5 * b.k, b.c["muted"])
    return b


@lru_cache(maxsize=None)
def mug_art(phone: bool):
    # on phones the picture is on the right, so the handle points to the words
    return sp.mug_layers(100, 50, -1, (31, 27), (-46, 200)) if phone else sp.mug_layers(120, 60, 1, (50, 12), (-200, 66))


def coffee(p: dict, theme: str, w: float, phone=False) -> Board:
    """A mug, a few words and a button, across the full width. The empty
    space at the top belongs to the gap between this tile and the one above."""
    c, h = p["coffee"], 196 if phone else 176
    b = Board(w, FOOT + h, f'{c["title"]} {c["note"]} {c["button"]}', theme, phone)
    b.tile(0, FOOT, w, h)
    L = mug_art(phone)
    x, y = w - U - L["still"].shape[1] * U if phone else U, FOOT + h - U - sp.MUG_H * U
    b.pixels(L["still"], x, y, tone=False)
    b.cycle([(f, x, y) for f in L["steam"]], "s", .17)
    size, small = (25, 15 * K) if phone else (21, 15)
    title, note = wrap(c["title"], 236, size, "medium"), wrap(c["note"], 236, small)
    block = 1.28 * size * len(title) + 1.4 * small * len(note)
    x, y = (b.pad, FOOT + 50) if phone else (300, FOOT + (h - block) / 2 + size * .95)
    for line in title:
        b.text(line, x, y, size, b.c["ink"], "medium")
        y += 1.28 * size
    for line in note:
        b.text(line, x, y, small, b.c["muted"])
        y += 1.4 * small
    a = sp.key(c["button"], sp.GOLDEN, INK, 7 * len(c["button"]) + (12 if phone else 21))
    b.pixels(a, b.pad if phone else w - 30 - a.shape[1] * U, FOOT + (h - 30 - a.shape[0] * U if phone else (h - a.shape[0] * U) / 2), tone=False)
    return b


def views(n: int, theme: str) -> Board:
    """How often the profile was visited, on a small sign of its own."""
    number, label = f"{n:,}", "profile view" if n == 1 else "profile views"
    nw, lw, h = measure(number, PX / 2, "pixel"), measure(label, 14), 38
    w = round((18 + nw + 9 + lw + 18) / U) * U
    b = Board(w, h, f"{number} {label}", theme)
    b.tile(0, 0, w, h)
    b.text(number, 18, 28, PX / 2, b.c["ink"], "pixel")
    b.text(label, 18 + nw + 9, 28, 14, b.c["muted"])
    return b


def draw(data: dict, out: Path) -> None:
    with open(ROOT / "profile.toml", "rb") as fh:
        p = tomllib.load(fh)
    for theme in ("dark", "light"):
        wide(p, data, theme).save(out / f"board-{theme}.svg")
        tall(p, data, theme).save(out / f"board-mobile-{theme}.svg")
        # side by side these two fill the row exactly: 550 + 278 = 828
        contact(p, theme, 550, 544).save(out / f"contact-{theme}.svg")
        contact(p, theme, PHONE, PHONE, phone=True).save(out / f"contact-mobile-{theme}.svg")
        portfolio(p, theme, 278, 272).save(out / f"portfolio-{theme}.svg")
        portfolio(p, theme, PHONE, PHONE, phone=True).save(out / f"portfolio-mobile-{theme}.svg")
        coffee(p, theme, WIDE).save(out / f"coffee-{theme}.svg")
        coffee(p, theme, PHONE, phone=True).save(out / f"coffee-mobile-{theme}.svg")
        views(p.get("stats", {}).get("views_before", 0) + data.get("views", 0), theme).save(out / f"views-{theme}.svg")
