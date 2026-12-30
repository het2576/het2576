"""The stack as a street: one building per group, one lit sign per tool.

Everything follows from the words in profile.toml. The signs of a group are
packed into rows, the rows decide how wide and how tall its building gets, and
buildings that do not fit next to each other go to a second street; that is
what phones get. GitHub's dark mode shows the street at night, light mode by
day.
"""
from __future__ import annotations

from functools import lru_cache
from itertools import combinations

import numpy as np

from engine import BAYER
from stage import KEEP, Stage, letters, mix, rgb, to_palette, width

NOON = False                       # set while drawing the street by day

NIGHT = dict(sky=("#151b23", "#16263c", "#1d3550", "#27486a", "#34607f"), far=("#16263c", "#101b2c"), pave="#4c617e",
             road="#16263c", amb=(.33, .37, .47), gain=.62, haze=.06, lift=1.0, roof="#ffb161")
DAY = dict(sky=("#f6f8fa", "#eef3f8", "#e3ebf4", "#d6e3ef", "#c0d4e6"), far=("#c0d4e6", "#aebfd3"),
           amb=(1.20, 1.18, 1.14), gain=.05, haze=0.0, lift=1.42, roof="#97322a")


# ---------------------------------------------------------------- town planning
SIGN_H, LINE, R = 15, 10, 13       # height of a sign, what a second line adds, radius of the round signs
ROW, COL, EDGE = 7, 4, 3           # space between two rows, between two signs, between a sign and the corner
HEAD, FOOT = 11, 7                 # wall above the first row and below the last one
ENOUGH = 135                       # rows of signs may get this tall before a building is made wider

HOUSES = [  # what the wall is made of, its colour, the woodwork, height of the ground floor, awnings, what the shops sell
    (("brick", "#6f4a38"), "#3d2419", 36, ("slate",), ("books",)),
    (("siding", "#43566f"), "#24324a", 39, ("rust",), ("screens",)),
    (("brick", "#63443a"), "#33201a", 35, ("green",), ("drums",)),
    (("brick", "#3c4d69"), "#22304a", 38, ("rust", "slate"), ("bot", "tools")),
    (("siding", "#74523f"), "#3d2419", 35, ("slate",), ("frames",)),
    (("tiles", "#43566f"), "#24324a", 38, ("green",), ("racks",))]


@lru_cache(maxsize=None)
def lines_of(name: str) -> tuple:
    """Long names go on two lines."""
    if len(name) < 12 or " " not in name:
        return (name,)
    words = name.split()
    k = min(range(1, len(words)), key=lambda k: abs(len(" ".join(words[:k])) - len(" ".join(words[k:]))))
    return " ".join(words[:k]), " ".join(words[k:])


def is_round(name):
    return len(name) <= 3


def size_of(name):
    if is_round(name):
        return 2 * R + 1, 2 * R + 1
    ls = lines_of(name)
    return max(map(width, ls)) + 8, SIGN_H + LINE * (len(ls) - 1)


def pack(items, room):
    """Rows of signs that fit into the given width: the widest signs first,
    each into the first row with space for it, then back in reading order."""
    rows = []
    for i in sorted(range(len(items)), key=lambda i: -size_of(items[i])[0]):
        w = size_of(items[i])[0]
        for r in rows:
            if r[0] + COL + w <= room:
                r[0] += COL + w
                r[1].append(i)
                break
        else:
            rows.append([w, [i]])
    return [[items[i] for i in sorted(r[1])] for r in sorted(rows, key=lambda r: min(r[1]))]


def tall(rows):
    return sum(max(size_of(t)[1] for t in r) for r in rows) + ROW * (len(rows) - 1)


def title_of(g, w):
    """The group's name on the roof, on two lines if one is too wide."""
    n = g["name"]
    return (n,) if width(n) + 4 <= w or " " not in n else lines_of(n)


def least(g):
    """The narrowest a building can be."""
    n = g["name"]
    return max([size_of(t)[0] + 2 * EDGE for t in g["items"]] + [width(l) + 4 for l in (lines_of(n) if " " in n else (n,))] + [46])


def share(groups, W):
    """Widths for the buildings of one street: whoever is tallest gets more
    room, as long as that saves a row of signs; what is left goes to all."""
    ws = [least(g) for g in groups]
    while True:
        hs = [tall(pack(g["items"], w - 2 * EDGE)) for g, w in zip(groups, ws)]
        k = int(np.argmax(hs))
        wider = next((w for w in range(ws[k] + 1, W - sum(ws) + ws[k] + 1) if tall(pack(groups[k]["items"], w - 2 * EDGE)) < hs[k]), None)
        if hs[k] <= ENOUGH or not wider:
            break
        ws[k] = wider
    most = [max(sum(size_of(t)[0] + COL for t in g["items"]) + 60, w) for g, w in zip(groups, ws)]
    spare = W - sum(ws)
    while spare > 0 and any(w < m for w, m in zip(ws, most)):
        for k in range(len(ws)):
            if spare > 0 and ws[k] < most[k]:
                ws[k], spare = ws[k] + 1, spare - 1
    return ws


def plan(groups, W):
    """All buildings, street by street. A street more is worth it when the
    buildings do not fit, or would get far too tall."""
    n, best = len(groups), None
    for k in range(1, n + 1):
        for cuts in combinations(range(1, n), k - 1):
            at = (0, *cuts, n)
            parts = [groups[a:b] for a, b in zip(at, at[1:])]
            if k < n and any(sum(map(least, p)) > W - 2 for p in parts):
                continue
            ws = [share(p, W - 2) for p in parts]
            hs = [max(tall(pack(g["items"], w - 2 * EDGE)) for g, w in zip(p, s)) for p, s in zip(parts, ws)]
            room = [1 - sum(map(least, p)) / W for p in parts]  # streets should be filled alike
            score = sum(h + 110 + h * h / 400 + 150 * r * r for h, r in zip(hs, room))
            if best is None or score < best[0]:
                best = score, parts, ws
    streets, i = [], 0
    for p, ws in zip(*best[1:]):
        s, gap = [], max(W - 2 - sum(ws), 0) / (len(ws) + 1)  # rarely: too few signs to fill the street
        x = 1 + gap
        for g, w in zip(p, ws):
            s.append(building(g, i, int(x), w))
            x, i = x + w + gap, i + 1
        streets.append(s)
    return streets


def building(g, i, x, w):
    """One building: every sign with its place, measured from the roof."""
    rows, room = pack(g["items"], w - 2 * EDGE), w - 2 * EDGE
    ground = HOUSES[i % len(HOUSES)][2]
    signs, panes, y = [], [], HEAD
    for n, r in enumerate(rows):
        if n % 2 and len(r) == 2:                              # like bricks: long ones left and right in turn
            r = r[::-1]
        ws, h = [size_of(t)[0] for t in r], max(size_of(t)[1] for t in r)
        free = room - sum(ws) - COL * (len(r) - 1)
        left = 0
        if len(r) == 1 and free >= 17:                         # room for a window next to it
            pw = min(max(free - 8, 10), 13)
            px = (free - pw) // 2
            at = x + EDGE + (px if n % 2 else ws[0] + px)
            many = free >= 44
            if many:                                           # or for two
                at, step = x + EDGE + (0 if n % 2 else ws[0]) + free // 4 - 5, free // 2
                panes += [(at, y + (h - 14) // 2, 11, 14), (at + step, y + (h - 14) // 2, 11, 14)]
            else:
                panes.append((at, y + (h - 14) // 2, pw, 14))
            left = free if n % 2 else 0
        elif len(r) == 1:
            left = free // 2 if free < 8 else (free - 1 if n % 2 else 1)
        gap = COL
        if len(r) > 1:
            gap += min(free // (len(r) + 1), 12)
            left = (room - sum(ws) - gap * (len(r) - 1)) // 2
            if left >= 27:                                     # windows at both ends of a short row
                at = left // 2 - 5
                panes += [(x + EDGE + at, y + (h - 14) // 2, 11, 14), (x + w - EDGE - at - 11, y + (h - 14) // 2, 11, 14)]
        sx = x + EDGE + left
        for t, sw in zip(r, ws):
            sh = size_of(t)[1]
            signs.append([t, sx, y + (h - sh) // 2, sw, sh])
            sx += sw + gap
        y += h + ROW
    y -= ROW
    studio = None
    if y - HEAD < 45:                                          # few signs: a big window fills the floor below
        studio = (x + 7, y + ROW + 1, w - 14, 27)
        y += ROW + 29
    return dict(name=title_of(g, w), i=i, x=x, w=w, signs=signs, panes=panes, studio=studio, ground=ground, h=y + FOOT + ground)


# ---------------------------------------------------------------- which sign gets which look
SHARE = {"cream": .32, "blue": .25, "amber": .25, "orange": .18}


def paint(plans) -> dict:
    """A look for every tool. Neighbours differ, also across two buildings
    and in every one of the given plans (laptop and phone), and no look is
    used too often."""
    names = list(dict.fromkeys(sg[0] for streets in plans for s in streets for b in s for sg in b["signs"]))
    n, at = len(names), {t: k for k, t in enumerate(names)}
    near, wall = np.zeros((n, n)), np.zeros((n, len(SHARE)))
    for streets in plans:
        for s in streets:
            ground = max(b["h"] for b in s)
            boxes = [(at[t], x, ground - b["h"] + y, w, h, b["i"]) for b in s for t, x, y, w, h in b["signs"]]
            for k, x, y, w, h, i in boxes:
                wall[k, list(SHARE).index("blue" if i % 2 else "orange")] = .15     # blue on a blue wall stands out less
                for q, x1, y1, w1, h1, _ in boxes:
                    if k != q:
                        gap = np.hypot(max(x1 - x - w, x - x1 - w1, 0), max(y1 - y - h, y - y1 - h1, 0))
                        near[k, q] = max(near[k, q], np.exp(-gap / 9))
    share, r, best = np.array(list(SHARE.values())), np.random.RandomState(3), None
    for _ in range(150):                                        # many starts, each improved sign by sign
        look = r.choice(len(share), n, p=share / share.sum())
        for _ in range(12):
            before = look.copy()
            for k in r.permutation(n):
                same = 1.6 * np.array([near[k, look == f].sum() for f in range(len(share))])
                used = np.bincount(np.delete(look, k), minlength=len(share)) / n - share
                look[k] = (same + 1.5 * used + wall[k]).argmin()
            if (look == before).all():
                break
        eye = look[:, None] == look[None]
        cost = .8 * (near * eye).sum() + wall[np.arange(n), look].sum() + 3 * n * ((np.bincount(look, minlength=len(share)) / n - share) ** 2).sum()
        if best is None or cost < best[0] - 1e-9:
            best = cost, look.copy()
    return {t: list(SHARE)[best[1][k]] for t, k in at.items()}


# ---------------------------------------------------------------- walls
def wall(st, x, y, w, h, kind, base):
    s = st.rect(x, y, w, h, base)
    ys, xs = np.mgrid[0:h, 0:w]
    k = np.ones((h, w))
    r = st.rng
    if kind == "brick":
        row = ys // 4
        off = (row % 2) * 4
        tint = r.uniform(.92, 1.08, (h // 4 + 1, w // 8 + 3))
        k = tint[row, (xs + off) // 8]
        k = np.where((ys % 4 == 3) | ((xs + off) % 8 == 7), .80, k)
    elif kind == "siding":
        k = np.where(ys % 5 == 4, .78, np.where(ys % 5 == 0, 1.08, 1.0))
        k = np.where((xs + (ys // 5) * 17) % 37 == 0, k * .85, k)
    elif kind == "tiles":
        k = np.where((ys % 6 == 5) | (xs % 6 == 5), .86, r.uniform(.96, 1.05, (h // 6 + 1, w // 6 + 1))[ys // 6, xs // 6])
    st.alb[s] = np.clip(st.alb[s] * k[:s[0].stop - s[0].start, :s[1].stop - s[1].start, None], 0, 1)
    st.shade(x, y, 1, h, 1.3)
    st.shade(x + w - 2, y, 1, h, .70)
    st.shade(x + w - 1, y, 1, h, .45)


def cornice(st, x, y, w, warm):
    lit, body, low = (("#8f5f49", "#573d33", "#24140d"), ("#546a8b", "#34455f", "#101b2c"))[not warm] if not NOON else \
        (("#ddb07d", "#a8735a", "#623b28"), ("#aebfd3", "#667fa7", "#34455f"))[not warm]
    st.rect(x - 1, y, w + 2, 1, lit, KEEP)
    st.rect(x - 1, y + 1, w + 2, 2, body, KEEP)
    st.rect(x - 1, y + 3, w + 2, 1, low, KEEP)
    for i in range(int(x) + 2, int(x + w) - 2, 5):
        st.rect(i, y + 4, 2, 2, body, KEEP)
    st.shade(x, y + 6, w, 3, .62)


def window(st, x, y, w=11, h=14, lit=True, frame="#3d2419", seed=0):
    st.rect(x - 1, y - 1, w + 2, h + 2, frame)
    st.rect(x - 2, y + h + 1, w + 4, 1, mix(frame, "#fffdf7", .3))
    st.shade(x - 2, y + h + 2, w + 4, 1, .6)
    if lit and not NOON:
        st.rect(x, y, w, h, "#8a4a1a", .45)
        st.rect(x + 1, y, w - 2, h // 2, "#cc7a26", .5)
        c = ("#7c3015", "#275646", "#5b1c19", "#1f5a68")[seed % 4]
        st.rect(x, y, 2, h, c, .5)
        st.rect(x + w - 2, y, 2, h, c, .5)
    else:
        st.rect(x, y, w, h, "#768dab" if NOON else "#1d3550")
        for i in range(h):
            for d in (0, 1, 4):
                xx = x + (w - 2 - i + d) % (w + 6)
                if x <= xx < x + w:
                    st.dots([(xx, y + i)], "#c9ece2" if NOON else "#34607f")
    st.rect(x + w // 2, y, 1, h, frame)
    st.rect(x, y + h // 2, w, 1, frame)


# ---------------------------------------------------------------- signs
FACE = {  # frame, border top, border bottom, panel, letters, light of border and panel, do the letters shine
    "cream": ("#24140d", "#fffdf7", "#ddb07d", "#f7efdf", "#24140d", .97, .97, 0),
    "orange": ("#24140d", "#ffb161", "#b84f1f", "#e87e35", "#24140d", 1.0, 1.0, 0),
    "amber": ("#070c15", "#ffb161", "#e87e35", "#1a2333", "#ffe1ab", 1.0, .7, 1),
    "blue": ("#070c15", "#e3ebf4", "#768dab", "#2f3e57", "#fffdf7", .92, .95, 1)}


def inner(m):
    p = np.pad(m, 1)
    return m & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]


def cast(st, m, x, y, k=.5):
    """Shadow of a sign on the wall."""
    s = st.clip(x, y, m.shape[1], m.shape[0])
    st.alb[s] *= np.where(m[s[0].start - int(y):s[0].stop - int(y), s[1].start - int(x):s[1].stop - int(x)], k, 1)[..., None]


def sign(st, x, y, w, h, name, face):
    ys, xs = np.mgrid[0:h, 0:w]
    if is_round(name):
        m = np.hypot(xs - R, ys - R) <= R + .3
    else:
        dx, dy = np.minimum(xs, w - 1 - xs), np.minimum(ys, h - 1 - ys)
        m = ~((dx + dy < 2) | ((dx == 0) & (dy == 2)) | ((dx == 2) & (dy == 0)))
    frame, top, low, fill, ink, g1, g2, shine = FACE[face]
    cast(st, m, x + 1, y + 2)
    st.mask(m, x, y, frame)
    f = inner(m)
    st.mask(f & (ys < h / 2), x, y, top, g1)
    st.mask(f & (ys >= h / 2), x, y, low, g1)
    st.mask(inner(f), x, y, fill, g2)
    if is_round(name):
        st.word(name, x + R - width(name) // 2, y + R + 4, ink, shine)
        return
    for i, t in enumerate(lines_of(name)):
        st.word(t, x + (w - width(t)) // 2, y + 11 + LINE * i, ink, shine)


def roof_letters(st, cx, y, lines, col):
    """The group's name, standing on the roof."""
    w = max(map(width, lines))
    x = int(cx - w / 2)
    st.rect(x - 2, y - 1, w + 4, 1, "#4c617e")
    for i in range(x, x + w + 1, 8):
        st.rect(i, y, 1, 1, "#4c617e")
    for k, t in enumerate(lines[::-1]):
        m, up = letters(t)
        st.mask(m, int(cx - width(t) / 2), y - 3 - 12 * k - up, col, 1.0)


# ---------------------------------------------------------------- shops
CLOTH = {  # two stripes, each: lit edge, cloth, hanging edge; first by night, then by day
    "rust": ((("#b84f1f", "#7c3015", "#4a1c0f"), ("#e87e35", "#b84f1f", "#7c3015")), (("#e87e35", "#b84f1f", "#7c3015"), ("#fffdf7", "#f7efdf", "#ddb07d"))),
    "slate": ((("#4c617e", "#2f3e57", "#1a2333"), ("#768dab", "#4c617e", "#2f3e57")), (("#768dab", "#4c617e", "#2f3e57"), ("#fffdf7", "#e3ebf4", "#aebfd3"))),
    "green": ((("#275646", "#16352c", "#10251f"), ("#418265", "#275646", "#16352c")), (("#418265", "#275646", "#16352c"), ("#fffdf7", "#f7efdf", "#c0ad97")))}


def awning(st, x, y, w, cloth, h=10):
    pair = CLOTH[cloth][NOON]
    for i in range(w):
        lit, body, low = pair[(i // 6) % 2]
        st.rect(x + i, y, 1, 1, lit, KEEP)
        st.rect(x + i, y + 1, 1, h - 5, body, KEEP)
        st.rect(x + i, y + h - 4, 1, 1, "#24140d", KEEP)
        st.rect(x + i, y + h - 3, 1, 1 if i % 6 in (0, 5) else 3, low, KEEP)


def shop(st, x, w, gy, h, warm, cloth, kind, door_left):
    """The ground floor: ledge, awning, a window and a door."""
    if warm:
        ledge, body, dark, sill = ("#c78a67", "#3d2419", "#24140d", "#8c5938") if NOON else ("#8f5f49", "#2a1e1d", "#24140d", "#573d33")
    else:
        ledge, body, dark, sill = ("#8ea7c4", "#2f3e57", "#1a2333", "#667fa7") if NOON else ("#546a8b", "#1a2333", "#101b2c", "#3f526f")
    y = gy - h
    st.rect(x, y, w, h, body, KEEP)
    st.rect(x, y, w, 1, ledge, KEEP)
    st.rect(x, y + 3, w, 1, "#070c15", KEEP)
    top, dw = y + 13, 14
    st.rect(x + w - 1, y + 1, 1, h - 1, dark, KEEP)
    dx = x + 4 if door_left else x + w - dw - 4
    wx, ww = (dx + dw + 3 if door_left else x + 4), w - dw - 11
    # door
    wood, panel = ("#8c5938", "#623b28") if NOON else ("#573d33", "#372723")
    st.rect(dx, top, dw, gy - top, "#24140d", KEEP)
    st.rect(dx + 1, top + 1, dw - 2, gy - top - 1, wood, KEEP)
    st.rect(dx + 3, top + 2, dw - 6, 11, "#f7a93d", .72)
    st.rect(dx + 3, top + 2, dw - 6, 2, "#cc7a26", .5)
    st.rect(dx + dw // 2, top + 2, 1, 11, wood, KEEP)
    st.rect(dx + 3, gy - 7, dw - 6, 5, panel, KEEP)
    st.dots([(dx + (dw - 3 if door_left else 2), top + 14)], "#fff0bd", 1)
    # window
    st.rect(wx, top, ww, gy - top - 6, "#24140d", KEEP)
    gx, gyy, gw, gh = wx + 1, top + 1, ww - 2, gy - top - 8
    st.rect(gx, gyy, gw, gh, "#f7a93d", .72)
    st.rect(gx, gyy, gw, 2, "#cc7a26", .5)                      # shadow of the awning
    goods(st, gx, gyy, gw, gh, kind)
    st.rect(wx - 1, gy - 6, ww + 2, 1, sill, KEEP)
    for i in range(wx + 1, wx + ww - 8, 11):                    # panels under it
        st.rect(i, gy - 4, 9, 2, dark, KEEP)
    st.rect(x, gy - 1, w, 1, dark, KEEP)
    awning(st, x + 1, y + 4, w - 2, cloth)


def goods(st, x, y, w, h, kind):
    r = np.random.RandomState(len(kind) * 7)
    if kind == "books":
        for sy in (h // 2, h - 1):
            st.rect(x, y + sy, w, 1, "#3d2419", KEEP)
            i = 1
            while i < w - 2:
                bw, bh = r.randint(1, 3), r.randint(4, h // 2 - 1)
                st.rect(x + i, y + sy - bh, bw, bh, ["#97322a", "#275646", "#1f5a68", "#7c3015", "#2f3e57", "#e4d6bf"][r.randint(6)], .25)
                i += bw + (1 if r.rand() < .2 else 0)
    elif kind == "screens":
        n = max((w - 2) // 17, 1)
        for k in range(n):
            i = x + (w - 17 * n + 3) // 2 + 17 * k
            st.rect(i, y + 3, 14, 9, "#24140d", KEEP)
            st.rect(i + 1, y + 4, 12, 7, "#16263c", .8)
            c = ("#e87e35", "#7fc4c0", "#ffd074")[k % 3]
            if k % 2:
                st.rect(i + 2, y + 5, 10, 1, "#aebfd3", .9)
                for q in range(3):
                    st.rect(i + 2 + 4 * q, y + 7, 2, 3, c, .9)
            else:
                st.rect(i + 2, y + 5, 2, 5, c, .9)
                st.rect(i + 5, y + 5, 7, 2, "#aebfd3", .9)
                st.rect(i + 5, y + 8, 4, 2, c, .9)
            st.rect(i + 6, y + 12, 2, 1, "#24140d", KEEP)
        st.rect(x, y + 13, w, h - 13, "#623b28", KEEP)
    elif kind == "racks":
        for i in range(1, w - 8, 11):
            st.rect(x + i, y + 3, 9, h - 3, "#1a2333", KEEP)
            for j in range(5, h - 1, 3):
                st.rect(x + i + 1, y + j, 7, 2, "#2f3e57", KEEP)
                st.dots([(x + i + 2, y + j)], ["#74b086", "#7fc4c0", "#ffb161"][r.randint(3)], 1)
                st.dots([(x + i + 4, y + j)], ["#74b086", "#1a2333"][r.randint(2)], 1)
    elif kind == "drums":
        n = max((w - 1) // 13, 1)
        for k in range(n):
            i, top = x + (w - 13 * n + 3) // 2 + 13 * k, y + (3, 5, 2, 4)[k % 4]
            c = ("#275646", "#1f5a68", "#7c3015")[k % 3]
            hi = ("#74b086", "#7fc4c0", "#ffb161")[k % 3]
            st.rect(i, top + 1, 10, y + h - top - 1, c, .35)
            st.rect(i + 1, top + 1, 1, y + h - top - 1, mix(c, hi, .5), .5)
            st.rect(i + 1, top, 8, 2, hi, .7)
            for j in range(top + 5, y + h, 4):
                st.rect(i, j, 10, 1, mix(c, "#070c15", .55), KEEP)
    elif kind == "frames":
        for i, c in zip(range(2, w - 9, 12), ("#b84f1f", "#1f5a68", "#275646", "#97322a", "#2f3e57")):
            st.rect(x + i, y + 3, 10, 9, "#3d2419", KEEP)
            st.rect(x + i + 1, y + 4, 8, 7, "#f7efdf", .8)
            st.rect(x + i + 2, y + 8, 6, 2, c, .7)
            st.rect(x + i + 5, y + 5, 2, 2, "#e87e35", .8)
    elif kind == "tools":
        st.rect(x + 1, y + 2, w - 2, 1, "#3d2419", KEEP)
        for i, t in zip(range(3, w - 5, 8), "hwshws"):
            if t == "h":
                st.rect(x + i, y + 3, 5, 3, "#2f3e57", KEEP); st.rect(x + i + 2, y + 6, 1, 7, "#623b28", KEEP)
            elif t == "w":
                st.rect(x + i + 1, y + 3, 2, 10, "#4c617e", KEEP); st.rect(x + i, y + 3, 4, 2, "#4c617e", KEEP); st.rect(x + i, y + 11, 4, 2, "#4c617e", KEEP)
            else:
                st.rect(x + i + 1, y + 3, 2, 5, "#97322a", KEEP); st.rect(x + i + 1, y + 8, 1, 5, "#4c617e", KEEP)
    elif kind == "bot":
        cx = x + w // 4 + 2
        st.rect(cx - 7, y + 4, 14, 9, "#f7efdf", .85)
        st.rect(cx - 6, y + 3, 12, 1, "#fffdf7", .85)
        st.rect(cx - 5, y + 6, 10, 5, "#0f1522", KEEP)
        st.rect(cx - 3, y + 7, 2, 3, "#ffb161", 1); st.rect(cx + 2, y + 7, 2, 3, "#ffb161", 1)
        st.rect(cx, y + 1, 1, 2, "#4c617e", KEEP); st.rect(cx - 1, y, 3, 1, "#e87e35", 1)
        st.rect(cx - 5, y + 13, 10, h - 13, "#e4d6bf", .7)
        for i in range(w // 2 + 4, w - 4, 7):
            st.rect(x + i, y + h - 7, 5, 7, "#4c617e", .3); st.rect(x + i + 1, y + h - 6, 3, 2, "#7fc4c0", 1)


def studio_window(st, x, y, w, h, frame):
    """The wide window of a studio, with an easel behind it."""
    st.rect(x - 1, y - 1, w + 2, h + 2, frame)
    st.rect(x - 2, y + h + 1, w + 4, 1, mix(frame, "#fffdf7", .3))
    st.shade(x - 2, y + h + 2, w + 4, 1, .6)
    if NOON:
        st.rect(x, y, w, h, "#768dab")
        for i in range(h):
            for d in (0, 1, 2, 7):
                xx = x + (w + 4 - i + d) % (w + 9)
                if x <= xx < x + w:
                    st.dots([(xx, y + i)], "#c9ece2")
    else:
        st.rect(x, y, w, h, "#f7a93d", .5)
        st.rect(x, y + h - 7, w, 7, "#cc7a26", .5)
    ex, ey = x + w // 2 - 5, y + 6                             # the easel
    ink = "#3d2419"
    for j in range(h - 6):
        st.dots([(ex - 1 - j // 7, ey + j), (ex + 11 + j // 7, ey + j)], ink)
    st.rect(ex, ey, 11, 12, ink)
    st.rect(ex + 1, ey + 1, 9, 10, "#f7efdf", 0 if NOON else .85)
    st.rect(ex + 2, ey + 6, 7, 4, "#1f5a68", 0 if NOON else .6)
    st.rect(ex + 5, ey + 3, 3, 3, "#e87e35", 0 if NOON else .8)
    st.rect(ex - 2, ey + 13, 15, 1, ink)
    for k in (1, 2):
        st.rect(x + w * k // 3, y, 1, 5, frame)
    st.rect(x, y + 5, w, 1, frame)


# ---------------------------------------------------------------- things on roofs and pavement
def tank(st, x, y):
    for i in range(14):
        c = ("#222d42 #222d42 #2f3e57 #2f3e57 #34455f #34455f #3f526f #3f526f #4c617e #4c617e #546a8b #667fa7 #546a8b #34455f" if not NOON else
             "#546a8b #667fa7 #8ea7c4 #aebfd3 #8ea7c4 #667fa7 #667fa7 #546a8b #546a8b #4c617e #4c617e #3f526f #34455f #2f3e57").split()[i]
        st.rect(x + i, y - 13, 1, 11, c, KEEP)
        for j in (9, 5):
            st.rect(x + i, y - j, 1, 1, mix(c, "#070c15", .35), KEEP)
    st.rect(x + 1, y - 14, 12, 1, "#546a8b", KEEP); st.rect(x + 4, y - 16, 6, 2, "#4c617e", KEEP)
    st.rect(x + 1, y - 2, 2, 2, "#1a2333", KEEP); st.rect(x + 11, y - 2, 2, 2, "#1a2333", KEEP)


def lamppost(st, x, gy, h=40):
    if not NOON:                                                # the pool of light around its foot
        ys, xs = np.mgrid[0:11, 0:60]
        v = 1 - ((xs - 29.5) / 28) ** 2 - ((ys - 7) / 7) ** 2
        dots = BAYER[(ys + gy - 9) % 4, (xs + x - 28) % 4]
        for level, c in ((0, "#34455f"), (.42, "#4c617e")):
            st.mask((v - level) * 1.6 > dots, x - 28, gy - 9, c, KEEP)
    dark, mid, light = ("#2f3e57", "#4c617e", "#667fa7") if NOON else ("#1a2333", "#2f3e57", "#4c617e")
    st.rect(x, gy - h, 2, h, mid, KEEP); st.rect(x, gy - h, 1, h, light, KEEP)
    st.rect(x - 2, gy - 4, 6, 4, mid, KEEP); st.rect(x - 1, gy - 7, 4, 3, mid, KEEP)
    st.rect(x - 4, gy - h - 1, 10, 2, mid, KEEP); st.rect(x - 3, gy - h - 3, 8, 2, dark, KEEP)
    st.rect(x - 3, gy - h + 1, 8, 5, "#d6e3ef" if NOON else "#fff0bd", 1.0); st.rect(x - 2, gy - h + 6, 6, 1, "#aebfd3" if NOON else "#ffd074", 1.0)
    if not NOON:
        st.lamp[st.clip(x - 6, gy - h + 4, 14, 8)] += rgb("#ffd074") * 1.2


BOT = ["......oo.....", "......g......", "..wwwwwwwww..", ".wwwwwwwwwwc.", "owkkkkkkkkkco", "owkekkkkekkco", "owkekkkkekkco", "owkkkeekkkkco", ".wwwwwwwwwcc.",
       "..cccccccc...", "....ggg......", "..wwwwwwwc...", ".wwwwwwwwcw..", "w.wwgrgwwc.w.", "w.wwwwwwcc..w", ".c.wwwwwc....", "...ww.wwc....", "..ooo.oooo..."]
BOT_INK = {"o": "#e87e35", "g": "#768dab", "w": "#fffdf7", "c": "#ddb07d", "k": "#0b1320", "e": "#ffb161", "r": "#d05646"}
CAT = [["o...o......", "ooooo.....o", "oyoyo.....d", "ooooo....oo", ".ododododo.", ".oooooood..", ".owwoooood.", ".dd.do.dd.."],
       ["o...o......", "ooooo......", "oyoyo....oo", "ooooo...d.o", ".ododododd.", ".oooooood..", ".owwoooood.", ".dd.do.dd.."]]
CAT_INK = {"o": "#e87e35", "d": "#b84f1f", "w": "#ffe1ab", "y": "#24140d"}
LETTER_BOX = ["..rrrrr..", ".hhrrrrd.", "hhrrrrrrd", "ddddddddd", ".hrrrrrd.", ".hkkkkkd.", ".hrrrrrd.", ".hwwwwrd.", ".hwwwwrd.", ".hrrrrrd.", ".hrrrrrd.", ".hrrrrrd.", ".hrrrrrd.", "ddddddddd"]
BOX_INK = {"r": "#97322a", "h": "#d05646", "d": "#5b1c19", "k": "#24140d", "w": "#f7efdf"}


# ---------------------------------------------------------------- the picture
def backdrop(st, look, night, moon, quiet, street):
    """Sky, moon or sun, and the far side of town. Nothing small is drawn in
    the quiet boxes, where names will stand."""
    clear = lambda x, y: not any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in quiet)
    H, W = st.h, st.w
    ys, xs = np.mgrid[0:H, 0:W]
    P = np.array([rgb(s) for s in look["sky"]])
    t = np.clip(ys / 150, 0, 1) ** 1.1 * (len(P) - 1)
    i = np.minimum(t.astype(int), len(P) - 2)
    st.alb[:] = P[i] * (1 - (t - i))[..., None] + P[i + 1] * (t - i)[..., None]
    r = np.random.RandomState(12 if moon else 5)
    mx, my, mr = moon or (-99, -99, 0)
    d = np.hypot(xs - mx, ys - my)
    stars = []
    if night:
        for _ in range(W // 7):
            y, x, c = int(3 + 62 * r.rand() ** 1.4), r.randint(3, W - 3), ("#aebfd3", "#768dab", "#e3ebf4", "#ffe1ab")[r.randint(4)]
            if clear(x, y):
                st.alb[y, x] = rgb(c)
        stars = [(int(W * fx), y) for fx, y in ((.235, 14), (.80, 11), (.545, 26)) if abs(W * fx - mx) > 18 and clear(int(W * fx), y)]
        for x, y in stars:
            st.alb[y, x - 1:x + 2] = st.alb[y - 1:y + 2, x] = rgb("#aebfd3")
            st.alb[y, x] = rgb("#fffdf7")
        m = (d < mr) & (np.hypot(xs - mx - 6.5, ys - my + 3.5) >= mr - .5)
        st.alb[m] = rgb("#ffe1ab")
        st.alb[m & (xs - mx < -mr * .45)] = rgb("#fff0bd")
        st.lamp[m] = rgb("#ffe1ab") * .35
    else:
        st.alb[d < mr + 3], st.alb[d < mr], st.alb[(d < mr) & (ys > my + 3)] = rgb("#ffe1ab"), rgb("#ffd074"), rgb("#ffb161")
        spots = [(int(W * f), cy, w) for f, cy, w in ((.10, 24, 30), (.42, 34, 38), (.30, 52, 32), (.26, 8, 34), (.84, 58, 28), (.70, 6, 30))]
        roof = lambda x: min((b["top"] for b in street if b["x"] <= x < b["x"] + b["w"]), default=H)
        free = [(cx, cy, w) for cx, cy, w in spots if np.hypot(cx + w / 2 - mx, cy + 4 - my) > mr + 16 and cx + w < W - 4
                and all(clear(x, y) and roof(x) > cy + 9 for x in range(cx - 2, cx + w + 3) for y in (cy, cy + 8))]
        for cx, cy, w in free[:3]:                              # clouds
            for k, (o, l) in enumerate(((.30, .36), (.18, .58), (.05, .80), (0, 1))):
                x0 = int(cx + w * o)
                st.alb[cy + 2 * k:cy + 2 * k + 2, x0:int(x0 + w * l)] = rgb("#fffdf7" if k < 3 else "#d6e3ef")
    for lay, (lo, hi, step) in enumerate(((78, 112, 15), (96, 130, 19))):
        x = -4
        while x < W:
            w, top = r.randint(step - 5, step + 9), r.randint(lo, hi)
            a, b = max(x, 0), max(min(x + w, W), 0)
            st.alb[top:, a:b] = rgb(look["far"][lay])
            if r.rand() < .3:
                st.alb[top - 5:top, int(np.clip(x + w / 2, 0, W - 1))] = rgb(look["far"][lay])
            for wy in range(top + 4, top + 60, 6):
                for wx in range(x + 3, x + w - 3, 5):
                    if r.rand() < .22 and 2 <= wx < W - 2 and clear(wx, wy):
                        st.alb[wy:wy + 2, wx] = rgb(("#cc7a26" if lay else "#8a4a1a") if night else look["far"][1])
            x += w + r.randint(-3, 3)
    return stars


def pavement(st, GY, look, road):
    W = st.w
    if NOON:
        st.rect(0, GY, W, 11, "#e3ebf4", KEEP)
        st.rect(0, GY, W, 1, "#aebfd3", KEEP)
        for y in (GY + 4, GY + 8):
            st.rect(0, y, W, 1, "#c0d4e6", KEEP)
        for k, (y, h) in enumerate(((GY + 1, 3), (GY + 5, 3), (GY + 9, 2))):
            for x in range(6 * (k % 2), W, 12):
                st.rect(x, y, 1, h, "#c0d4e6", KEEP)
        st.rect(0, GY + 11, W, 1, "#fffdf7", KEEP)
        st.rect(0, GY + 12, W, 2, "#768dab", KEEP)
        st.rect(0, GY + 14, W, road, "#a8b6c3", KEEP)
        st.rect(0, GY + 14, W, 1, "#8ea7c4", KEEP)
        for x in range(4, W, 26):                               # the line in the middle
            st.rect(x, GY + 22, 14, 2, "#f6f8fa", KEEP)
        return
    st.rect(0, GY, W, 11, look["pave"])
    for y in (GY + 3, GY + 7):
        st.shade(0, y, W, 1, .78)
    for x in range(0, W, 13):
        st.shade(x + (0 if x % 2 else 5), GY, 1, 11, .85)
    st.shade(0, GY, W, 1, .6)
    st.rect(0, GY + 11, W, 1, "#546a8b", KEEP)
    st.rect(0, GY + 12, W, 2, "#1a2333", KEEP)
    st.rect(0, GY + 14, W, road, look["road"])


def wet_road(st, img, GY, road):
    """A dark, wet road. The lights above it are mirrored as streaks in a few
    plain tones, broken by ripples."""
    glow = (st.emi[GY - 30:GY - 6].max(-1) * (st.emi[GY - 30:GY - 6, :, 0] > .3)).mean(0)
    k = np.array([1, 2, 3, 2, 1]) / 9
    glow = np.clip(np.convolve(glow, k, "same") * 1.9, 0, 1)
    ramp = np.array([rgb(c) for c in ("#101b2c", "#1a2333", "#372723", "#573d33", "#8a4a1a", "#cc7a26")])
    for j in range(road):
        g = np.roll(glow, (0, 1, 1, 0, -1, -1)[j % 6]) * (1 - j / road) ** .8 * (.45 if j % 5 == 3 else 1)
        t = g * (len(ramp) - 1.01)
        i = t.astype(int)
        img[GY + 14 + j] = ramp[i + (t - i > BAYER[j % 4, np.arange(st.w) % 4])]


def moon_spot(street, W, taken, r=12):
    """A free place in the sky, best above the lowest roof."""
    low, best = max(street, key=lambda b: b["top"]), None
    for y in range(22, 46, 4):
        for x in range(r + 9, W - r - 8, 3):
            gap = min(np.hypot(max(x0 - x, x - x1, 0), max(y0 - y, y - y1, 0)) for x0, y0, x1, y1 in taken) - r
            far = abs(x - low["x"] - low["w"] / 2) + 3 * abs(y - 30)
            if gap >= 6 and (best is None or far < best[0]):
                best = far, x, y
    return best and (*best[1:], r)


def draw(street, W, looks, night, frame, moon):
    look = NIGHT if night else DAY
    road, sky = 16, 16                                          # height of the road, and of the sky above the tallest name
    GY = sky + max(b["h"] + 12 * len(b["name"]) + 2 for b in street)
    for b in street:
        b["top"] = GY - b["h"]
    st, moves = Stage(W, GY + 14 + road), []
    quiet, taken = [], []
    for b in street:
        wide = max(map(width, b["name"]))
        b["tank"] = b["w"] - wide >= 36
        b["mid"] = b["x"] + b["w"] / 2 - (6 if 36 <= b["w"] - wide < 60 else 0)
        high = b["top"] - 6 - 12 * len(b["name"])
        quiet.append((b["x"] - 2, high, b["x"] + b["w"] + 2, b["top"]))
        taken += [(b["x"], b["top"], b["x"] + b["w"], st.h), (b["mid"] - wide / 2, high, b["mid"] + wide / 2, b["top"])]
        taken += [(b["x"] + b["w"] - 18, b["top"] - 16, b["x"] + b["w"] - 4, b["top"])] * b["tank"]
    stars = backdrop(st, look, night, moon_spot(street, W, taken) if moon else None, quiet, street)
    for b in street:
        (kind, col), *_ = HOUSES[b["i"] % len(HOUSES)]
        col = np.clip(rgb(col) * look["lift"], 0, 1)
        wall(st, b["x"], b["top"], b["w"], b["h"], kind, col)
        cornice(st, b["x"], b["top"], b["w"], b["i"] % 2 == 0)
    for b in street:
        x, w, top = b["x"], b["w"], b["top"]
        _, trim, ground, cloths, kinds = HOUSES[b["i"] % len(HOUSES)]
        if b["tank"]:
            tank(st, x + w - 18, top)
        roof_letters(st, b["mid"], top, b["name"], look["roof"])
        for k, (px, py, pw, ph) in enumerate(b["panes"]):
            lit = (b["i"] + k) % 3 == 1
            window(st, px, top + py, pw, ph, lit, trim, b["i"] + k)
            if lit:
                moves.append(("window", px, top + py, pw, ph, trim))
        if b["studio"]:
            sx, sy, sw, sh = b["studio"]
            studio_window(st, sx, top + sy, sw, sh, trim)
        n = 2 if w >= 112 else 1
        for k in range(n):
            a, z = x + w * k // n, x + w * (k + 1) // n
            shop(st, a, z - a, GY, ground, b["i"] % 2 == 0, cloths[k % len(cloths)], kinds[k % len(kinds)], (b["i"] + k) % 2 == 1)
        for t, sx, sy, sw, sh in b["signs"]:
            sign(st, sx, top + sy, sw, sh, t, looks[t])
    pavement(st, GY, look, road)
    for k, b in enumerate(street[:-1]):
        if k % 2 == 1:
            lamppost(st, b["x"] + b["w"] - 1, GY + 9)
    first, broad = street[0], max(street, key=lambda b: b["w"])
    if first["i"] == 0:
        bx, by = first["x"] + first["w"] - 16, GY - 9
        st.bitmap([r.replace("e", "k") if frame and k in (5, 6) else r for k, r in enumerate(BOT)], bx, by, BOT_INK)
        moves.append(("bot", bx, by, 13, 18))
    if broad["w"] >= 112:
        st.bitmap(LETTER_BOX, broad["x"] + broad["w"] // 2 - 4, GY - 7, BOX_INK)
        cx, cy = broad["x"] + 26, GY - 1
        st.bitmap(CAT[frame], cx, cy, CAT_INK)
        moves.append(("cat", cx, cy, 11, 8))
    if frame:
        for m in moves:
            if m[0] == "window" and night:
                window(st, *m[1:5], False, m[5])
        for x, y in stars:
            st.alb[y - 1:y + 2, x] = st.alb[y, x - 1:x + 2] = rgb("#27486a")
            st.alb[y, x] = rgb("#aebfd3")
    moves += [("star", x - 1, y - 1, 3, 3) for x, y in stars]
    img = st.light(np.array(look["amb"]), look["gain"], look["haze"])
    if night:
        wet_road(st, img, GY, road)
    return to_palette(img), [m[:5] for m in moves]


LOOKS = {}                         # worked out once


def pictures(groups, W: int, night: bool, frame: int = 0, widths=()) -> list:
    """One picture per street, as (palette indices, what can move in it): a
    list of (kind, x, y, w, h). frame 1 is the same street a moment later.
    widths: other widths the same street is drawn in; a tool looks the same
    in all of them."""
    global NOON
    NOON = not night
    streets = plan(groups, W)
    key = str(groups) + str(sorted({W, *widths}))
    if key not in LOOKS:
        LOOKS[key] = paint([plan(groups, w) for w in sorted({W, *widths})])
    looks = LOOKS[key]
    return [draw(s, W, looks, night, frame, moon=s is streets[-1]) for s in streets]
