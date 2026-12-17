#!/usr/bin/env python3
"""Generate the IceBreak logo as a clean, flat-layered SVG.

    pip install fonttools brotli skia-pathops
    python3 build_logo.py        -> icebreak-logo.svg next to this file

Every shape is computed with boolean path operations (skia-pathops), so the
SVG holds a handful of clean, non-overlapping paths instead of stacked copies:
it imports into Figma as tidy layers.

Layer ids (useful for the loading screen later):
  outline, word-ice, word-break, ice-cube, cube-letter, crack-1 .. crack-3
"""
import math
from pathlib import Path

import pathops
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
FONT = HERE.parent / "fonts" / "LuckiestGuy-Regular.woff2"

# ------------------------------------------------------------------ style
S = 0.17                 # font units -> px
OUTLINE = 14             # px, outer cartoon outline
SEP = 3                  # px, dark line between a letter face and its side
EXTRUDE = (5, 20)        # px, depth of the letter slab (down-right)
GAP = 20                 # px of dark outline between letters
TILT = -5                # degrees, ice cube tilt

INK = "#14102a"
ICE_FACE = ["#e4f8ff", "#7fd0ff", "#2b7fe8"]
ICE_SIDE = "#17489f"
SAND_FACE = ["#ffe970", "#ffb52e", "#f06e1e"]
SAND_SIDE = "#a8380f"
CUBE_FRONT = ["#eefbff", "#8fd8ff"]
CUBE_TOP = ["#ffffff", "#dcf4ff"]
CUBE_SIDE = ["#62b4f6", "#3580df"]
CUBE_LETTER = "#2e8af0"
CUBE_LETTER_SIDE = "#1c58bd"

font = TTFont(FONT)
GS = font.getGlyphSet()
CMAP = font.getBestCmap()
CAP = font["OS/2"].sCapHeight * S


# ------------------------------------------------------------------ path helpers
def new():
    return pathops.Path()


def union(*paths):
    out = new()
    for p in paths:
        out = pathops.op(out, p, pathops.PathOp.UNION)
    return out


def diff(a, b):
    return pathops.op(a, b, pathops.PathOp.DIFFERENCE)


def inter(a, b):
    return pathops.op(a, b, pathops.PathOp.INTERSECTION)


def move(p, dx, dy):
    return p.transform(1, 0, 0, 1, dx, dy)


def stroked(p, width):
    s = pathops.Path(p)
    s.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    s.convertConicsToQuads()
    return s


def grow(p, r):
    return union(p, stroked(p, 2 * r))


def shrink(p, r):
    return diff(p, stroked(p, 2 * r))


def sweep(p, vec, step=1.0):
    n = max(1, int(math.hypot(*vec) / step))
    return union(*[move(p, vec[0] * k / n, vec[1] * k / n) for k in range(n + 1)])


def poly(pts, radii=None):
    """Closed polygon; radii[i] > 0 rounds corner i with a quadratic curve."""
    p = new()
    pen = p.getPen()
    n = len(pts)
    radii = radii or [0] * n
    first = True
    for i in range(n):
        P, A, B = pts[i], pts[i - 1], pts[(i + 1) % n]
        r = radii[i]
        if r <= 0:
            (pen.moveTo if first else pen.lineTo)(P)
        else:
            ua = (A[0] - P[0], A[1] - P[1]); la = math.hypot(*ua)
            ub = (B[0] - P[0], B[1] - P[1]); lb = math.hypot(*ub)
            r = min(r, la / 2, lb / 2)
            p1 = (P[0] + ua[0] / la * r, P[1] + ua[1] / la * r)
            p2 = (P[0] + ub[0] / lb * r, P[1] + ub[1] / lb * r)
            (pen.moveTo if first else pen.lineTo)(p1)
            pen.qCurveTo(P, p2)
        first = False
    pen.closePath()
    return p


def tapered(pts, w0, w1):
    """A crack: polyline whose width shrinks from w0 to w1 (pointed tip)."""
    n = len(pts)
    lens = [0.0]
    for i in range(1, n):
        lens.append(lens[-1] + math.dist(pts[i - 1], pts[i]))
    left, right = [], []
    for i, P in enumerate(pts):
        a = pts[max(i - 1, 0)]; b = pts[min(i + 1, n - 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        l = math.hypot(tx, ty); nx, ny = -ty / l, tx / l
        w = (w0 + (w1 - w0) * lens[i] / lens[-1]) / 2
        left.append((P[0] + nx * w, P[1] + ny * w))
        right.append((P[0] - nx * w, P[1] - ny * w))
    return poly(left + right[::-1])


def glyph(ch, x, base, scale=S, rot=0.0, pivot=None):
    p = new()
    a, b, c, d, e, f = scale, 0, 0, -scale, x, base
    if rot:
        cx, cy = pivot
        co, si = math.cos(math.radians(rot)), math.sin(math.radians(rot))
        # rotate the already placed glyph around pivot
        a, b, c, d, e, f = (co * a - si * b, si * a + co * b, co * c - si * d, si * c + co * d,
                            co * (e - cx) - si * (f - cy) + cx, si * (e - cx) + co * (f - cy) + cy)
    GS[CMAP[ord(ch)]].draw(TransformPen(p.getPen(), (a, b, c, d, e, f)))
    return union(p)  # normalises winding


def adv(ch, scale=S):
    return GS[CMAP[ord(ch)]].width * scale


def svg_d(p):
    pen = SVGPathPen(None, ntos=lambda v: f"{v:.1f}".rstrip("0").rstrip("."))
    p.draw(pen)
    return pen.getCommands()


def rot_pt(P, c, deg):
    co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return (c[0] + (P[0] - c[0]) * co - (P[1] - c[1]) * si,
            c[1] + (P[0] - c[0]) * si + (P[1] - c[1]) * co)


# ------------------------------------------------------------------ layout
BASE = 0.0
CUBE = "cube"
SEQ = ["I", CUBE, "E", "B", "R", "E", "A", "K"]
ICE_LETTERS = {0, 1, 2}

F = CAP * 1.08                      # cube front face size
DEPTH = (F * 0.30, -F * 0.24)       # cube depth vector (back = up-right)

x = 0.0                             # right edge of the previous shape
faces = {"ice": [], "break": []}
cube_x = None
for i, item in enumerate(SEQ):
    if item == CUBE:
        cube_x = x + GAP + 6            # tilted cube needs a little extra room
        x = cube_x + F + DEPTH[0] + 4
        continue
    g = glyph(item, 0, BASE)
    gx0, _, gx1, _ = g.bounds
    g = move(g, x + GAP - gx0, 0)       # space letters by their real outlines
    faces["ice" if i in ICE_LETTERS else "break"].append(g)
    x += GAP + (gx1 - gx0)

# ---- ice cube geometry (built upright, then tilted)
fx0, fy1 = cube_x, BASE + CAP * 0.05
fx1, fy0 = fx0 + F, fy1 - F
dx, dy = DEPTH
center = ((fx0 + fx1 + dx) / 2, (fy0 + fy1 + dy) / 2)
R = F * 0.12                         # outer corner radius


def T(pts):
    return [rot_pt(P, center, TILT) for P in pts]


TL, TR, BR, BL = (fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)
bTL, bTR, bBR = (fx0 + dx, fy0 + dy), (fx1 + dx, fy0 + dy), (fx1 + dx, fy1 + dy)
cube_front = poly(T([TL, TR, BR, BL]), [R, 0, R, R])
cube_top = poly(T([TL, bTL, bTR, TR]), [R, R, R, 0])
cube_side = poly(T([TR, bTR, bBR, BR]), [0, R, R, R])
cube_all = union(cube_front, cube_top, cube_side)

# letter frozen inside the cube
cs = S * 0.86
cfx = (fx0 + fx1) / 2 - adv("C", cs) / 2
cbase = (fy0 + fy1) / 2 + CAP * 0.86 / 2
c_face = glyph("C", cfx, cbase, cs, TILT, center)
c_side = diff(sweep(c_face, (3, 10)), c_face)


def front_pt(u, v):
    return rot_pt((fx0 + u * F, fy0 + v * F), center, TILT)


front_in = shrink(cube_front, 3.5)
shine = union(
    poly([front_pt(0.11, 0.30), front_pt(0.11, 0.13), front_pt(0.28, 0.11), front_pt(0.19, 0.17),
          front_pt(0.17, 0.30)], [6, 18, 6, 4, 6]),
    poly([front_pt(0.11, 0.38), front_pt(0.17, 0.38), front_pt(0.17, 0.48), front_pt(0.11, 0.48)],
         [3, 3, 3, 3]),
)
cracks = [
    tapered([front_pt(0.70, -0.04), front_pt(0.76, 0.12), front_pt(0.64, 0.24), front_pt(0.72, 0.36)], 15, 8),
    tapered([front_pt(0.72, 0.36), front_pt(0.60, 0.50), front_pt(0.68, 0.62)], 8, 0.5),
    tapered([front_pt(0.64, 0.24), front_pt(0.84, 0.30), front_pt(0.94, 0.27)], 7, 0.5),
]
cracks = [inter(c, cube_front) for c in cracks]

# ---- letter slabs
words = {}
for key in ("ice", "break"):
    face = union(*faces[key])
    side = diff(sweep(face, EXTRUDE), grow(face, SEP))
    words[key] = (face, side)

silhouette = union(words["ice"][0], words["break"][0],
                   sweep(union(*faces["ice"], *faces["break"]), EXTRUDE), cube_all)
outline = grow(silhouette, OUTLINE)

xmin, ymin, xmax, ymax = outline.bounds
PAD = 24
VX, VY, VW, VH = xmin - PAD, ymin - PAD, xmax - xmin + 2 * PAD, ymax - ymin + 2 * PAD


def lin(gid, stops, x1, y1, x2, y2):
    n = len(stops) - 1
    st = "".join(f'<stop offset="{i/n:.2f}" stop-color="{c}"/>' for i, c in enumerate(stops))
    return (f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" '
            f'x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}">{st}</linearGradient>')


top_y = BASE - CAP
defs = [
    lin("gIce", ICE_FACE, 0, top_y, 0, BASE),
    lin("gSand", SAND_FACE, 0, top_y, 0, BASE),
    lin("gCubeFront", CUBE_FRONT, *front_pt(0, 0), *front_pt(1, 1)),
    lin("gCubeTop", CUBE_TOP, *rot_pt(TL, center, TILT), *rot_pt(bTR, center, TILT)),
    lin("gCubeSide", CUBE_SIDE, *rot_pt(bTR, center, TILT), *rot_pt(BR, center, TILT)),
]


def path(p, fill, extra=""):
    return f'<path d="{svg_d(p)}" fill="{fill}"{extra}/>'


svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{VX:.0f} {VY:.0f} {VW:.0f} {VH:.0f}" width="{VW:.0f}" height="{VH:.0f}">
<title>IceBreak</title>
<defs>
{chr(10).join(defs)}
</defs>
<g id="outline">{path(outline, INK)}</g>
<g id="word-ice">{path(words["ice"][1], ICE_SIDE)}{path(words["ice"][0], "url(#gIce)")}</g>
<g id="word-break">{path(words["break"][1], SAND_SIDE)}{path(words["break"][0], "url(#gSand)")}</g>
<g id="ice-cube">
{path(shrink(cube_side, 3.5), "url(#gCubeSide)")}
{path(shrink(cube_top, 3.5), "url(#gCubeTop)")}
{path(front_in, "url(#gCubeFront)")}
<g id="cube-letter" opacity="0.85">{path(c_side, CUBE_LETTER_SIDE)}{path(c_face, CUBE_LETTER)}</g>
{path(inter(shine, front_in), "#ffffff")}
{"".join(f'<g id="crack-{i+1}">{path(c, INK)}</g>' for i, c in enumerate(cracks))}
</g>
</svg>
"""

(HERE / "icebreak-logo.svg").write_text(svg)
print("wrote", HERE / "icebreak-logo.svg", f"{VW:.0f}x{VH:.0f}")
