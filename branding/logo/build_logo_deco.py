#!/usr/bin/env python3
"""Decorated variant of the IceBreak logo: the final logo (build_logo.py) plus
ice on the left and desert on the right, all inside one sticker outline.

    python3 build_logo_deco.py   -> icebreak-logo-deco.svg

Elements: ice crystals behind the "I", snow caps on I and E, a snow drift
under ICE that turns into a sand dune under BREAK, a cactus with a flower
behind the K.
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
trunk = stroked(polyline([(CX, CAP * 0.02), (CX, -CAP * 1.18)]), TW)
arm_r = stroked(polyline([(CX, -CAP * 0.42), (CX + CAP * 0.36, -CAP * 0.42), (CX + CAP * 0.36, -CAP * 0.86)]),
                TW * 0.66)
arm_l = stroked(polyline([(CX, -CAP * 0.70), (CX - CAP * 0.28, -CAP * 0.70), (CX - CAP * 0.28, -CAP * 1.02)]),
                TW * 0.6)
cactus = rounded(union(trunk, arm_r, arm_l), 4)

ribs = union(*[stroked(polyline([(CX + dx, -CAP * 1.05), (CX + dx, CAP * 0.1)]), 4) for dx in (-TW * 0.2, TW * 0.2)],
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


# ------------------------------------------------------------------ snow drift + sand dune (bottom)
# drawn in front of the letters, so they look planted in snow and sand
GROUND_Y = CAP * 0.02           # average height of the ground's top edge
BASE_BOT = CAP * 0.17
bx0, bx1 = X0 - CAP * 0.02, CX + CAP * 0.60
body = poly([(bx0 + 40, GROUND_Y + 6), (bx1 - 40, GROUND_Y + 6), (bx1 - 40, BASE_BOT), (bx0 + 40, BASE_BOT)],
            [30, 30, 30, 30])
bumps = [oval(bx0 + CAP * 0.24, GROUND_Y + CAP * 0.06, CAP * 0.30, CAP * 0.21),      # snow pile, left end
         oval(bx1 - CAP * 0.36, GROUND_Y + CAP * 0.07, CAP * 0.42, CAP * 0.21)]      # dune under the cactus
x = bx0 + CAP * 0.45
k = 0
while x < bx1 - CAP * 0.7:
    snow = x < SPLIT
    # snow: small round lumps; sand: long, low, heavily overlapping dunes
    rx = CAP * (0.17 if snow else 0.52) * (1 + 0.25 * math.sin(k * 2.3))
    ry = CAP * (0.13 if snow else 0.15) * (1 + 0.2 * math.cos(k * 1.7))
    bumps.append(oval(x, GROUND_Y + CAP * (0.06 if snow else 0.08), rx, ry))
    x += rx * (1.35 if snow else 1.15)
    k += 1
ground = rounded(union(body, *bumps), 6)

# split into snow (left) and sand (right) along a soft wave
split_line = [(SPLIT - 25, GROUND_Y - CAP * 0.4), (SPLIT + 18, GROUND_Y + CAP * 0.06),
              (SPLIT - 12, GROUND_Y + CAP * 0.17), (SPLIT + 10, BASE_BOT + 40)]
left_half = poly([(bx0 - 80, GROUND_Y - CAP * 0.6)] + split_line + [(bx0 - 80, BASE_BOT + 40)])
snow_ground = inter(ground, left_half)
sand_ground = diff(ground, left_half)
BASE_TOP = GROUND_Y - CAP * 0.2

g_snow = grad("gSnow", ["#ffffff", "#d3efff", "#a9dcff"], 0, BASE_TOP - CAP * 0.1, 0, BASE_BOT)
g_sand = grad("gSandGround", ["#fff0c2", "#f0c77a", "#d39a4c"], 0, BASE_TOP - CAP * 0.08, 0, BASE_BOT)


def ground_svg():
    sand_in = rounded(shrink(sand_ground, 2.5), 5)
    snow_in = rounded(shrink(snow_ground, 2.5), 5)
    # a few soft sand ripples
    ripples = union(*[stroked(polyline([(x0, y), (x0 + CAP * 0.22, y - 5), (x0 + CAP * 0.44, y)]), 5)
                      for x0, y in ((B_X0 + CAP * 0.5, BASE_BOT - CAP * 0.1),
                                    (B_X0 + CAP * 2.4, BASE_BOT - CAP * 0.13),
                                    (K_X0 + CAP * 0.5, BASE_BOT - CAP * 0.09))])
    ripples = inter(ripples, shrink(sand_in, 6))
    return (path(grow(ground, LINE), INK)
            + path(snow_in, g_snow) + path(rim(snow_in), "#ffffff")
            + path(sand_in, g_sand) + path(rim(sand_in), "#fffbe8")
            + path(ripples, "#b98034", ' opacity="0.6"'))


# ------------------------------------------------------------------ snow caps (on I and E)
def snow_cap(face, seed):
    x0, y0, x1, y1 = face.bounds
    w, h = x1 - x0, y1 - y0
    top_band = rect(x0 - 30, y0 - 60, x1 + 30, y0 + h * 0.10)
    drips = [oval(x0 + w * f, y0 + h * 0.10, w * r, h * d)
             for f, r, d in ((0.18, 0.16, 0.08), (0.52, 0.12, 0.12), (0.82, 0.14, 0.06))[:3 if w > CAP * 0.5 else 2]]
    puff = [oval(x0 + w * f, y0 + 2, w * r, h * 0.045) for f, r in ((0.3, 0.3), (0.7, 0.28))]
    cap = union(inter(face, union(top_band, *drips)), inter(union(*puff), grow(face, 16)))
    return rounded(cap, 3)


caps = [snow_cap(ice_faces[0], 1), snow_cap(ice_faces[1], 2)]
g_cap = grad("gCap", ["#ffffff", "#d9f2ff"], 0, TOP - CAP * 0.06, 0, TOP + CAP * 0.2)


def caps_svg():
    out = []
    for c in caps:
        out.append(path(grow(c, 3.5), INK) + path(c, g_cap)
                   + path(highlight(c, 0.45, 0.6, 5, 6), "#ffffff"))
    return "".join(out)


# ------------------------------------------------------------------ ice sparkles
def sparkle(c, r):
    k = r * 0.3
    x, y = c
    return poly([(x, y - r), (x + k, y - k), (x + r, y), (x + k, y + k), (x, y + r), (x - k, y + k),
                 (x - r, y), (x - k, y - k)], [0, 3, 0, 3, 0, 3, 0, 3])


tip = bl.rot_pt((root[0], root[1] - CAP * 0.95), root, -38)
sparkles = union(sparkle((tip[0] + CAP * 0.10, tip[1] - CAP * 0.12), CAP * 0.10),
                 sparkle((bl.rot_pt(bl.bTR, bl.center, bl.TILT)[0] + CAP * 0.14,
                          bl.rot_pt(bl.bTR, bl.center, bl.TILT)[1] - CAP * 0.02), CAP * 0.075))


def sparkles_svg():
    return path(grow(sparkles, LINE), INK) + path(sparkles, "#ffffff")


# ------------------------------------------------------------------ assemble
deco_shapes = [w for w, _, _ in crystals] + [cactus, petals, ground] + caps
silhouette = outer_only(union(bl.sil_solid, *deco_shapes))
outline = outer_only(shrink(grow(grow(silhouette, OUTLINE), ROUND_OUTLINE), ROUND_OUTLINE))
outline = union(outline, grow(sparkles, LINE))   # keeps the viewBox around the sparkles

behind = (f'<g id="ice-crystals">{crystals_svg()}</g>'
          f'<g id="cactus">{cactus_svg()}</g>'
          f'<g id="letter-border">{path(grow(bl.sil_solid, LETTER_BORDER), INK)}</g>')
front = (f'<g id="snow-caps">{caps_svg()}</g><g id="ground">{ground_svg()}</g>'
         f'<g id="sparkles">{sparkles_svg()}</g>')

svg = bl.render_svg(outline, behind=behind, front=front)
out = bl.HERE / "icebreak-logo-deco.svg"
out.write_text(svg)
print("wrote", out)
