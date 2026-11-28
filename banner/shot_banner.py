#!/usr/bin/env python3
"""Frames out of a banner at full 1500x400, for looking at.
usage: shot_banner.py SRC OUTDIR T [T ...]

It waits for the piece to start before pausing it: pausing at load catches a timing tree that has
not been played at all, and nothing will ever show there.
"""
import os
import sys
from playwright.sync_api import sync_playwright

src, outdir, times = sys.argv[1], sys.argv[2], sorted(float(t) for t in sys.argv[3:])
os.makedirs(outdir, exist_ok=True)
with sync_playwright() as pw:
    b = pw.chromium.launch()
    pg = b.new_page(viewport={"width": 1500, "height": 400}, device_scale_factor=2)
    pg.goto("file://" + os.path.abspath(src))
    pg.wait_for_timeout(1500)
    pg.evaluate("document.querySelector('svg').pauseAnimations()")
    for t in times:
        pg.evaluate("t => document.querySelector('svg').setCurrentTime(t)", t)
        pg.wait_for_timeout(250)
        pg.screenshot(path=f"{outdir}/{t:05.2f}.png", clip={"x": 0, "y": 0, "width": 1500, "height": 400})
        print(f"{outdir}/{t:05.2f}.png")
    b.close()