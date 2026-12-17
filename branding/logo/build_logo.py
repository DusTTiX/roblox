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
INNER_EXTRUDE = (2, 9)   # px, slab depth shown inside the letter holes
GAP = 20                 # px of dark outline between letters
TILT = -5                # degrees, ice cube tilt
ROUND = 8                # px, corner rounding of the letters
ROUND_OUTLINE = 20       # px, how softly the outline bridges between letters
ROUND_CUBE = 10          # px, rounding of the cube faces
COUNTER_GROW = {"A": 11, "B": 8, "R": 7}  # px, how much to open up the letter holes
MIN_WALL = 20            # px, thinnest letter wall left after opening the holes
CRACK_SOFT = 3           # px, rounding of the crack's inner corners
ROUND_SMALL = 4          # px, rounding of inner details (cube faces, sides)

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


def _op(a, b, kind):
    """Boolean op; Skia occasionally gives up on near-tangent curves, so retry
    with simplified inputs and then with a sub-pixel nudge."""
    try:
        return pathops.op(a, b, kind)
    except pathops.PathOpsError:
        pass
    def simple(p):
        try:
            return pathops.simplify(p)
        except pathops.PathOpsError:
            return p
    a2, b2 = simple(a), simple(b)
    for dx in (0.0, 0.013, -0.017, 0.029, 0.051, -0.073):
        try:
            return pathops.op(a2, b2.transform(1, 0, 0, 1, dx, dx * 0.7), kind)
        except pathops.PathOpsError:
            continue
    raise pathops.PathOpsError("boolean op failed after retries")


def union(*paths):
    out = new()
    for p in paths:
        out = _op(out, p, pathops.PathOp.UNION)
    return out


def diff(a, b):
    return _op(a, b, pathops.PathOp.DIFFERENCE)


def inter(a, b):
    return _op(a, b, pathops.PathOp.INTERSECTION)


def move(p, dx, dy):
    return p.transform(1, 0, 0, 1, dx, dy)


def clean(p, min_area=0.5):
    """Drop degenerate slivers that boolean ops sometimes leave behind."""
    out = new()
    for c in p.contours:
        if abs(c.area) > min_area:
            out.addPath(c)
    return out


def stroked(p, width):
    # simplify closed shapes first: Skia strokes un-simplified boolean results
    # unreliably (open polylines are stroked as they are)
    if any(verb == "closePath" for verb, _ in p.segments):
        try:
            p = pathops.simplify(clean(p))
        except pathops.PathOpsError:
            pass
    s = pathops.Path(p)
    s.stroke(width, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
    s.convertConicsToQuads()
    return s


def grow(p, r):
    return union(p, stroked(p, 2 * r))


def shrink(p, r):
    return clean(diff(p, stroked(p, 2 * r)))


def rounded(p, r):
    """Round every corner by r: closing rounds the inner corners, opening the outer ones."""
    p = shrink(grow(p, r), r)
    return grow(shrink(p, r), r)


def open_counters(g, r):
    """Make a letter's holes bigger by r, never thinning its walls below MIN_WALL."""
    if r <= 0:
        return g
    outer = outer_only(g)
    holes = diff(outer, g)
    if not list(holes.contours):
        return g
    bigger = inter(grow(holes, r), shrink(outer, MIN_WALL))
    return diff(outer, union(holes, bigger))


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


def disc(c, r, n=16):
    return poly([(c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n))
                 for k in range(n)])


def tapered(pts, w0, w1):
    """A crack: polyline whose width shrinks from w0 to w1 (pointed tip).
    Built from one trapezoid per segment plus a disc at every joint, so it
    stays a single solid shape however sharp the zigzag turns."""
    n = len(pts)
    lens = [0.0]
    for i in range(1, n):
        lens.append(lens[-1] + math.dist(pts[i - 1], pts[i]))
    width = [w0 + (w1 - w0) * L / lens[-1] for L in lens]
    parts = []
    for i in range(n - 1):
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        l = math.dist(pts[i], pts[i + 1]); nx, ny = -(by - ay) / l, (bx - ax) / l
        wa, wb = width[i] / 2, width[i + 1] / 2
        parts.append(poly([(ax + nx * wa, ay + ny * wa), (bx + nx * wb, by + ny * wb),
                           (bx - nx * wb, by - ny * wb), (ax - nx * wa, ay - ny * wa)]))
        if width[i] > 1:
            parts.append(disc(pts[i], wa))
    return union(*parts)


def outer_only(p):
    """Keep the outer contours of a path (fill its holes)."""
    conts = list(p.contours)
    if not conts:
        return p
    cw = max(conts, key=lambda c: abs(c.area)).clockwise
    out = new()
    for c in conts:
        if c.clockwise == cw:
            out.addPath(c)
    return union(out)


def fill_stray_holes(p, solid):
    """Fill holes of p unless they sit inside `solid` (real letter counters)."""
    conts = list(p.contours)
    cw = max(conts, key=lambda c: abs(c.area)).clockwise
    out = new()
    for c in conts:
        if c.clockwise != cw:
            x0, y0, x1, y1 = c.bounds
            if not solid.contains(((x0 + x1) / 2, (y0 + y1) / 2)):
                continue
        out.addPath(c)
    return union(out)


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
    g = move(g, x + GAP - gx0, 0)                   # space letters by their real outlines
    g = rounded(open_counters(g, COUNTER_GROW.get(item, 0)), ROUND)
    faces["ice" if i in ICE_LETTERS else "break"].append(g)
    x += GAP + (gx1 - gx0)

# ---- ice cube geometry (built upright, then tilted)
fx0, fy1 = cube_x, BASE + CAP * 0.05
fx1, fy0 = fx0 + F, fy1 - F
dx, dy = DEPTH
center = ((fx0 + fx1 + dx) / 2, (fy0 + fy1 + dy) / 2)
R = F * 0.13                         # outer corner radius


def T(pts):
    return [rot_pt(P, center, TILT) for P in pts]


TL, TR, BR, BL = (fx0, fy0), (fx1, fy0), (fx1, fy1), (fx0, fy1)
bTL, bTR, bBR = (fx0 + dx, fy0 + dy), (fx1 + dx, fy0 + dy), (fx1 + dx, fy1 + dy)
# round the cube's outer silhouette once, then cut it into the three faces
cube_all = poly(T([BL, TL, bTL, bTR, bBR, BR]), [R] * 6)
cube_front = inter(poly(T([TL, TR, BR, BL])), cube_all)
cube_top = inter(poly(T([TL, bTL, bTR, TR])), cube_all)
cube_side = inter(poly(T([TR, bTR, bBR, BR])), cube_all)

# letter frozen inside the cube
cs = S * 0.86
cfx = (fx0 + fx1) / 2 - adv("C", cs) / 2
cbase = (fy0 + fy1) / 2 + CAP * 0.86 / 2
c_face = rounded(glyph("C", cfx, cbase, cs, TILT, center), ROUND * 0.8)
c_side = rounded(diff(sweep(c_face, (3, 10)), c_face), ROUND_SMALL / 2)


def front_pt(u, v):
    return rot_pt((fx0 + u * F, fy0 + v * F), center, TILT)


front_in = rounded(shrink(cube_front, 3.5), ROUND_CUBE)
def polyline(pts):
    p = new(); pen = p.getPen()
    pen.moveTo(pts[0])
    for P in pts[1:]:
        pen.lineTo(P)
    pen.endPath()
    return p


SHINE_W = F * 0.055
shine = union(
    stroked(polyline([front_pt(0.13, 0.33), front_pt(0.13, 0.13), front_pt(0.30, 0.13)]), SHINE_W),
    stroked(polyline([front_pt(0.13, 0.42), front_pt(0.13, 0.43)]), SHINE_W),
)
cracks = [
    tapered([front_pt(0.69, -0.04), front_pt(0.73, 0.13), front_pt(0.65, 0.26), front_pt(0.70, 0.38)], 19, 12),
    tapered([front_pt(0.70, 0.38), front_pt(0.63, 0.51), front_pt(0.67, 0.61)], 12, 6),
    tapered([front_pt(0.65, 0.26), front_pt(0.79, 0.31), front_pt(0.88, 0.29)], 11, 6),
]
# soften the inner corners of the zigzag; the joints and tips are already round
cracks = [inter(shrink(grow(c, CRACK_SOFT), CRACK_SOFT), cube_front) for c in cracks]

# ---- letter slabs
words = {}
for key in ("ice", "break"):
    face = union(*faces[key])
    holes = diff(outer_only(face), face)
    # inside the letter holes the slab is shallower, so the holes stay open
    ext = union(diff(sweep(face, EXTRUDE), holes), inter(sweep(face, INNER_EXTRUDE), holes))
    side = rounded(diff(ext, grow(face, SEP)), ROUND_SMALL / 2)
    words[key] = (face, side, ext)

silhouette = union(*[w[0] for w in words.values()], *[w[2] for w in words.values()], cube_all)
# outer outline: thick, smooth between letters, no stray gaps
sil_solid = outer_only(silhouette)
outer = outer_only(shrink(grow(grow(sil_solid, OUTLINE), ROUND_OUTLINE), ROUND_OUTLINE))
# letter holes are filled with the outline colour (they were made bigger above)
outline = outer

PAD = 24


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


# ------------------------------------------------------------------ gloss
# One light source, top-left. Every highlight is cut from the letter's own
# outline, so each letter catches the light differently.
import random

RIM = (4, 6)             # px, light bevel along the top-left edges
SHADE = (5, 7)           # px, dark bevel along the bottom-right edges
GLOSS_INSET = 6          # px, gap between the gloss band and the letter edge
STREAK_INSET = 13        # px, the white streak runs this far inside the edge
STREAK_W = 13            # px, width of the white streak
BOUNCE_W = 5             # px, reflected light along the bottom-right edge


def rect(x0, y0, x1, y1):
    return poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def ellipse(cx, cy, rx, ry, n=72):
    return poly([(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n))
                 for k in range(n)])


def ring(f, inset, width):
    """A band running parallel to the letter's outer edge, `inset` px inside it
    (hole edges face away from the light, so they get no band)."""
    o = outer_only(f)
    return inter(diff(shrink(o, inset), shrink(o, inset + width)), shrink(f, inset))


def pieces(p):
    """Split a path into its separate solid pieces."""
    out = []
    for c in p.contours:
        q = union(c)
        if abs(q.area) > 1:
            out.append(q)
    return out


def round_ends(p, w):
    r = w / 2 - 0.75
    return grow(shrink(p, r), r)


def gloss_band(f, inset, horizon):
    return inter(shrink(f, inset), horizon)


def horizon_region(x0, x1, top, depth, bow):
    """Everything above one gentle arc spanning x0..x1: the reflection line of
    the glossy surface. A single arc across the whole word cuts every letter
    at a different height."""
    p = new(); pen = p.getPen()
    pen.moveTo((x0 - 60, top - 400)); pen.lineTo((x1 + 60, top - 400))
    n = 48
    for i in range(n + 1):
        x = x1 + 60 - (x1 - x0 + 120) * i / n
        t = (x - (x0 + x1) / 2) / ((x1 - x0) / 2)
        pen.lineTo((x, top + depth - bow * t * t))
    pen.closePath()
    return p


def gloss_layers(letter_faces, horizon, seed):
    rnd = random.Random(seed)
    rim, shade, band, streaks, bounce = [], [], [], [], []
    for f in letter_faces:
        x0, y0, x1, y1 = f.bounds
        w, h = x1 - x0, y1 - y0
        rim.append(diff(f, move(f, *RIM)))
        shade.append(diff(f, move(f, -SHADE[0], -SHADE[1])))
        band.append(gloss_band(f, GLOSS_INSET, horizon))

        # main streak: hugs the top-left of the letter; its reach varies
        a, b = rnd.uniform(0.35, 0.65), rnd.uniform(0.22, 0.42)
        cx, cy = x0 + 0.04 * w, y0 + 0.04 * h
        lane = ring(f, STREAK_INSET, STREAK_W)
        main = inter(lane, ellipse(cx, cy, w * a, h * b))
        parts = sorted(pieces(main), key=lambda q: -abs(q.area))
        if parts:
            streaks.append(round_ends(parts[0], STREAK_W))
        # a short dash after a gap, continuing along the top or down the side
        if rnd.random() < 0.75:
            g0, g1 = 1.25, rnd.uniform(1.4, 1.6)
            band_e = diff(ellipse(cx, cy, w * a * g1, h * b * g1), ellipse(cx, cy, w * a * g0, h * b * g0))
            cand = pieces(inter(lane, band_e))
            if cand:
                along_top = rnd.random() < 0.5
                cand.sort(key=lambda q: (q.bounds[0] if along_top else q.bounds[1]), reverse=True)
                streaks.append(round_ends(cand[0], STREAK_W))
        # reflected light on the bottom-right edge
        ex, ey = rnd.uniform(0.3, 0.5), rnd.uniform(0.18, 0.3)
        bl = inter(ring(f, 4, BOUNCE_W), ellipse(x1, y1, w * ex, h * ey))
        bparts = sorted(pieces(bl), key=lambda q: -abs(q.area))
        if bparts:
            bounce.append(round_ends(bparts[0], BOUNCE_W))
    return union(*rim), union(*shade), union(*band), union(*streaks), union(*bounce)


ALL_FACES = union(*faces["ice"], *faces["break"])
WX0, WY0, WX1, WY1 = ALL_FACES.bounds
HORIZON = horizon_region(WX0, WX1, WY0, CAP * 0.56, CAP * 0.16)


def word_svg(key, side_col, grad, shade_col, rim_col, bounce_col, seed):
    face, side, _ = words[key]
    rim, shade, band, streaks, bounce = gloss_layers(faces[key], HORIZON, seed)
    return (path(side, side_col) + path(face, f"url(#{grad})")
            + path(shade, shade_col, ' opacity="0.5"') + path(bounce, bounce_col, ' opacity="0.85"')
            + path(rim, rim_col) + path(band, "url(#gGloss)") + path(streaks, "#ffffff"))


defs.append(f'<linearGradient id="gGloss" gradientUnits="userSpaceOnUse" x1="0" y1="{top_y:.1f}" x2="0" '
            f'y2="{top_y + CAP * 0.5:.1f}"><stop offset="0" stop-color="#ffffff" stop-opacity="0.75"/>'
            f'<stop offset="1" stop-color="#ffffff" stop-opacity="0.18"/></linearGradient>')
_cx0, _cy0, _cx1, _cy1 = front_in.bounds
cube_gloss = gloss_band(front_in, 8, horizon_region(_cx0, _cx1, _cy0, (_cy1 - _cy0) * 0.5, (_cy1 - _cy0) * 0.1))
fx_0, fy_0, fx_1, fy_1 = front_in.bounds
defs.append(f'<linearGradient id="gCubeGloss" gradientUnits="userSpaceOnUse" x1="0" y1="{fy_0:.1f}" x2="0" '
            f'y2="{fy_0 + (fy_1 - fy_0) * 0.55:.1f}"><stop offset="0" stop-color="#ffffff" stop-opacity="0.55"/>'
            f'<stop offset="1" stop-color="#ffffff" stop-opacity="0.1"/></linearGradient>')


def viewbox_of(outline_path):
    xmin, ymin, xmax, ymax = outline_path.bounds
    return xmin - PAD, ymin - PAD, xmax - xmin + 2 * PAD, ymax - ymin + 2 * PAD


def cube_svg(cube_top_svg=None, crack_list=None):
    crack_list = cracks if crack_list is None else crack_list
    return f"""<g id="ice-cube">
{path(rounded(shrink(cube_side, 3.5), ROUND_CUBE), "url(#gCubeSide)")}
{cube_top_svg if cube_top_svg is not None else path(rounded(shrink(cube_top, 3.5), ROUND_CUBE), "url(#gCubeTop)")}
{path(front_in, "url(#gCubeFront)")}
<g id="cube-letter" opacity="0.85">{path(c_side, CUBE_LETTER_SIDE)}{path(c_face, CUBE_LETTER)}</g>
{path(cube_gloss, "url(#gCubeGloss)")}
{path(inter(shine, front_in), "#ffffff")}
{"".join(f'<g id="crack-{i+1}">{path(c, INK)}</g>' for i, c in enumerate(crack_list))}
</g>"""


def render_svg(outline_path, behind="", front="", cube_top_svg=None, viewbox=None, cube=None, ice_word=None,
               break_word=None):
    """Assemble the logo. `behind` sits between the outline and the letters,
    `front` on top of everything (used by the decorated variant). `viewbox`
    fixes the frame (loading-screen stages), `cube` replaces the ice cube
    markup and `ice_word` the ICE letters."""
    vx, vy, vw, vh = viewbox or viewbox_of(outline_path)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vx:.0f} {vy:.0f} {vw:.0f} {vh:.0f}" width="{vw:.0f}" height="{vh:.0f}">
<title>IceBreak</title>
<defs>
{chr(10).join(defs)}
</defs>
<g id="outline">{path(outline_path, INK)}</g>
{behind}
<g id="word-ice">{ice_word if ice_word is not None else word_svg("ice", ICE_SIDE, "gIce", "#1b55c4", "#ffffff", "#c4ecff", seed=3)}</g>
<g id="word-break">{break_word if break_word is not None else word_svg("break", SAND_SIDE, "gSand", "#c2410c", "#fff6c8", "#ffe28a", seed=11)}</g>
{cube if cube is not None else cube_svg(cube_top_svg)}
{front}
</svg>
"""


if __name__ == "__main__":
    svg = render_svg(outline)
    (HERE / "icebreak-logo.svg").write_text(svg)
    print("wrote", HERE / "icebreak-logo.svg")
