#!/usr/bin/env python3
"""Render the logo to PNG (transparent background).

    python3 build_logo.py && python3 make_exports.py

Writes 2x and 1x PNGs of icebreak-logo.svg and icebreak-logo-deco.svg into export/.
Rendering uses Playwright's Chromium via render.js (node).
"""
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "export"
OUT.mkdir(exist_ok=True)
for src in ("icebreak-logo", "icebreak-logo-deco"):
    svg = HERE / f"{src}.svg"
    if not svg.exists():
        continue
    w, h = re.search(r'width="(\d+)" height="(\d+)"', svg.read_text()).groups()
    for name, scale in ((src, 2), (f"{src}-1x", 1)):
        subprocess.run(["node", str(HERE / "render.js"), str(svg), str(OUT / f"{name}.png"),
                        "transparent", w, h, str(scale)], check=True)
        print("wrote", OUT / f"{name}.png")
