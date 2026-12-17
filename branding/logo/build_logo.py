#!/usr/bin/env python3
"""Generate the IceBreak logo as a standalone SVG (text converted to paths).

Usage:  python3 build_logo.py            -> writes icebreak-logo.svg next to this file
Needs:  pip install fonttools brotli

The crack inside the ice block is split into separate paths with ids
crack-1 .. crack-N so a loading screen can reveal them one by one later.
"""
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
FONT = HERE.parent / "fonts" / "LuckiestGuy-Regular.woff2"

W, H = 1400, 860          # canvas
OUTLINE = 15              # px, dark cartoon outline
EXTRUDE = 22              # px, depth of the 3D slab under the letters
BEVEL = (5, 7)            # px offset of the light rim on the letters

# palette
INK = "#14102a"                                   # outline, near-black violet
ICE = ["#f2fdff", "#9fe6ff", "#45b4ff", "#1f6fe0"]
ICE_SIDE = "#16469e"
SAND = ["#fff27a", "#ffc83a", "#ff9a1f", "#f0601c"]
SAND_SIDE = "#a8380f"

font = TTFont(FONT)
gs = font.getGlyphSet()
cmap = font.getBestCmap()
CAP = font["OS/2"].sCapHeight


def glyph(ch):
    name = cmap[ord(ch)]
    pen = SVGPathPen(gs)
    gs[name].draw(pen)
    return pen.getCommands(), gs[name].width


GLYPHS = {}
defs = []
for ch in set("CEBRAK"):
    d, adv = glyph(ch)
    GLYPHS[ch] = adv
    defs.append(f'<path id="g{ch}" d="{d}"/>')


def letter_tf(ch, x, base, s, rot):
    adv = GLYPHS[ch] * s
    cx, cy = x + adv / 2, base - CAP * s / 2
    return (f"translate({cx:.1f} {cy:.1f}) rotate({rot}) "
            f"translate({-cx:.1f} {-cy:.1f}) translate({x:.1f} {base:.1f}) scale({s:.4f} {-s:.4f})")


def snow_path(adv, depth, drips, seed):
    """Wavy snow band in glyph units: covers the top of the glyph, drips hang down."""
    import random
    rnd = random.Random(seed)
    y0 = CAP - depth
    d = f"M{-80},{CAP+200} H{adv+80} V{y0}"
    n = drips
    xs = [adv + 80 - (adv + 160) * (i + 1) / n for i in range(n)]
    x_prev = adv + 80
    for x in xs:
        mid = (x_prev + x) / 2
        drop = rnd.choice([0.35, 0.6, 1.0]) * depth
        d += f" C{x_prev:.0f},{y0 - drop:.0f} {x:.0f},{y0 - drop:.0f} {x:.0f},{y0:.0f}" if drop > 0.5 * depth else \
             f" Q{mid:.0f},{y0 - drop:.0f} {x:.0f},{y0:.0f}"
        x_prev = x
    return d + " Z"


def cracks_path(adv, seed):
    import random
    rnd = random.Random(seed)
    out = []
    for _ in range(2):
        x = rnd.uniform(0.2, 0.8) * adv
        y = rnd.choice([0, CAP])
        pts = [(x, y)]
        for _ in range(3):
            x += rnd.uniform(-160, 160)
            y += (1 if y < CAP / 2 or pts[0][1] == 0 else -1) * rnd.uniform(120, 220)
            pts.append((x, y))
        out.append("M" + " L".join(f"{a:.0f},{b:.0f}" for a, b in pts))
    return " ".join(out)


def word(letters, s, base, center_x, gap, rots, lifts, grad, side, tag, extra=None):
    """letters may contain None placeholders (width given) for custom shapes."""
    total = 0
    for item in letters:
        total += (GLYPHS[item] * s if isinstance(item, str) else item) + gap
    total -= gap
    x = center_x - total / 2
    placed = []          # (ch, tf) for glyph letters
    slots = []           # (x, width) for placeholders
    for i, item in enumerate(letters):
        if isinstance(item, str):
            placed.append((item, letter_tf(item, x, base - lifts[i], s, rots[i])))
            x += GLYPHS[item] * s + gap
        else:
            slots.append((x, item))
            x += item + gap
    sw = OUTLINE * 2 / s   # stroke width in font units (stroke is centred)
    out = []
    # 1) outline + extrusion silhouette
    steps = 8
    out.append(f'<g fill="{INK}" stroke="{INK}" stroke-width="{sw:.0f}" stroke-linejoin="round">')
    for k in range(steps + 1):
        dy = EXTRUDE * k / steps
        out.append(f'<g transform="translate({dy*0.25:.1f} {dy:.1f})">')
        out += [f'<use href="#g{ch}" transform="{tf}"/>' for ch, tf in placed]
        out.append("</g>")
    out.append("</g>")
    # 2) extrusion body colour
    out.append(f'<g fill="{side}">')
    for k in range(1, steps + 1):
        dy = EXTRUDE * k / steps
        out.append(f'<g transform="translate({dy*0.25:.1f} {dy:.1f})">')
        out += [f'<use href="#g{ch}" transform="{tf}"/>' for ch, tf in placed]
        out.append("</g>")
    out.append("</g>")
    # 3) face: light rim + gradient, clipped to the letter
    for i, (ch, tf) in enumerate(placed):
        cid = f"clip-{tag}-{i}"
        defs.append(f'<clipPath id="{cid}"><use href="#g{ch}" transform="{tf}"/></clipPath>')
        out.append(f'<g clip-path="url(#{cid})">'
                   f'<use href="#g{ch}" transform="{tf}" fill="#ffffff"/>'
                   f'<g transform="translate({BEVEL[0]} {BEVEL[1]})">'
                   f'<use href="#g{ch}" transform="{tf}" fill="url(#{grad})"/></g>'
                   + (extra(ch, tf, i) if extra else "") + '</g>')
    return "\n".join(out), slots


def gradient(gid, stops):
    n = len(stops) - 1
    s = "".join(f'<stop offset="{i/n:.2f}" stop-color="{c}"/>' for i, c in enumerate(stops))
    # y flipped because glyphs are drawn with scale(s,-s)
    return f'<linearGradient id="{gid}" x1="0" y1="1" x2="0" y2="0">{s}</linearGradient>'


defs.append(gradient("gIce", ICE))
defs.append(gradient("gSand", SAND))
defs.append('<linearGradient id="gBlockFront" x1="0" y1="0" x2="1" y2="1">'
            '<stop offset="0" stop-color="#e9fbff"/><stop offset="0.45" stop-color="#8fdcff"/>'
            '<stop offset="1" stop-color="#3f9df5"/></linearGradient>')
defs.append('<linearGradient id="gBlockTop" x1="0" y1="1" x2="1" y2="0">'
            '<stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#c9f2ff"/></linearGradient>')
defs.append('<linearGradient id="gBlockSide" x1="0" y1="0" x2="0" y2="1">'
            '<stop offset="0" stop-color="#3b8ee8"/><stop offset="1" stop-color="#1a4fae"/></linearGradient>')

# ---------------------------------------------------------------- layout
S_ICE, S_BRK = 0.25, 0.165
ICE_BASE, BRK_BASE = 470, 740
cap_ice = CAP * S_ICE
BLOCK_W = cap_ice * 0.50

def snow(ch, tf, i):
    d = snow_path(GLYPHS[ch], 300, 5, seed=i + 3)
    return (f'<g transform="{tf}"><path d="{d}" fill="#b9e6ff" transform="translate(0 -40)"/>'
            f'<path d="{d}" fill="#ffffff"/></g>')


def dry_cracks(ch, tf, i):
    d = cracks_path(GLYPHS[ch], seed=i * 7 + 1)
    return (f'<g transform="{tf}" fill="none" stroke-linecap="round" stroke-linejoin="round">'
            f'<path d="{d}" stroke="#fff3a8" stroke-width="34" transform="translate(14 -14)" opacity="0.8"/>'
            f'<path d="{d}" stroke="{SAND_SIDE}" stroke-width="30"/></g>')


ice_svg, slots = word([BLOCK_W, "C", "E"], S_ICE, ICE_BASE, W / 2 + 10, 14,
                      rots=[0, 3, -3], lifts=[0, 4, 10], grad="gIce", side=ICE_SIDE, tag="ice", extra=snow)
brk_svg, _ = word(list("BREAK"), S_BRK, BRK_BASE, W / 2, 6,
                  rots=[-5, 3, -2, 4, -4], lifts=[0, 8, 2, 10, 0], grad="gSand", side=SAND_SIDE, tag="brk",
                  extra=dry_cracks)

# ---------------------------------------------------------------- ice block (replaces the "I")
bx, bw = slots[0]
top, bot = ICE_BASE - cap_ice - 18, ICE_BASE + EXTRUDE * 0.4
dx, dy = bw * 0.34, -bw * 0.30            # depth direction (back, up-right)
fx0, fx1, fy0, fy1 = bx - 6, bx + bw - dx * 0.55, top - dy, bot
front = f"M{fx0:.1f},{fy0:.1f} H{fx1:.1f} V{fy1:.1f} H{fx0:.1f} Z"
topf = f"M{fx0:.1f},{fy0:.1f} L{fx0+dx:.1f},{fy0+dy:.1f} H{fx1+dx:.1f} L{fx1:.1f},{fy0:.1f} Z"
side = f"M{fx1:.1f},{fy0:.1f} L{fx1+dx:.1f},{fy0+dy:.1f} V{fy1+dy:.1f} L{fx1:.1f},{fy1:.1f} Z"
fw, fh = fx1 - fx0, fy1 - fy0


def P(u, v):  # point on the front face, u,v in 0..1
    return f"{fx0 + u*fw:.1f},{fy0 + v*fh:.1f}"


# crack: main bolt top->bottom, then branches (ids for the loading animation)
cracks = [
    f"M{P(0.38,0)} L{P(0.52,0.16)} L{P(0.36,0.30)} L{P(0.58,0.47)}",
    f"M{P(0.58,0.47)} L{P(0.42,0.63)} L{P(0.62,0.80)} L{P(0.50,1)}",
    f"M{P(0.36,0.30)} L{P(0.14,0.36)} L{P(0.0,0.33)}",
    f"M{P(0.58,0.47)} L{P(0.80,0.52)} L{P(1.0,0.46)}",
    f"M{P(0.42,0.63)} L{P(0.22,0.74)}",
    f"M{P(0.52,0.16)} L{P(0.74,0.10)}",
]
crack_svg = "\n".join(
    f'<g id="crack-{i+1}"><path d="{d}" stroke="#ffffff" stroke-width="15" transform="translate(3 3)"/>'
    f'<path d="{d}" stroke="{INK}" stroke-width="10"/></g>'
    for i, d in enumerate(cracks))

block = f"""
<g id="ice-block" transform="rotate(-6 {fx0+fw/2:.1f} {fy0+fh/2:.1f})">
  <g stroke="{INK}" stroke-width="{OUTLINE*2}" stroke-linejoin="round" fill="{INK}">
    <path d="{front}"/><path d="{topf}"/><path d="{side}"/>
  </g>
  <path d="{side}" fill="url(#gBlockSide)"/>
  <path d="{topf}" fill="url(#gBlockTop)"/>
  <path d="{front}" fill="url(#gBlockFront)"/>
  <!-- shine -->
  <path d="M{P(0.10,0.07)} L{P(0.26,0.07)} L{P(0.10,0.30)} Z" fill="#ffffff" opacity="0.9"/>
  <path d="M{P(0.10,0.38)} L{P(0.16,0.38)} L{P(0.10,0.48)} Z" fill="#ffffff" opacity="0.8"/>
  <path d="M{P(0.88,0.70)} L{P(0.88,0.93)} L{P(0.70,0.93)}" fill="none" stroke="#1f6fe0" stroke-width="7" stroke-linecap="round" opacity="0.6"/>
  <g id="cracks" fill="none" stroke-linecap="round" stroke-linejoin="round">
{crack_svg}
  </g>
  <g stroke="{INK}" stroke-width="{OUTLINE*0.6}" stroke-linejoin="round" fill="none">
    <path d="M{fx0:.1f},{fy0:.1f} H{fx1:.1f} V{fy1:.1f}"/>
  </g>
</g>"""

def sparkle(x, y, r, rot=0):
    k = r * 0.28
    d = (f"M{x},{y-r} Q{x+k},{y-k} {x+r},{y} Q{x+k},{y+k} {x},{y+r} "
         f"Q{x-k},{y+k} {x-r},{y} Q{x-k},{y-k} {x},{y-r} Z")
    return (f'<path d="{d}" transform="rotate({rot} {x} {y})" fill="#ffffff" stroke="{INK}" '
            f'stroke-width="7" stroke-linejoin="round" paint-order="stroke"/>')


sparkles = "\n".join([sparkle(fx0 - 40, fy0 + 40, 30), sparkle(fx0 - 10, fy0 - 40, 18, 10),
                       sparkle(fx1 + dx + 25, fy0 + dy - 20, 22, -8)])

svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">
<title>IceBreak</title>
<defs>
{chr(10).join(defs)}
</defs>
<g id="word-break">
{brk_svg}
</g>
<g id="word-ice">
{ice_svg}
</g>
{block}
<g id="sparkles">
{sparkles}
</g>
</svg>
"""

(HERE / "icebreak-logo.svg").write_text(svg)
print("wrote", HERE / "icebreak-logo.svg")
