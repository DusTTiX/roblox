#!/usr/bin/env python3
"""Render the logo to PNG (transparent background).

    python3 build_logo.py && python3 make_exports.py

Writes export/icebreak-logo.png (2x) and export/icebreak-logo-1x.png.
Rendering uses Playwright's Chromium via render.js (node).
"""
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "export"
OUT.mkdir(exist_ok=True)
svg = HERE / "icebreak-logo.svg"
w, h = re.search(r'width="(\d+)" height="(\d+)"', svg.read_text()).groups()

for name, scale in (("icebreak-logo", 2), ("icebreak-logo-1x", 1)):
    subprocess.run(["node", str(HERE / "render.js"), str(svg), str(OUT / f"{name}.png"),
                    "transparent", w, h, str(scale)], check=True)
    print("wrote", OUT / f"{name}.png")
