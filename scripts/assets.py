"""Draw the still parts of the README into assets/.

    python scripts/assets.py

Only needed when you change the art. The README itself is plain Markdown.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "art"), str(ROOT / "scripts")]

import desk  # noqa: E402
import sprites as sp  # noqa: E402
from engine import PALETTE, for_light  # noqa: E402
from svg import U, Svg, num  # noqa: E402

OUT = ROOT / "assets"
HEADER_ALT = ("Pixel art of a desk shelf: plant, books, lamp, a monitor, a waving robot, headphones, a gamepad and pencils. "
              "The monitor reads: whoami, het limbachiya, ai engineer, gujarat, india")
# The link keys: label, file, look, and the width on desktops in art pixels.
# There they stand in one row as wide as the board, all with the same space
# around their label. On phones every key has the same width, so that they
# line up in two or three columns (the README says how many fit).
LOOK = {"main": (sp.ORANGE, sp.INK), "plain": (sp.SLATE, sp.LIGHT), "coffee": (sp.GOLDEN, sp.INK)}
LINKS = [("hetwho.me", "key-portfolio", "main", 84), ("LinkedIn", "key-linkedin", "plain", 77), ("X", "key-x", "plain", 29),
         ("Medium", "key-medium", "plain", 64), ("Resume", "key-resume", "plain", 64), ("Coffee", "key-coffee", "coffee", 84)]
EQUAL = {"-mobile": 88, "-small": 80}


def visible(cls: str, period: float, spans: list[tuple[float, float]], rest: int = 0) -> str:
    """CSS: show .cls only during the given (start, end) seconds of a loop."""
    pts = {0.0: rest}
    for a, b in spans:
        pts[a], pts[b] = 1 - rest, rest
    frames = "".join(f"{num(100 * t / period)}%{{opacity:{v}}}" for t, v in sorted(pts.items()))
    return f"@keyframes {cls}{{{frames}}}.{cls}{{opacity:{rest};animation:{cls} {num(period)}s step-end infinite}}"


def header(L: dict, theme: str, text_at: tuple[int, int], fluid: bool = False) -> Svg:
    tone = for_light if theme == "light" else (lambda a: a)
    s = Svg(L["still"].shape[1] * U, L["still"].shape[0] * U, HEADER_ALT, fluid)
    s.art(tone(L["still"]), PALETTE)

    # the terminal: type the command, print the answer, wait at the prompt
    (sx, base), pitch = text_at, desk.PITCH
    typed, start, per = 6, .7, .11
    done = start + typed * per + .35
    for i, t in enumerate(L["text"]):
        s.art(t, PALETTE, cls="" if i == 0 else f"o o{i}")
    bg = PALETTE[desk.SCREEN]
    glow = PALETTE[desk.GLOW]
    cmd_x = sx + 14
    s.add(f'<g transform="scale({U})"><rect class="cv" x="{cmd_x}" y="{base - 9}" width="{typed * 7}" height="12" fill="{bg}"/>'
          f'<rect class="c1" x="{cmd_x}" y="{base - 8}" width="6" height="9" fill="{glow}"/>'
          f'<rect class="c2" x="{cmd_x}" y="{base + 4 * pitch - 8}" width="6" height="9" fill="{glow}"/></g>')
    s.style.append(
        ".cv{transform-box:fill-box;transform-origin:100% 50%;"
        f"animation:cv {num(typed * per)}s steps({typed},end) {start}s both}}@keyframes cv{{to{{transform:scaleX(0)}}}}"
        f".c1{{animation:mv {num(typed * per)}s steps({typed},end) {start}s both,off .01s {num(done)}s forwards}}"
        f"@keyframes mv{{to{{transform:translateX({typed * 7}px)}}}}@keyframes off{{to{{opacity:0}}}}"
        f".c2{{animation:on .01s {num(done + .45)}s both,bk 1.1s step-end {num(done + .5)}s infinite}}"
        "@keyframes bk{50%{opacity:0}}"
        ".o{animation:on .01s both}@keyframes on{from{opacity:0}}"
        + "".join(f".o{i}{{animation-delay:{num(done + .12 * (i - 1))}s}}" for i in range(1, 5)))

    # the robot: a short wave every few seconds, and a blink
    f, t0, period = .15, 2.6, 7.0
    seq = [2, 1, 0, 1, 2, 1, 0, 1]
    spans = {0: [], 2: []}
    for k, a in enumerate(seq):
        if a in spans:
            spans[a].append((t0 + k * f, t0 + (k + 1) * f))
    off = sorted(spans[0] + spans[2])
    s.style.append(visible("a0", period, spans[0]) + visible("a2", period, spans[2]) + visible("a1", period, off, rest=1))
    for i, a in enumerate(L["arms"]):
        s.art(tone(a), PALETTE, cls=f"a{i}")
    s.style.append(visible("bl", 4.6, [(1.9, 2.03), (4.1, 4.23)]))
    s.art(L["blink"], PALETTE, cls="bl")
    s.style.append("@media(prefers-reduced-motion:reduce){*{animation:none!important}.cv,.c1{opacity:0}}")
    return s


def still(a, title: str) -> Svg:
    s = Svg(a.shape[1] * U, a.shape[0] * U, title)
    s.art(a, PALETTE)
    return s


def main() -> None:
    L, P = desk.layers(), desk.phone_layers()
    for theme in ("dark", "light"):
        header(L, theme, (desk.SCR_X, desk.SCR_Y)).save(OUT / f"header-{theme}.svg")
        header(P, theme, desk.PHONE_TEXT, fluid=True).save(OUT / f"header-mobile-{theme}.svg")
    for label, name, look, wide in LINKS:
        for suffix, w in {"": wide, **EQUAL}.items():
            still(sp.key(label, *LOOK[look], width=w, icon=sp.cup() if look == "coffee" else None), label).save(OUT / f"{name}{suffix}.svg")
    total = sum(p.stat().st_size for p in OUT.glob("*.svg"))
    print(f"{len(list(OUT.glob('*.svg')))} files, {total / 1024:.0f} KB", file=sys.stderr)


if __name__ == "__main__":
    main()
