#!/usr/bin/env python3
"""Loading-screen art for IceBreak, built from the final decorated logo.

    python3 build_loading.py

Writes into this folder:
  stage-0.svg  0 %   the logo as it is (three cracks)
  stage-1.svg  30 %  more cracks, also over the top and side of the cube
  stage-2.svg  60 %  the cube is cracked all over, cracks wider
  stage-3.svg  90 %  the cube is gone, a big "C" in the ICE style is left
  shard-1..6.svg     ice shards that fly off when the cube breaks
  layout.json        where the cube sits in the frame (0..1), for the Roblox script
  roblox/*.png       the images to upload to Roblox

All four stages share one frame, so swapping them never moves the letters.
"""
import json
import math
import random
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "logo"))

import build_logo as bl          # noqa: E402
import build_logo_deco as deco   # noqa: E402
from build_logo import (CAP, INK, OUTLINE, ROUND, ROUND_SMALL, SEP, EXTRUDE, TILT, diff, grow, inter,  # noqa: E402
                        move, outer_only, path, poly, rounded, shrink, sweep, tapered, union)

FRAME = bl.viewbox_of(deco.outline)


# ------------------------------------------------------------------ points on the cube's faces
def R(P):
    return bl.rot_pt(P, bl.center, TILT)


def lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def front(u, v):
    return bl.front_pt(u, v)


def top(u, w):
    """u: left->right along the front edge, w: front->back."""
    p = lerp(bl.TL, bl.TR, u)
    return R((p[0] + (bl.bTL[0] - bl.TL[0]) * w, p[1] + (bl.bTL[1] - bl.TL[1]) * w))


def side(w, v):
    """w: front->back, v: top->bottom."""
    p = lerp(bl.TR, bl.BR, v)
    return R((p[0] + (bl.bTR[0] - bl.TR[0]) * w, p[1] + (bl.bTR[1] - bl.TR[1]) * w))


FRONT = bl.front_in
TOPF = rounded(shrink(bl.cube_top, 3.5), bl.ROUND_CUBE)
SIDEF = rounded(shrink(bl.cube_side, 3.5), bl.ROUND_CUBE)


def crack(pts, w0, w1, face):
    c = tapered(pts, w0, w1)
    return inter(shrink(grow(c, bl.CRACK_SOFT), bl.CRACK_SOFT), face)


# extra cracks per stage (cumulative); each one starts where another one is
STAGE_1 = [
    ([front(0.65, 0.26), front(0.46, 0.34), front(0.34, 0.29), front(0.19, 0.40)], 10, 5, FRONT),
    ([front(0.88, 0.29), front(1.03, 0.31)], 6, 6, FRONT),
    ([top(0.69, -0.05), top(0.61, 0.40), top(0.71, 0.75), top(0.64, 1.05)], 13, 6, TOPF),
    ([side(-0.05, 0.31), side(0.38, 0.43), side(0.72, 0.36)], 9, 4, SIDEF),
]
STAGE_2 = [
    ([front(0.67, 0.61), front(0.61, 0.76), front(0.70, 0.90), front(0.65, 1.05)], 10, 7, FRONT),
    ([front(0.19, 0.40), front(0.07, 0.52), front(-0.05, 0.49)], 7, 6, FRONT),
    ([front(0.61, 0.76), front(0.42, 0.82), front(0.29, 0.97)], 8, 4, FRONT),
    ([front(0.63, 0.51), front(0.84, 0.61), front(1.04, 0.66)], 9, 6, FRONT),
    ([front(0.34, 0.29), front(0.30, 0.12), front(0.36, -0.05)], 7, 6, FRONT),
    ([top(0.36, -0.05), top(0.24, 0.45), top(0.10, 0.80)], 8, 3, TOPF),
    ([side(-0.05, 0.66), side(0.42, 0.79), side(0.80, 0.97)], 8, 4, SIDEF),
    ([side(0.38, 0.43), side(0.50, 0.12), side(0.62, -0.05)], 6, 3, SIDEF),
]


def cracks_for(stage):
    base = list(bl.cracks)
    extra = (STAGE_1 if stage >= 1 else []) + (STAGE_2 if stage >= 2 else [])
    widen = 1.35 if stage >= 2 else 1.0
    out = base if widen == 1 else [grow(c, 1.6) for c in base]
    for pts, w0, w1, face in extra:
        out.append(crack(pts, w0 * widen, w1 * widen, face))
    return out


# ------------------------------------------------------------------ stage 3: the free "C"
I_face, E_face = bl.faces["ice"]
slot_l = I_face.bounds[2]
slot_r = E_face.bounds[0]
C_SCALE = 1.3
c_raw = bl.glyph("C", 0, bl.BASE, bl.S * C_SCALE)
cx0, _, cx1, _ = c_raw.bounds
c_face = move(c_raw, (slot_l + slot_r) / 2 - (cx0 + cx1) / 2, 0)
ccx, ccy = (c_face.bounds[0] + c_face.bounds[2]) / 2, (c_face.bounds[1] + c_face.bounds[3]) / 2
c_face = rounded(c_face, ROUND)


def rotate_path(p, deg, cx, cy):
    co, si = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return p.transform(co, si, -si, co, cx - co * cx + si * cy, cy - si * cx - co * cy)


c_face = rotate_path(c_face, TILT, ccx, ccy)

ice_face = union(I_face, c_face, E_face)
ice_ext = sweep(ice_face, EXTRUDE)
ice_side = rounded(diff(ice_ext, grow(ice_face, SEP)), ROUND_SMALL / 2)


def ice_word_stage3():
    # I and E keep exactly the highlights they have in the logo; the C gets its own
    l_ie = bl.gloss_layers([I_face, E_face], bl.HORIZON, 3)
    l_c = bl.gloss_layers([c_face], bl.HORIZON, 21)
    rim, shade, band, streaks, bounce = [union(a, b) for a, b in zip(l_ie, l_c)]
    return (path(ice_side, bl.ICE_SIDE) + path(ice_face, "url(#gIce)")
            + path(shade, "#1b55c4", ' opacity="0.5"') + path(bounce, "#c4ecff", ' opacity="0.85"')
            + path(rim, "#ffffff") + path(band, "url(#gGloss)") + path(streaks, "#ffffff"))


brk_face, _, brk_ext = bl.words["break"]
letters3 = union(ice_face, ice_ext, brk_face, brk_ext)
sil3 = outer_only(union(letters3, *deco.deco_shapes))
BRIDGE = 42      # the C is narrower than the cube was: bridge the wider gaps smoothly
outline3 = outer_only(shrink(grow(grow(sil3, OUTLINE), BRIDGE), BRIDGE))
behind3 = (f'<g id="ice-crystals">{deco.crystals_svg()}</g>'
           f'<g id="cactus">{deco.cactus_svg()}</g>'
           f'<g id="letter-border">{path(grow(outer_only(letters3), deco.LETTER_BORDER), INK)}</g>')


# ------------------------------------------------------------------ shards
SHARD_GRADS = ['<linearGradient id="gShard" x1="0" y1="0" x2="1" y2="1">'
               '<stop offset="0" stop-color="#f2fcff"/><stop offset="0.55" stop-color="#a6e2ff"/>'
               '<stop offset="1" stop-color="#4a9df0"/></linearGradient>']


def shard_svg(seed):
    rnd = random.Random(seed)
    n = rnd.choice([3, 4, 4, 5])
    pts = []
    for k in range(n):
        a = 2 * math.pi * k / n + rnd.uniform(-0.35, 0.35)
        r = rnd.uniform(0.55, 1.0) * 80
        pts.append((128 + r * math.cos(a), 128 + r * math.sin(a)))
    shape = poly(pts, [10] * n)
    hi = deco.highlight(shape, 0.7, 0.5, 9, 9)
    body = (path(grow(shape, 9), INK) + path(shape, "url(#gShard)")
            + path(diff(shape, move(shape, -5, -6)), "#2f78d8", ' opacity="0.5"')
            + path(diff(shape, move(shape, 3, 4)), "#ffffff") + path(hi, "#ffffff"))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256" width="256" height="256">'
            f'<defs>{"".join(SHARD_GRADS)}</defs>{body}</svg>')


# ------------------------------------------------------------------ write
def main():
    for stage in range(3):
        svg = bl.render_svg(deco.outline, behind=deco.behind, front="", cube_top_svg=deco.cube_top_svg,
                            viewbox=FRAME, cube=bl.cube_svg(deco.cube_top_svg, cracks_for(stage)))
        (HERE / f"stage-{stage}.svg").write_text(svg)
    svg = bl.render_svg(outline3, behind=behind3, front="", viewbox=FRAME, cube="", ice_word=ice_word_stage3())
    (HERE / "stage-3.svg").write_text(svg)
    for i in range(6):
        (HERE / f"shard-{i + 1}.svg").write_text(shard_svg(40 + i * 7))

    vx, vy, vw, vh = FRAME
    x0, y0, x1, y1 = bl.cube_all.bounds
    layout = {
        "frame_px": [round(vw), round(vh)],
        "cube_center": [round(((x0 + x1) / 2 - vx) / vw, 4), round(((y0 + y1) / 2 - vy) / vh, 4)],
        "cube_size": [round((x1 - x0) / vw, 4), round((y1 - y0) / vh, 4)],
    }
    (HERE / "layout.json").write_text(json.dumps(layout, indent=2) + "\n")
    print("wrote stages 0-3, 6 shards and layout.json:", layout)

    # PNGs: roblox/ is what you upload (Roblox keeps images at most 1024 px wide)
    render = str(HERE.parent / "logo" / "render.js")
    out = HERE / "roblox"
    out.mkdir(exist_ok=True)
    w = 1024
    h = round(w * vh / vw)
    for stage in range(4):
        subprocess.run(["node", render, str(HERE / f"stage-{stage}.svg"), str(out / f"icebreak-loading-{stage}.png"),
                        "transparent", str(w), str(h), "1"], check=True)
    for i in range(6):
        subprocess.run(["node", render, str(HERE / f"shard-{i + 1}.svg"), str(out / f"icebreak-shard-{i + 1}.png"),
                        "transparent", "256", "256", "1"], check=True)
    print("wrote PNGs to", out)


if __name__ == "__main__":
    main()
