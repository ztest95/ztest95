#!/usr/bin/env python3
"""
make_variants.py  ·  builds a family of banners off the same lattice, one per arrival.

Every variant is the word, seen onto a grid of dots: the page empty at load, the dots all already
in their cells as bare specks, and the picture built by two orders, neither of them visible - the
order the dots are shown in, and the order the paper eats them away again. A dozen fronts change
only those two orders: a tide, the blink of a cursor, the marks of a plotter, a swipe that lands,
rain, a light sweeping over the page, the wind, a page torn in two, a stencil cut away, a wave.

Everything is SMIL and inline attributes: GitHub serves this through an <img>, so no JS, no CSS
keyframes, no external font. The lattice is the banner's own.

The rules Chromium's painter lays down here were found the hard way and are written out at the top
of `make_tide.py`: one `set` a property and no two on it, a speck writes its own clip corners, a
window clip with no height paints nothing, `#id` not `url(#id)`, and the page is a stack of
full-height row bands, never a sheet laid over the field.
"""
import math
import random

CELL = 10
W, H = 1500, 400
COLS, ROWS = W // CELL, H // CELL

BG = "#f1f1f1"
INK = "#111111"
GHOST = "#c4c4c4"            # a dot on its way in
DOT = 4.4                    # a dot at rest, px
HUND = 100                   # ticks in the thousandths, so `set` actually fires
START = 0.04                 # the page is under the field from the first frames

LETTER_W, LETTER_H, GAP = 3, 4, 1
GLYPHS = {
    "z": ["...", "##.", ".#.", ".##"],
    "t": ["#..", "##.", "#..", ".##"],
    "e": ["...", ".##", "##.", "###"],
    "s": ["...", ".##", ".#.", "##."],
    "9": ["###", "#.#", "###", "..#"],
    "5": ["###", "##.", "..#", "###"],
}
WORD = "ztest95"
ADVANCE = LETTER_W + GAP
MARK_W = len(WORD) * ADVANCE - GAP
MARK_H = LETTER_H
X0 = (W - (MARK_W - 1) * CELL) // 2
Y0 = (H - MARK_H * CELL) // 2
LIT = {(X0 + (i * ADVANCE + c) * CELL, Y0 + r * CELL)
       for i, ch in enumerate(WORD) for r, line in enumerate(GLYPHS[ch]) for c, v in enumerate(line) if v == "#"}
CELLS = [(c * CELL, r * CELL) for r in range(ROWS + 1) for c in range(COLS + 1)]

GROWTH = [0.1, 0.19, 0.27, 0.34, 0.4, 0.46, 0.52, 0.57, 0.62, 0.66, 0.7, 0.74, 0.78,
          0.82, 0.86, 0.9, 0.94, 1.0]


def hashf(x, y, k=0):
    """Deterministic hash in -1..1."""
    n = (x * 73856093) ^ (y * 19349663) ^ (k * 83492791)
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return (n & 0xFFFFFF) / 0x7FFFFF - 1


def blue(x, y):
    """Two soft fields, 0..2, so a front can rag in blotches and not only grain."""
    return (math.sin(x * 0.017 + y * 0.011) * 0.5 + 0.5
            + math.sin(x * 0.0061 - y * 0.023) * 0.5 + 0.5)


class Build:
    """One document to be, and the clocks of the cells that are left over it."""

    def __init__(self):
        self.seen = 0
        self.tile = {}       # cell -> the tick its speck is shown
        self.eat = {}        # cell -> the tick the page takes it
        self.parts = {"ink": [], "field": [], "eat": [], "strip": []}

    def id(self):
        self.seen += 1
        return f"t{self.seen}"

    # -- the page --------------------------------------------------------------------------------

    def page(self, top):
        """The page, as one band a row, each whole canvas deep, let down over the bottom edge under
        the one above it; `top` is the canvas itself, whole and last. Nothing is under a band but
        what is still to come, and every band lands before its first dot can grow into it."""
        rows = list(range(top // CELL + 1, ROWS)) + [None]
        return "".join(
            f'<rect x="0" y="{H + CELL}" width="{W}" height="{H}" fill="{BG}">'
            f'<set attributeName="y" to="{0 if row is None else row * CELL}" '
            f'begin="{START + 0.0075 * n:.2f}s"/></rect>\n'
            for n, row in enumerate(rows))

    # -- a dot -----------------------------------------------------------------------------------

    def speck(self, x, y, inside, bx, by, ta):
        """One speck of a dot: shown whole, on its own corner of the dot at `bx, by` at the tick
        `ta`, and given the speck's box to every clip that holds it, or the clip cuts it away."""
        w = min(DOT, W - x)
        if x + w <= W - CELL:
            rows = {int(y // CELL), int((y + DOT) // CELL)}
        else:
            rows = {int(by // CELL), int((by + DOT) // CELL)}
        out = [f'<rect id="{self.id()}" fill="{inside}" opacity="0" x="{x:.2f}" y="{y:.2f}" '
               f'width="{w:.2f}" height="{DOT:.2f}">',
               f'<set attributeName="opacity" to="1" begin="{ta / HUND:.2f}s"/>\n']
        for row in sorted(rows):
            if 0 <= row <= ROWS:
                out.append(f'<set xlink:href="#r{row}" attributeName="x" to="{x:.2f}" '
                           f'begin="{ta / HUND:.2f}s"/>\n')
                for n, v in (("y", y), ("width", w), ("height", DOT)):
                    out.append(f'<set xlink:href="#r{row}" attributeName="{n}" to="{v:.2f}" '
                               f'begin="{ta / HUND:.2f}s"/>\n')
        return "".join(out) + "</rect>\n"

    def dot(self, x, y, ta):
        """A grey dot born off its cell and flown in to it, growing as it comes, clipped to the rows
        it crosses so nothing reaches outside its own cell's window."""
        tid = self.id()
        out = []
        for row in {int(y // CELL), int((y + CELL) // CELL)}:
            if row <= ROWS:
                out.append(f'<set xlink:href="#r{row}" attributeName="x" to="{x}" '
                           f'begin="{ta / HUND:.2f}s"/>\n')
                out.append(f'<set xlink:href="#r{row}" attributeName="width" to="{x + CELL}" '
                           f'begin="{ta / HUND:.2f}s"/>\n')
        return (f'<rect id="{tid}" clip-path="#r{y // CELL}" fill="{GHOST}" opacity="0" '
                f'x="{x + 20}" y="{y + 60}" width="{DOT:.2f}" height="{DOT:.2f}">'
                f'<set attributeName="opacity" to="1" begin="{ta / HUND:.2f}s"/>\n'
                + "".join(out) + "</rect>\n")

    def letter(self, x, y, ta):
        """A cell of the word, in ink: bare, then to its cell."""
        return (f'<rect x="{x}" y="{y}" width="{DOT:.2f}" height="{DOT:.2f}" fill="{INK}" '
                f'opacity="0"><set attributeName="opacity" to="1" begin="{ta / HUND:.2f}s"/>'
                f'<set attributeName="width" to="{CELL}" begin="{(ta + 1.5) / HUND:.2f}s"/>'
                f'<set attributeName="height" to="{CELL}" begin="{(ta + 1.5) / HUND:.2f}s"/>'
                f'</rect>\n')

    # -- the orders ------------------------------------------------------------------------------

    def compose(self, tiles, eats, letters=None):
        """Lay the whole out: page, field, water, then the word, each cell in its two orders."""
        for (x, y), t in tiles.items():
            # an eaten cell's dot is flung in a bit odd, so it is up and gone before its own falls
            self.parts["field"].append(self.dot(x, y, t + 3))
            for dx, dy in ((0, 0), (0, DOT), (DOT, 0), (DOT, DOT)):
                self.parts["eat"].append(
                    self.speck(x + dx, y + dy, GHOST, x, y, eats.get((x, y), 10 ** 9)))
        for (x, y), t in (letters or {}).items():
            row = [self.letter(x, y, t)]
            for dx, dy in ((0, 0), (0, DOT), (DOT, 0), (DOT, DOT)):
                row.append(self.speck(x + dx, y + dy, INK, x, y, eats.get((x, y), 10 ** 9)))
            self.parts["ink"].append("".join(row))
        ink, field, eat = self.parts["ink"], self.parts["field"], self.parts["eat"]
        top = min(y for _, y in tiles)
        return (head(self) + self.page(top) + "".join(ink) + "".join(field)
                + "".join(eat) + "</svg>\n")


def head(b):
    """The canvas opens on the page and one bar of ink: the end of the picture, before any of it."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{W}" height="{H}" viewBox="0 0 {W} {H}" shape-rendering="crispEdges">\n<defs>\n'
            + "".join(f'<clipPath id="r{row}"><rect x="0" y="{max(0, row * CELL - CELL)}" width="{W}" '
                      f'height="{H}"/></clipPath>\n' for row in range(ROWS + 1))
            + '</defs>\n'
            + f'<rect width="{W}" height="{H}" fill="{BG}"/>\n'
            # the bar is the word's own last row; it steps off the moment the page is down
            + f'<rect x="0" y="{H - 24}" width="{W}" height="24" fill="{INK}">'
            f'<set attributeName="opacity" to="0" begin="{START:.2f}s"/></rect>\n')


def normalise(v, stride=6, lead=1):
    """Any key order to ticks, from `lead`, at a stride, with a touch of jitter so nothing marches."""
    keys = sorted(v, key=lambda c: v[c])
    return {c: lead + k * stride + 4 * hashf(c[0], c[1], 3) for k, c in enumerate(keys)}


# -- the variants ------------------------------------------------------------------------------
# each is (tiles, eats, letters) of cell -> key; the letters are what the word does. A front is a
# lapse: the ticks it lets a key past, from when it comes, on the way it draws. The eats are laid
# out from 2000 ticks and run long, so a late dot is only a paper edge going over it.

def lapse(key, start=0.1, span=25.0):
    """A front is a lapsed clock, and no cell is in it before the page is down."""
    k = sorted(key.values())
    lo, hi = k[0], k[-1]
    return {c: start + span * (key[c] - lo) / (hi - lo) for c in key}


def tide(r):
    """A tide up the canvas: the nearest corner first, ragging in blotches, then the water eats it
    back in from the left, half of it over the name as the name is typed. The paper eats every cell
    of the word, so the bugged glyphs by the end are rubble."""
    t = lapse({c: (c[0] / W + c[1] / H) * 300 + 45 * blue(*c) + 6 * r.random() for c in CELLS}, span=24)
    e = {c: 2000 - (c[1] / H) * 90 + c[0] * 1.5 for c in CELLS}
    w = {c: t[c] + 1.2 for c in LIT}
    return t, e, w


def blink(r):
    """Twelve cursors, a third of the canvas a piece, each opened from its middle out; the word is
    typed between them. Then the paper blots the whole sheet out from the same twelve middles."""
    span_x, span_y = W / 12, H / 3
    key, e, w = {}, {}, {}
    for c in CELLS:
        ax, ay = c[0] / span_x, c[1] / span_y
        bit = int(ay) * 12 + int(ax)
        off = (int(ax) + 0.5) * span_x - c[0], (int(ay) + 0.5) * span_y - c[1]
        n = math.hypot(*off)
        key[c] = bit * 570 + 3.2 * n + 4 * r.random()
        e[c] = 2000 + bit * 320 + 0.9 * n + 5 * r.random()
    t = lapse(key, span=26)
    w = {c: t[c] + 0.3 + 0.12 * (c[0] - X0) / CELL + 0.04 * (c[1] - Y0) / CELL for c in LIT}
    return t, e, w


def plotter(r):
    """A plotter: one long zigzag down the sheet at one density, the word drawn over it in a burner's
    heavy block, then the paper rolled up the sheet from the foot."""
    key, w = {}, {}
    for c in CELLS:
        col, row = c[0] // CELL, c[1] // CELL
        run = col if row % 2 == 0 else COLS - col
        key[c] = row * 26 + run * 2.6 + 6 * r.random()
        if c in LIT:
            w[c] = (abs(c[0] - X0 - MARK_W * CELL / 2) * 0.03
                    + abs(c[1] - Y0 - MARK_H * CELL / 2) * 0.25)
    t = lapse(key, span=26)
    e = {c: 2000 + (H - c[1]) * 10 + c[0] / 2 for c in CELLS}
    w = {c: w[c] for c in LIT}
    return t, e, w


def swipe(r):
    """A broad token flicked across: up from the near edge of each column, the paper drawn over the
    lot on the same stroke and the word dropped in behind it."""
    t = lapse({c: abs(c[1] - H / 2) * 1.5 + c[0] * 0.7 + 5 * r.random() for c in CELLS}, span=49)
    e = {c: 2000 + c[0] * 2.2 + abs(c[1] - H / 2) * 2.2 + 4 * r.random() for c in CELLS}
    w = {c: t[c] + 0.8 for c in LIT}
    return t, e, w


def rain(r):
    """Rain: every dot of a column falls with it, left to right, from random heights, and the page
    soaks up from the foot behind it. Every cell is flung in a fifth of a second apart, so a late
    one shows bare for a few frames and is then eaten at once."""
    t = lapse({c: abs((c[1] - 260 * r.random()) % H) * 1.1 + c[0] // CELL * 6
               for c in CELLS}, span=28)
    e = {c: 2000 + (H - c[1]) * 5 + c[0] * 0.4 for c in CELLS}
    w = {c: t[c] + 0.8 for c in LIT}
    return t, e, w


def sweep(r):
    """A searchlight band, tilted, sweeping down-right: the dots up under it and the letters turned
    over beneath it, then the sheet wiped back with the same band."""
    key = {c: (c[0] - c[1] * 1.4) * 1.1 + 3 * r.random() for c in CELLS}
    t = lapse(key, span=30)
    e = {c: 2000 + (c[0] - c[1] * 1.4) * 1.6 + 50 * hashf(c[0], c[1], 5) for c in CELLS}
    w = {c: t[c] + 0.5 for c in LIT}
    return t, e, w


def wind(r):
    """The wind: two ragged waves rolling in from the left, the paper blown back over them."""
    key = {c: c[0] * 1.5 + 210 * blue(c[0] + 300, c[1]) + 8 * r.random() for c in CELLS}
    t = lapse(key, span=26)
    e = {c: 2000 + c[0] * 2 + 150 * blue(c[0] + 700, c[1] + 200) + 5 * r.random() for c in CELLS}
    w = {c: t[c] + 0.8 for c in LIT}
    return t, e, w


def tear(r):
    """The page comes apart down the centre: both halves rip back, the paper following the same
    ragged seam, the word coming with the halves."""
    mid = W / 2
    key = {c: (mid - abs(c[0] - mid)) * 0.45 + H + 290 * blue(*c) + 10 * r.random() for c in CELLS}
    t = lapse(key, span=24)
    e = {c: 2000 + abs(c[0] - mid) * 2.6 + 60 * hashf(c[0], c[1], 7) for c in CELLS}
    w = {c: t[c] + 0.8 for c in LIT}
    return t, e, w


def stencil(r):
    """Scattered lift, then the paper comes back scattered over the whole sheet in one pass: a
    stencil of noise, the word lifted among the dots around it."""
    t = lapse({c: r.random() * 1_200 + abs(c[0] - W / 2) * 0.1 for c in CELLS}, span=26)
    e = {c: 2000 + r.random() * 1_800 for c in CELLS}
    w = {c: min(t[c], 2500 + c[0]) for c in LIT}
    return t, e, w


def wave(r):
    """A slow swell: one wide band down the canvas, breaking row by row, the paper drawn back on the
    same swell. No word: the swell is the whole of it."""
    t = lapse({c: c[0] * 0.2 + c[1] * 2.6 + 170 * blue(c[0] + 900, c[1] + 400) + 6 * r.random()
               for c in CELLS}, span=27)
    e = {c: 2000 + (c[0] * 0.95 + c[1] * 1.1) * 1.05 for c in CELLS}
    return t, e, {}


VARIANTS = [
    # name, builder, whether there is a word, and how it arrives
    ("tide", tide, True),
    ("blink", blink, True),
    ("plotter", plotter, False),
    ("swipe", swipe, True),
    ("rain", rain, True),
    ("sweep", sweep, True),
    ("wind", wind, True),
    ("tear", tear, True),
    ("stencil", stencil, True),
    ("wave", wave, False),
]


def build(name, make):
    """One variant. Every cell gets a tick, so nothing is left showing what its neighbour does."""
    make, word = make[0], make[1]
    r = random.Random(name)
    tiles, eats, letters = make(r)
    b = Build()
    # ticks: a dot in a fifth of a second a cell, the word in under a tick and a half a cell
    return b.compose(normalise(tiles, 20), normalise(eats, 9), normalise(letters, 7))


if __name__ == "__main__":
    for name, make, _word in VARIANTS:
        open(f"banner-{name}.svg", "w").write(build(name, (make, _word)))
        print(name)