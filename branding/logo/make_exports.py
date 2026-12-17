#!/usr/bin/env python3
"""Build Roblox-ready scenes around the logo and render PNGs.

    python3 build_logo.py && python3 make_exports.py

Writes into ./export:
  icebreak-logo.png           transparent logo, 2800x1720
  icebreak-icon-512.png       game icon (keep content central: Roblox rounds the corners)
  icebreak-thumbnail-1920.png game thumbnail 1920x1080
Rendering uses Playwright's Chromium via render.js (node).
"""
import random
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "export"
OUT.mkdir(exist_ok=True)

logo = (HERE / "icebreak-logo.svg").read_text()
LW, LH = map(int, re.search(r'viewBox="0 0 (\d+) (\d+)"', logo).groups())
logo_inner = re.sub(r"^<svg[^>]*>|</svg>\s*$", "", logo.strip())
logo_inner = re.sub(r"<title>.*?</title>", "", logo_inner)


def background(w, h, split, seed=4):
    rnd = random.Random(seed)
    # jagged crack between the ice (top) and the desert (bottom)
    n = 14
    pts = [(w * i / n, split + rnd.uniform(-0.05, 0.05) * h) for i in range(n + 1)]
    crack = " L".join(f"{x:.0f},{y:.0f}" for x, y in pts)
    crack_rev = " L".join(f"{x:.0f},{y:.0f}" for x, y in reversed(pts))
    flakes = "".join(
        f'<circle cx="{rnd.uniform(0, w):.0f}" cy="{rnd.uniform(0, split - 0.06*h):.0f}" '
        f'r="{rnd.uniform(0.003, 0.009) * h:.1f}" fill="#ffffff" opacity="{rnd.uniform(0.3, 0.8):.2f}"/>'
        for _ in range(60))
    # glacier peaks behind the ice half
    peaks = f"M0,{split}"
    x = 0
    while x < w:
        pw = rnd.uniform(0.12, 0.22) * w
        peaks += f" L{x + pw/2:.0f},{split - rnd.uniform(0.18, 0.32) * h:.0f} L{x + pw:.0f},{split}"
        x += pw
    peaks += f" L{w},{split} Z"
    # ruined buildings on the desert half
    ruins = ""
    x = rnd.uniform(0, 0.05) * w
    while x < w:
        bw = rnd.uniform(0.06, 0.12) * w
        bh = rnd.uniform(0.10, 0.22) * h
        top = h - bh
        broken = " ".join(f"L{x + bw*t:.0f},{top + rnd.uniform(0, 0.4)*bh:.0f}" for t in (0.25, 0.5, 0.75))
        ruins += f'<path d="M{x:.0f},{h} V{top:.0f} {broken} L{x+bw:.0f},{top + 0.3*bh:.0f} V{h} Z"/>'
        x += bw + rnd.uniform(0.04, 0.12) * w
    dune1 = f"M0,{h*0.80} Q{w*0.25},{h*0.70} {w*0.5},{h*0.80} T{w},{h*0.78} V{h} H0 Z"
    dune2 = f"M0,{h*0.90} Q{w*0.3},{h*0.82} {w*0.6},{h*0.92} T{w},{h*0.88} V{h} H0 Z"
    return f"""
<defs>
  <linearGradient id="bgIce" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0d2a66"/><stop offset="1" stop-color="#2f6fc4"/></linearGradient>
  <linearGradient id="bgSand" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9772e"/><stop offset="1" stop-color="#8f3412"/></linearGradient>
  <radialGradient id="bgGlow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="#ffffff" stop-opacity="0.35"/><stop offset="1" stop-color="#ffffff" stop-opacity="0"/></radialGradient>
</defs>
<rect width="{w}" height="{h}" fill="url(#bgSand)"/>
<g opacity="0.55" fill="#7a2a0c">{ruins}</g>
<path d="{dune1}" fill="#b8551c"/>
<path d="{dune2}" fill="#9c4315"/>
<path d="M0,0 H{w} V{pts[-1][1]:.0f} L{crack_rev} Z" fill="url(#bgIce)"/>
<path d="{peaks}" fill="#5aa6ee" opacity="0.45" transform="translate(0 {-0.01*h:.0f})"/>
{flakes}
<path d="M{crack}" fill="none" stroke="#14102a" stroke-width="{0.012*h:.0f}" stroke-linejoin="round"/>
<path d="M{crack}" fill="none" stroke="#ffffff" stroke-width="{0.004*h:.0f}" stroke-linejoin="round" transform="translate(0 {-0.006*h:.0f})" opacity="0.8"/>
<ellipse cx="{w/2}" cy="{h/2}" rx="{w*0.42}" ry="{h*0.42}" fill="url(#bgGlow)"/>
"""


def scene(w, h, logo_w, cx, cy, split, with_bg=True):
    s = logo_w / LW
    x, y = cx - LW * s / 2, cy - LH * s / 2
    bg = background(w, h, split) if with_bg else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{bg}'
            f'<g transform="translate({x:.1f} {y:.1f}) scale({s:.4f})">{logo_inner}</g></svg>')


jobs = [
    ("icebreak-logo", scene(LW, LH, LW, LW / 2, LH / 2, 0, with_bg=False), LW, LH, 2, "transparent"),
    ("icebreak-icon-512", scene(512, 512, 500, 256, 262, 300), 512, 512, 1, "#000"),
    ("icebreak-thumbnail-1920", scene(1920, 1080, 1450, 960, 520, 560), 1920, 1080, 1, "#000"),
]
for name, svg, w, h, scale, bg in jobs:
    svg_path = OUT / f"{name}.svg"
    svg_path.write_text(svg)
    subprocess.run(["node", str(HERE / "render.js"), str(svg_path), str(OUT / f"{name}.png"),
                    bg, str(w), str(h), str(scale)], check=True)
    print("wrote", OUT / f"{name}.png")
