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
- `banner-<name>.svg` — ten variants off the same lattice, listed below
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
## variants

Each of these is one piece, about half a minute, built on the same two hidden orders as the tide:
the order the dots come in and the order the paper eats them back out. Ten fronts, all from
`make_variants.py`; every one paints its own `#f1f1f1`, since GitHub strips the page colour once the
image is tapped through to.

| file | what it does |
| --- | --- |
| `banner-tide.svg` | a tide up the canvas ragging in blotches, then the water eating back in over the half-typed name |
| `banner-blink.svg` | twelve cursors opened from their middles, the word typed between them, then blotted out from the same middles |
| `banner-plotter.svg` | a plotter zigzagging down the sheet, the word burned over it, then the paper rolled up from the foot |
| `banner-swipe.svg` | a broad token flicked across, the paper drawn over it on the same stroke |
| `banner-rain.svg` | rain down a fifth of a second a column, the page soaking up from the foot |
| `banner-sweep.svg` | a searchlight band sweeping down, then wiping the sheet back |
| `banner-wind.svg` | two ragged waves in from the left, the paper blown back over them |
| `banner-tear.svg` | the page ripping back from the centre seam |
| `banner-stencil.svg` | scattered noise lifting, then scattered noise eating it, a stencil |
| `banner-wave.svg` | one slow swell down the canvas and back; no word, the swell is the whole of it |

The word is typed in the first five seconds of each and eaten out at a different pace, so every one
ends on an empty page, a rubble of it, or the swell.

```
python3 make_variants.py                                      # all ten, about 14 MB each
python3 shot_banner.py banner-rain.svg /tmp/frames 1 6 14 24
```
