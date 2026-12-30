"""The header: a small desk shelf with the things this profile is about."""
from __future__ import annotations

import numpy as np

from engine import *  # noqa: F401,F403
from engine import _c, for_light
from lettering import stamp

SLATE = ramp("#1a2333", "#2f3e57", "#4c617e", "#768dab", "#aebfd3", "#e3ebf4")
PAPER = ramp("#8f7f70", "#c0ad97", "#e4d6bf", "#f7efdf", "#fffdf7")
ORANGE = ramp("#7c3015", "#b84f1f", "#e87e35", "#ffb161", "#ffe1ab")
WOOD = ramp("#3d2419", "#623b28", "#8c5938", "#b67f51", "#ddb07d")
GREEN = ramp("#16352c", "#275646", "#418265", "#74b086", "#c0dfa6")
RED = ramp("#5b1c19", "#97322a", "#d05646", "#f0967c")
SCREEN = _c("#0f1522")
LINE = _c("#1c2638")
GLOW = _c("#ffb161")
INK = _c("#1a2333")
LIGHT = _c("#e3ebf4")
CREAM = _c("#f7efdf")

W, H = 414, 116
KW = dict(W=W, H=H, scale=1.0, target=(0, 47, 0))


def shelf_scene():
    sc = Scene(light=(-0.45, 0.72, 0.68), elev=9)

    # plank -------------------------------------------------------------------
    def plank_tex(p, n, v):
        x, y, z = p[..., 0], p[..., 1], p[..., 2]
        top = n[..., 1] > .7
        w = np.where(top, z * 1.0, y * 1.6) + 1.2 * np.sin(x / 37) + .7 * np.sin(x / 11)
        k = np.floor(w / 4.6)
        ln = (np.abs(w - k * 4.6 - 2.3) < .62) & (value_noise(x / 24 + k * 9, k * 2.3, 6) > .55)
        base = np.where(top, np.where(v > .5, .70, .40), .50)
        return np.where(ln, base - .2, base), np.full(len(x), -1)
    sc.add("plank", lambda p: rbox(p, (0, -4.5, 0), (206.6, 4.5, 26), 1.6), WOOD, tex=plank_tex, ao=0, edge_hi=1)

    # plant -------------------------------------------------------------------
    px = -181
    sc.add("pot", lambda p: np.minimum(frustum(p, (px, 0, 0), (px, 19, 0), 9.5, 13, 1.2),
                                      cyl(p, (px, 20, 0), 14.6, 2.8, 1.2)), ORANGE, amb=.20, dif=.72, edge_hi=1,
           ao=.3, xr=(px - 16, px + 16))
    blades = [(-9, 27, -26, 21, 4.3, -3), (8, 26, 24, 22, 4.4, -4), (-4, 30, -11, 29, 4.8, 1), (4.5, 30, 9, 31, 5.0, 0),
              (0, 26, -1, 24, 4.6, 6), (-11, 24, -40, 15, 3.6, 3), (11, 24, 42, 15, 3.6, 4)]

    def plant(p):
        d = np.full(p.shape[:-1], 1e9, np.float32)
        for bx, by, ang, L_, w_, z in blades:
            q = rot(p - V(px + bx * .55, 18, z), "z", -ang)
            y = q[..., 1]
            q = q.copy()
            q[..., 0] += .010 * y * y * np.sign(ang) * .35
            d = np.minimum(d, ellipsoid(q, (0, L_ - 2, 0), (w_, L_, 1.9)))
        return d * .8

    def plant_tex(p, n, v):
        x, y = p[..., 0] - px, p[..., 1]
        return v + .12 * np.clip((y - 45) / 30, -1, 1), np.full(len(x), -1)
    sc.add("plant", plant, GREEN, tex=plant_tex, amb=.22, dif=.74, edge_hi=1, ao=.45, xr=(px - 34, px + 34))

    # books ---------------------------------------------------------------------
    bks = [(-155, 11, 44, SLATE, 0), (-143.5, 10, 38, ORANGE, 1), (-132.5, 10, 47, PAPER, 2), (-122.5, 8.5, 41, GREEN, 3)]
    for bx, bw, bh, rp, i in bks:
        def book(p, bx=bx, bw=bw, bh=bh):
            return rbox(p, (bx, bh / 2, -2), (bw / 2 - .15, bh / 2, 14), 1.4)

        def book_tex(p, n, v, bx=bx, bw=bw, bh=bh, i=i):
            x, y = p[..., 0] - bx, p[..., 1]
            f = n[..., 2] > .6
            band = f & ((np.abs(y - bh * .84) < 1.0) | (np.abs(y - bh * .16) < 1.0) | ((np.abs(y - bh * .78) < .6) & (i % 2 == 0)))
            title = f & (np.abs(x) < 1.2) & (y > bh * .34) & (y < bh * .66) & ((y + i) % 5 > 1.4)
            v = np.where(f, .56 - .035 * x, v)
            return np.where(band | title, v + .34, v), np.full(len(x), -1)
        sc.add(f"book{i}", book, rp, tex=book_tex, amb=.2, dif=.7, edge_hi=1, ao=.25, xr=(bx - 8, bx + 8))

    def lean(p):
        q = rot(p, "z", 13, (-112, 0, 0))
        return rbox(q, (-108.8, 19.5, -2), (4.2, 19.5, 13), 1.3)

    def lean_tex(p, n, v):
        q = rot(p, "z", 13, (-112, 0, 0))
        y = q[..., 1]
        f = n[..., 2] > .6
        return np.where(f, np.where((np.abs(y - 32) < 1) | (np.abs(y - 8) < 1), .86, .52), v), np.full(len(y), -1)
    sc.add("lean", lean, RED, tex=lean_tex, amb=.2, dif=.7, edge_hi=1, ao=.25, xr=(-126, -98))

    # lamp ----------------------------------------------------------------------
    lx = -87
    sc.add("lampbase", lambda p: cyl(p, (lx, 1.8, 0), 13, 1.8, 1.4), SLATE, amb=.16, dif=.74, spec=.3, edge_hi=1, ao=.2,
           xr=(lx - 14, lx + 14))
    e1, e2 = (lx - 13, 44, 0), (lx + 13, 80, 0)

    def arm(p):
        d = np.minimum(capsule(p, (lx, 3, 0), e1, 1.7), capsule(p, e1, e2, 1.7))
        return np.minimum(np.minimum(d, sphere(p, e1, 3.1)), sphere(p, e2, 2.8))
    sc.add("arm", arm, SLATE, amb=.26, dif=.74, spec=.2, edge_hi=1, ao=.1, xr=(lx - 18, lx + 18))
    h0, h1 = V(lx + 13, 82, 0), V(lx + 30, 64, 5)
    ax = norm(h1 - h0)

    def head(p):
        d = frustum(p, tuple(h0), tuple(h1), 6.2, 15.5, 1.0)
        hollow = frustum(p, tuple(h0 + ax * 4), tuple(h1 + ax * 2), 3.5, 15.2, .5)
        return np.minimum(np.maximum(d, -hollow), sphere(p, tuple(h0 - ax * 1.0), 6.0)) * .9
    sc.add("head", head, ORANGE, amb=.20, dif=.78, spec=.35, edge_hi=1, ao=.1, xr=(lx, lx + 50))
    sc.add("bulb", lambda p: sphere(p, tuple(h1 - ax * 4.0), 6.6), PAPER, amb=1.0, dif=0, ao=0, cast=False,
           xr=(lx, lx + 50))

    # monitor ---------------------------------------------------------------------
    mx, my = 18, 56
    sc.add("foot", lambda p: rbox(p, (mx, 1.6, -6), (24, 1.6, 11), 1.4), SLATE, amb=.18, dif=.72, edge_hi=1, ao=.3,
           xr=(mx - 25, mx + 25))
    sc.add("neck", lambda p: rbox(p, (mx, 10, -9), (6.5, 10, 2.6), 1.4), SLATE, amb=.14, dif=.5, ao=.5,
           xr=(mx - 8, mx + 8))

    def mon_tex(p, n, v):
        x, y = p[..., 0] - mx, p[..., 1] - my
        f = n[..., 2] > .7
        scr = box2(x, y, 0, 2.5, 60, 35.5, 2.5)
        flat = np.where(f & (scr < 0), SCREEN, -1)
        flat = np.where(f & (np.abs(x - 58) < 1.1) & (np.abs(y + 37.2) < 1.1), GLOW, flat)
        return np.where(f, np.where(np.abs(scr - .9) < .9, .10, .42), v), flat
    sc.add("monitor", lambda p: rbox(p, (mx, my, -4), (64, 41, 4), 3.6), SLATE, tex=mon_tex, amb=.2, dif=.8, edge_hi=2,
           ao=0, recv=.3, xr=(mx - 65, mx + 65))

    def kb_tex(p, n, v):
        x = p[..., 0] - mx
        top = n[..., 1] > .6
        key = top & (((x + 60) % 5) > 1.0) & (np.abs(x) < 35)
        return np.where(key, .86, np.where(top, .45, v)), np.full(len(x), -1)
    sc.add("keys", lambda p: rbox(rot(p, "x", 7, (mx, 0, 17)), (mx, 2.4, 17), (37, 2.2, 7.5), 1.2), SLATE, tex=kb_tex,
           amb=.2, dif=.6, edge_hi=1, ao=.2, xr=(mx - 38, mx + 38))
    sc.add("mouse", lambda p: ellipsoid(p, (mx + 48, 1, 17), (5, 4.6, 8)), PAPER, amb=.25, dif=.72, edge_hi=1, ao=.25,
           xr=(mx + 42, mx + 54))
    return sc


# ----------------------------------------------------------------------------
# The bot: a small desk agent
# ----------------------------------------------------------------------------
RX = 108


def bot(sc, wave=0.0, eyes=True, look=0.0, yaw=-10):

    def R(p):
        return rot(p, "y", yaw, (RX, 0, 2)) - V(RX, 0, 2)

    def trunk(p):
        q = R(p)
        return smin(rbox(q, (0, 18, 0), (11.5, 10, 9), 6.5), ellipsoid(q, (0, 12, 0), (12.5, 8, 9.5)), 4)

    def trunk_tex(p, n, v):
        q = R(p)
        x, y = q[..., 0], q[..., 1]
        f = q[..., 2] > 4
        plate = box2(x, y, 0, 17, 5.5, 4, 1)
        flat = np.where(f & (np.abs(plate) < .55), _c("#c0ad97"), -1)
        for k, col in ((-3, "#e87e35"), (0, "#74b086"), (3, "#768dab")):
            flat = np.where(f & (np.abs(x - k) < .95) & (np.abs(y - 17) < .95), _c(col), flat)
        return v, flat
    sc.add("trunk", trunk, PAPER, tex=trunk_tex, amb=.20, dif=.78, edge_hi=1, ao=.35, xr=(RX - 16, RX + 16))
    sc.add("feet", lambda p: np.minimum(ellipsoid(R(p), (-6, 2.4, 2), (5.4, 3.6, 7)), ellipsoid(R(p), (6, 2.4, 2), (5.4, 3.6, 7))),
           ORANGE, amb=.24, dif=.72, edge_hi=1, ao=.3, xr=(RX - 14, RX + 14))
    sc.add("neck2", lambda p: cyl(R(p), (0, 29.5, 0), 5, 2.6, .5), SLATE, amb=.16, dif=.6, ao=.3, xr=(RX - 8, RX + 8))
    sc.add("skull", lambda p: rbox(R(p), (0, 45, 0), (20, 14.5, 13), 8), PAPER, amb=.22, dif=.80, spec=.15, edge_hi=1,
           ao=.2, xr=(RX - 23, RX + 23))
    sc.add("ears", lambda p: np.minimum(cyl(R(p), (-21, 45, 0), 5.4, 2.4, 1.2, "x"), cyl(R(p), (21, 45, 0), 5.4, 2.4, 1.2, "x")),
           ORANGE, amb=.22, dif=.74, edge_hi=1, ao=.2, xr=(RX - 26, RX + 26))

    def face(p):
        q = R(p)
        return extrude(box2(q[..., 0], q[..., 1], 0, 44.5, 15.5, 9.5, 5), q[..., 2] - 12.4, 1.6, .8)

    def face_tex(p, n, v):
        q = R(p)
        x, y = q[..., 0] - look, q[..., 1] - 44.5
        flat = np.full(len(x), SCREEN)
        flat = np.where((np.abs((q[..., 0] - 9) + (y - 2) * .8) < 1.5), LINE, flat)
        if eyes:
            e = np.minimum(box2(x, y, -6, 1.2, 1.9, 3.4), box2(x, y, 6, 1.2, 1.9, 3.4))
        else:
            e = np.minimum(box2(x, y, -6, .5, 2.6, .8), box2(x, y, 6, .5, 2.6, .8))
        m = np.where(y < -3.4, np.abs(np.hypot(x, (y + 2.4) * 1.1) - 3.0) - .8, 9)
        return v, np.where(np.minimum(e, m) < 0, _c("#ffb161"), flat)
    sc.add("face", face, SLATE, tex=face_tex, amb=.3, dif=.3, ao=0, xr=(RX - 18, RX + 18))
    sc.add("mast", lambda p: capsule(R(p), (4, 59, 0), (6, 67, 0), 1.0), SLATE, amb=.35, dif=.6, ao=0, xr=(RX, RX + 10))
    sc.add("tip", lambda p: sphere(R(p), (6.4, 69.5, 0), 3.1), ORANGE, amb=.50, dif=.55, spec=.3, ao=0, edge_hi=1,
           xr=(RX, RX + 12))
    # arms: the left one rests, the right one waves
    sc.add("armL", lambda p: np.minimum(capsule(R(p), (-12, 22, 1), (-17.5, 12, 4), 2.6), sphere(R(p), (-18, 10.5, 4.4), 3.8)),
           PAPER, amb=.18, dif=.76, edge_hi=1, ao=.3, xr=(RX - 24, RX - 8))
    a = np.radians(wave)
    ex, ey = 20.5, 25.5
    hx, hy = ex + 11 * np.sin(a), ey + 11 * np.cos(a)

    def armr(p):
        q = R(p)
        return np.minimum(np.minimum(capsule(q, (12, 21, 1), (ex, ey, 3), 2.6), capsule(q, (ex, ey, 3), (hx, hy, 6), 2.5)),
                          sphere(q, (hx + 1.5 * np.sin(a), hy + 1.5 * np.cos(a), 6.5), 4.2))
    sc.add("armR", armr, PAPER, amb=.20, dif=.78, edge_hi=1, ao=.25, xr=(RX + 6, RX + 44))
    return sc


def props(sc):
    """Right end of the shelf: headphones, gamepad, pencil cup."""
    hx = 163
    # stand
    sc.add("stand", lambda p: np.minimum(cyl(p, (hx, 1.5, -5), 11, 1.5, 1.2), capsule(p, (hx, 2, -5), (hx, 46, -5), 1.5)),
           WOOD, amb=.22, dif=.75, edge_hi=1, ao=.2, xr=(hx - 12, hx + 12))

    def band(p):
        q = p - V(hx, 36, -3)
        arc = np.hypot(np.hypot(q[..., 0], q[..., 1] * 1.0) - 17.5, q[..., 2] * .55) - 2.5
        cut = -q[..., 1] - 1
        return np.maximum(arc, cut) * .9
    sc.add("band", band, SLATE, amb=.18, dif=.78, spec=.25, edge_hi=1, ao=.15, xr=(hx - 22, hx + 22))

    def cups(p):
        return np.minimum(rbox(rot(p, "z", 7, (hx - 17, 28, 0)), (hx - 18, 28, -3), (4.2, 11, 9), 3.8),
                          rbox(rot(p, "z", -7, (hx + 17, 28, 0)), (hx + 18, 28, -3), (4.2, 11, 9), 3.8))
    sc.add("cups", cups, ORANGE, amb=.20, dif=.76, spec=.2, edge_hi=1, ao=.2, xr=(hx - 27, hx + 27))

    def pads(p):
        return np.minimum(rbox(rot(p, "z", 7, (hx - 17, 28, 0)), (hx - 12.4, 28, -3), (2.4, 9.4, 7.6), 2.2),
                          rbox(rot(p, "z", -7, (hx + 17, 28, 0)), (hx + 12.4, 28, -3), (2.4, 9.4, 7.6), 2.2))
    sc.add("pads", pads, SLATE, amb=.12, dif=.55, ao=.2, xr=(hx - 20, hx + 20))

    # gamepad leaning on the stand
    def gp(p):
        q = rot(p - V(hx, 11.2, 14), "x", 34)
        d = rbox(q, (0, 1, 0), (12, 6.2, 2.8), 2.6)
        for s_ in (-1, 1):
            d = smin(d, ellipsoid(rot(q, "z", 16 * s_, (s_ * 12, 0, 0)), (s_ * 12.5, -2.2, 0), (6.2, 8.8, 3.6)), 3)
        return d * .9

    def gp_tex(p, n, v):
        q = rot(p - V(hx, 11.2, 14), "x", 34)
        x, y = q[..., 0], q[..., 1]
        f = q[..., 2] > .5
        flat = np.full(len(x), -1)
        dp = np.minimum(box2(x, y, -10, 2.6, 3.2, 1.1), box2(x, y, -10, 2.6, 1.1, 3.2))
        flat = np.where(f & (dp < 0), INK, flat)
        for bx, by, col in ((10, 5.2, "#e87e35"), (12.8, 2.4, "#74b086"), (7.2, 2.4, "#ffb161"), (10, -.4, "#d05646")):
            flat = np.where(f & (np.hypot(x - bx, y - by) < 1.35), _c(col), flat)
        flat = np.where(f & (np.abs(np.abs(x) - 2.0) < .9) & (np.abs(y - 2.4) < .6), INK, flat)
        return v, flat
    sc.add("gamepad", gp, SLATE, tex=gp_tex, amb=.32, dif=.66, edge_hi=1, ao=.2, xr=(hx - 22, hx + 22))

    # pencil cup
    cx = 192
    sc.add("cup", lambda p: np.maximum(frustum(p, (cx, 0, 0), (cx, 19, 0), 6.6, 7.8, .8),
                                      -frustum(p, (cx, 3, 0), (cx, 22, 0), 5.6, 6.8, .3)), GREEN, amb=.24, dif=.74,
           edge_hi=1, ao=.25, xr=(cx - 9, cx + 9))
    pens = [((cx - 1, 4, 1), (cx - 5.5, 36, 1), ORANGE), ((cx + 1, 4, 0), (cx + 1.5, 41, -1), SLATE),
            ((cx + 2, 4, 2), (cx + 7.5, 33, 2), PAPER)]
    for i, (a_, b_, rp) in enumerate(pens):
        u_ = norm(V(*b_) - V(*a_))
        tip = V(*b_) + u_ * 5
        sc.add(f"pen{i}", lambda p, a_=a_, b_=b_: capsule(p, a_, b_, 1.75), rp, amb=.34, dif=.66, edge_hi=1, ao=.1,
               xr=(cx - 10, cx + 12))
        sc.add(f"tip{i}", lambda p, b_=b_, t_=tuple(tip): cone(p, b_, t_, 1.7, .4), PAPER, amb=.45, dif=.5, ao=0,
               xr=(cx - 10, cx + 14))
    return sc


def lamp_light(H=H, W=W):
    """Warm light under the lamp, as sparse dither on the empty background."""
    ys, xs = np.mgrid[0:H, 0:W]
    top, floor = 38.0, 103.0
    k = np.clip((ys - top) / (floor - top), 0, 1)
    left, right = 137.0 - 7 * k, 163.0 + 48 * k
    inside = (xs > left) & (xs < right) & (ys > 53 - (xs - 138) * .60) & (ys < floor)
    u = (xs - left) / (right - left)
    dens = (.34 - .24 * k) * np.clip(np.minimum(u, 1 - u) * 5, 0, 1)
    out = blank(H, W)
    out[inside & (dens > bayer(H, W))] = GLOW
    return out


# text on the monitor: (prompt, text, colour) per line -----------------------
SCR_X, SCR_Y = 171, 24                  # first column and first baseline on the shelf image
TERMINAL = [("$ ", "whoami"), ("", "het limbachiya"), ("", "ai engineer"), ("", "gujarat, india"), ("$ ", "")]
PITCH = 12


def screen_text(H=H, W=W, x0=SCR_X, y0=SCR_Y):
    """The terminal, one sprite per line, so each can be typed in turn."""
    out = []
    for i, (prompt, txt) in enumerate(TERMINAL):
        a = blank(H, W)
        x = stamp(a, prompt, x0, y0 + i * PITCH, GLOW) if prompt else x0
        stamp(a, txt, x, y0 + i * PITCH, _c("#e3ebf4") if prompt else _c("#74b086") if i == 1 else _c("#aebfd3"))
        out.append(a)
    return out


def layers(ss=3):
    """Everything the header needs: the still shelf plus the moving parts."""
    base = bot(props(shelf_scene()), wave=18)
    still = render(base, **KW, ss=ss, hide=("armR",)).idx
    full = lamp_light()
    paste(full, still)
    arms = []
    for w in (2, 20, 36):
        sc = bot(props(shelf_scene()), wave=w)
        arms.append(render(sc, **KW, ss=ss, only=("armR",)).idx)
    shut = bot(props(shelf_scene()), wave=18, eyes=False)
    b = render(shut, **KW, ss=ss, only=("face",)).idx
    o = render(base, **KW, ss=ss, only=("face",)).idx
    return {"still": full, "arms": arms, "blink": np.where(b != o, b, -1), "text": screen_text()}


# phones: the same desk, with everything moved closer together ----------------
PW = 332                                  # width in art pixels
CLOSER = [(("pot", "plant"), 42), (("book0", "book1", "book2", "book3", "lean"), 38), (("lampbase", "arm", "head", "bulb"), -20),
          (("foot", "neck", "monitor", "keys", "mouse"), -22),
          (("trunk", "feet", "neck2", "skull", "ears", "face", "mast", "tip", "armL", "armR"), -27),
          (("stand", "band", "cups", "pads", "gamepad"), -36), (("cup", "pen0", "pen1", "pen2", "tip0", "tip1", "tip2"), -39)]
PHONE_TEXT = (SCR_X + CLOSER[3][1] - (W - PW) // 2, SCR_Y)


def moved(o, dx):
    """The same object, dx further to the right."""
    d = V(dx, 0, 0)
    tex = (lambda p, n, v: o.tex(p - d, n, v)) if o.tex else None
    return Obj(o.name, lambda p: o.sdf(p - d), o.ramp, o.amb, o.dif, o.spec, o.shin, tex, o.extra_ramps, o.edge_hi, o.edge_lo, o.cast, o.recv,
               o.ao, (o.xr[0] + dx, o.xr[1] + dx) if o.xr else None)


def arrange(sc, groups=CLOSER, wide=PW):
    """The same objects on a shorter plank."""
    by, plank = {o.name: o for o in sc.objs}, sc.objs[0]
    out = Scene(light=sc.light, elev=sc.elev)
    out.objs = [Obj("plank", lambda p: rbox(p, (0, -4.5, 0), (wide / 2 - .4, 4.5, 26), 1.6), plank.ramp, tex=plank.tex, ao=0, edge_hi=1)]
    out.objs += [moved(by[n], dx) for names, dx in groups for n in names]
    return out


def phone_layers(ss=3):
    kw = dict(KW, W=PW, ss=ss)
    desk_ = lambda wave, eyes=True: arrange(bot(props(shelf_scene()), wave=wave, eyes=eyes))
    full = blank(H, PW)
    light, x, y = crop(lamp_light())
    paste(full, light, x + CLOSER[2][1] - (W - PW) // 2, y)
    paste(full, render(desk_(18), **kw, hide=("armR",)).idx)
    arms = [render(desk_(w), **kw, only=("armR",)).idx for w in (2, 20, 36)]
    a, b = (render(desk_(18, e), **kw, only=("face",)).idx for e in (True, False))
    return {"still": full, "arms": arms, "blink": np.where(b != a, b, -1), "text": screen_text(H, PW, *PHONE_TEXT)}


def flat(L):
    out = L["still"].copy()
    for t in L["text"]:
        paste(out, t)
    paste(out, L["arms"][1])
    return out


if __name__ == "__main__":
    import sys, time
    t0 = time.time()
    L = layers(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
    a = flat(L)
    to_png(a, "/home/claude/wip/desk_dark.png", 4, "#0d1117")
    to_png(for_light(a), "/home/claude/wip/desk_light.png", 4, "#ffffff")
    print(round(time.time() - t0, 1), "s")
