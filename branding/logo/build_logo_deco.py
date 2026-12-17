#!/usr/bin/env python3
"""Decorated variant of the IceBreak logo: the final logo (build_logo.py) plus
ice on the left and desert on the right, all inside one sticker outline.

    python3 build_logo_deco.py   -> icebreak-logo-deco.svg

Elements: ice crystals behind the "I", small snow caps on I and E, and a
cactus with a flower next to the K.
"""
import math

import build_logo as bl
from build_logo import (CAP, INK, OUTLINE, ROUND_OUTLINE, diff, ellipse, grow, inter, move, outer_only,
                        path, pieces, poly, polyline, rect, ring, round_ends, rounded, shrink, stroked, union)

LINE = 4.5                      # px, dark line around every decoration
LETTER_BORDER = 8               # px, dark line between the letters and what is behind them

ice_faces, brk_faces = bl.faces["ice"], bl.faces["break"]
X0, Y0, X1, Y1 = bl.sil_solid.bounds
TOP = -CAP
I_X0, _, I_X1, _ = ice_faces[0].bounds
E_X1 = ice_faces[-1].bounds[2]
B_X0 = brk_faces[0].bounds[0]
SPLIT = (E_X1 + B_X0) / 2       # where ice turns into desert
K_X0, _, K_X1, _ = brk_faces[-1].bounds

defs = bl.defs


def grad(gid, stops, x1, y1, x2, y2):
    defs.append(bl.lin(gid, stops, x1, y1, x2, y2))
    return f"url(#{gid})"


def oval(cx, cy, rx, ry, n=8):
    """Smooth ellipse from n quadratic curves (few segments keep Skia's boolean
    ops stable and the SVG small)."""
    p = bl.new(); pen = p.getPen()
    k = 1 / math.cos(math.pi / n)
    pt = lambda a, m=1: (cx + rx * m * math.cos(a), cy + ry * m * math.sin(a))
    pen.moveTo(pt(0))
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        pen.qCurveTo(pt((a0 + a1) / 2, k), pt(a1))
    pen.closePath()
    return p


def rot(P, c, deg):
    return bl.rot_pt(P, c, deg)


def highlight(shape, a=0.5, b=0.35, inset=9, width=9):
    """White streak along the top-left inner edge, same light as the letters."""
    x0, y0, x1, y1 = shape.bounds
    w, h = x1 - x0, y1 - y0
    lane = ring(shape, inset, width)
    part = sorted(pieces(inter(lane, ellipse(x0 + 0.05 * w, y0 + 0.05 * h, w * a, h * b))),
                  key=lambda q: -abs(q.area))
    return round_ends(part[0], width) if part else bl.new()


def rim(shape, d=(3, 5)):
    return diff(shape, move(shape, *d))


# ------------------------------------------------------------------ ice crystals (left)
def crystal(root, length, width, angle):
    """Two-facet crystal pointing up, rotated by angle (deg) around its root."""
    L, w = length, width
    pts_l = [(-w / 2, 0), (-w / 2, -0.7 * L), (0, -L), (0, 0)]
    pts_r = [(0, 0), (0, -L), (w / 2, -0.7 * L), (w / 2, 0)]
    tf = lambda pts: [rot((root[0] + x, root[1] + y), root, angle) for x, y in pts]
    whole = poly(tf([(-w / 2, 0), (-w / 2, -0.7 * L), (0, -L), (w / 2, -0.7 * L), (w / 2, 0)]),
                 [4, 8, 7, 8, 4])
    left = inter(poly(tf(pts_l)), whole)
    right = inter(poly(tf(pts_r)), whole)
    return whole, left, right


root = (I_X0 + 18, -CAP * 0.18)
crystals = [crystal(root, CAP * 0.95, CAP * 0.30, -38),
            crystal((root[0] + 10, root[1] + 6), CAP * 0.62, CAP * 0.24, -72),
            crystal((root[0] + 30, root[1] - 10), CAP * 0.55, CAP * 0.22, -12)]

g_cry_l = grad("gCryL", ["#f3fdff", "#9fe0ff"], X0, TOP - CAP * 0.6, X0 + CAP * 0.4, TOP + CAP * 0.4)
g_cry_r = grad("gCryR", ["#6fbcf7", "#2f78d8"], X0, TOP - CAP * 0.6, X0 + CAP * 0.4, TOP + CAP * 0.4)


def crystals_svg():
    out = []
    for whole, left, right in crystals:
        out.append(path(grow(whole, LINE), INK))
        out.append(path(shrink(right, 2), g_cry_r))
        out.append(path(shrink(left, 2), g_cry_l))
        out.append(path(highlight(left, 0.9, 0.55, 7, 7), "#ffffff"))
    return "".join(out)


# ------------------------------------------------------------------ cactus (right)
CX = K_X1 + CAP * 0.24          # trunk axis, just right of the K
TW = CAP * 0.34                 # trunk width
trunk = stroked(polyline([(CX, bl.EXTRUDE[1] - TW / 2), (CX, -CAP * 1.18)]), TW)
arm_r = stroked(polyline([(CX, -CAP * 0.42), (CX + CAP * 0.36, -CAP * 0.42), (CX + CAP * 0.36, -CAP * 0.86)]),
                TW * 0.66)
arm_l = stroked(polyline([(CX, -CAP * 0.70), (CX - CAP * 0.28, -CAP * 0.70), (CX - CAP * 0.28, -CAP * 1.02)]),
                TW * 0.6)
cactus = rounded(union(trunk, arm_r, arm_l), 4)

ribs = union(*[stroked(polyline([(CX + dx, -CAP * 1.05), (CX + dx, CAP * 0.05)]), 4) for dx in (-TW * 0.2, TW * 0.2)],
             stroked(polyline([(CX + CAP * 0.36, -CAP * 0.78), (CX + CAP * 0.36, -CAP * 0.5)]), 4),
             stroked(polyline([(CX - CAP * 0.28, -CAP * 0.95), (CX - CAP * 0.28, -CAP * 0.75)]), 4))
ribs = inter(ribs, shrink(cactus, 9))

FL = (CX, -CAP * 1.18 - TW * 0.42)      # flower on top of the trunk
petals = union(*[oval(FL[0] + math.cos(math.radians(a)) * CAP * 0.075,
                         FL[1] + math.sin(math.radians(a)) * CAP * 0.075, CAP * 0.07, CAP * 0.07)
                 for a in range(-90, 270, 72)])
flower_mid = oval(FL[0], FL[1], CAP * 0.045, CAP * 0.045)

g_cactus = grad("gCactus", ["#9cea5c", "#3aa83f", "#26843a"], CX - TW, -CAP * 1.2, CX + TW, CAP * 0.1)
g_petal = grad("gPetal", ["#ffb3d6", "#ff5fa2"], FL[0], FL[1] - CAP * 0.15, FL[0], FL[1] + CAP * 0.15)


def cactus_svg():
    return (path(grow(cactus, LINE), INK) + path(cactus, g_cactus)
            + path(rim(cactus), "#d6ffb0", ' opacity="0.9"') + path(ribs, "#23772f", ' opacity="0.8"')
            + path(highlight(cactus, 0.55, 0.45, 10, 9), "#ffffff")
            + path(grow(petals, LINE), INK) + path(petals, g_petal) + path(rim(petals, (2, 3)), "#ffe3f0")
            + path(grow(flower_mid, 3), INK) + path(flower_mid, "#ffd23f"))


# ------------------------------------------------------------------ snow caps (on I and E)
def snow_cap(face, drips):
    """Small puffy cap sitting on the letter's top edge, with little drips.
    `drips` are (x position 0..1, radius as a fraction of the letter height)."""
    x0, y0, x1, y1 = face.bounds
    w, h = x1 - x0, y1 - y0
    strip = inter(face, rect(x0 - 30, y0 - 60, x1 + 30, y0 + h * 0.055))
    puff = oval((x0 + x1) / 2, y0 + h * 0.01, w * 0.5, h * 0.05)
    drops = [oval(x0 + w * fx, y0 + h * 0.055, h * r, h * r * 1.15) for fx, r in drips]
    cap = union(strip, inter(puff, grow(face, 12)), *[inter(d, face) for d in drops])
    return rounded(cap, 3)


caps = [snow_cap(ice_faces[0], [(0.55, 0.035)]),
        snow_cap(ice_faces[1], [(0.22, 0.03), (0.62, 0.04)])]
g_cap = grad("gCap", ["#eef7ff", "#c6e3f8", "#9ccbee"], 0, TOP - CAP * 0.06, 0, TOP + CAP * 0.1)


def caps_svg():
    out = []
    for c in caps:
        shade = diff(c, move(c, -3, -4))            # same light as the letters: shade bottom-right
        out.append(path(grow(c, LINE), INK) + path(c, g_cap)
                   + path(shade, "#5f9fd8", ' opacity="0.8"') + path(rim(c, (2, 3)), "#ffffff"))
    return "".join(out)


# ------------------------------------------------------------------ ice cube top
# icier tint, a gloss streak along the back edge, a soft shade on the right
top_in = rounded(shrink(bl.cube_top, 3.5), bl.ROUND_CUBE)
_t0 = bl.rot_pt(bl.TL, bl.center, bl.TILT)
_t1 = bl.rot_pt(bl.bTR, bl.center, bl.TILT)
g_top = grad("gCubeTopDeco", ["#ffffff", "#d4f2ff", "#9fdcff"], *_t0, *_t1)
top_shade = diff(top_in, move(top_in, -6, 4))
_bl = bl.rot_pt(bl.bTL, bl.center, bl.TILT)
_br = bl.rot_pt(bl.bTR, bl.center, bl.TILT)
_fl = bl.rot_pt(bl.TL, bl.center, bl.TILT)


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


# streak parallel to the back edge, a third of the way towards the front
_s0 = _lerp(_lerp(_bl, _fl, 0.36), _lerp(_br, bl.rot_pt(bl.TR, bl.center, bl.TILT), 0.36), 0.12)
_s1 = _lerp(_lerp(_bl, _fl, 0.36), _lerp(_br, bl.rot_pt(bl.TR, bl.center, bl.TILT), 0.36), 0.52)
_s2 = _lerp(_lerp(_bl, _fl, 0.36), _lerp(_br, bl.rot_pt(bl.TR, bl.center, bl.TILT), 0.36), 0.62)
_s3 = _lerp(_lerp(_bl, _fl, 0.36), _lerp(_br, bl.rot_pt(bl.TR, bl.center, bl.TILT), 0.36), 0.66)
top_streak = inter(union(stroked(polyline([_s0, _s1]), 10), stroked(polyline([_s2, _s3]), 10)),
                   shrink(top_in, 6))
cube_top_svg = (path(top_in, g_top) + path(top_shade, "#5aa7ea", ' opacity="0.45"')
                + path(top_streak, "#ffffff"))


# ------------------------------------------------------------------ assemble
deco_shapes = [w for w, _, _ in crystals] + [cactus, petals] + caps
silhouette = outer_only(union(bl.sil_solid, *deco_shapes))
outline = outer_only(shrink(grow(grow(silhouette, OUTLINE), ROUND_OUTLINE), ROUND_OUTLINE))

behind = (f'<g id="ice-crystals">{crystals_svg()}</g>'
          f'<g id="cactus">{cactus_svg()}</g>'
          f'<g id="letter-border">{path(grow(bl.sil_solid, LETTER_BORDER), INK)}</g>')
front = f'<g id="snow-caps">{caps_svg()}</g>'

svg = bl.render_svg(outline, behind=behind, front=front, cube_top_svg=cube_top_svg)
out = bl.HERE / "icebreak-logo-deco.svg"
out.write_text(svg)
print("wrote", out)
