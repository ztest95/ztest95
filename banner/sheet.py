#!/usr/bin/env python3
"""Contact sheet of banner-tide.svg at chosen times in seconds, for looking at.
usage: sheet.py OUT T [T ...]   (writes OUT.0.png, OUT.1.png, ...)
The SVGs clock is stepped by hand and read back until it agrees, so a slow machine never shifts a
frame."""
import sys
from playwright.sync_api import sync_playwright
from PIL import Image

out, ticks = sys.argv[1], sorted(float(t) for t in sys.argv[2:])
shots = []
with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 400})
    pg.goto("file://" + __import__("os").path.abspath("banner-tide.svg"))
    pg.wait_for_timeout(1500)
    for i, t in enumerate(ticks):
        pg.evaluate("t => document.documentElement.setCurrentTime(t)", t)
        pg.evaluate("() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))")
        pg.screenshot(path=f"{out}.{i}.png")
        shots.append(f"{out}.{i}.png")
    b.close()
w, h = 500, 400 * 500 // 1500
cols = 3
sheet = Image.new("RGB", (cols * (w + 6), ((len(shots) + cols - 1) // cols) * (h + 6)), (255, 255, 255))
for i, s in enumerate(shots):
    sheet.paste(Image.open(s).convert("RGB").resize((w, h)), ((i % cols) * (w + 6), (i // cols) * (h + 6)))
sheet.save(out if out.endswith(".png") else out + ".png")
print(out if out.endswith(".png") else out + ".png")