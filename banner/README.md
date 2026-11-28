# banner

The generators rebuild the wordmark on an exact pixel lattice: every glyph pixel is one `CELL`
square and every gap is one `CELL`, so the grid scales by whole numbers with no seams. Glyphs are
the original 3 x 4 blocks.

- `banner-tide.svg` — the banner. An empty canvas, a tide of grey dots breaking out of the top-left
  corner and filling it, and then water eating back in from the left, taking the field and then the
  word as it types itself behind the front.
- `make_tide.py` — its generator
- `banner-reveal.svg` — the other variant: the background builds in cell by cell, then the word
  types itself in left to right
- `make_banner.py` — the reveal's generator
- `shot_banner.py` — frames out of either, for looking at
- `sheet.py` — a contact sheet of the tide at several times

SMIL and inline attributes only. No JS, no CSS, no external font, since GitHub serves this through
an `<img>`. What Chromium will and will not paint here took a long time to pin down, and the
docstring of `make_tide.py` has it.

```
python3 make_tide.py
python3 shot_banner.py banner-tide.svg /tmp/frames 2 8 16 24   # needs playwright + chromium
python3 make_banner.py
python3 shot_banner.py banner-reveal.svg /tmp/frames 0.2 0.6 1.0
python3 sheet.py /tmp/tide 2 10 18 24
```