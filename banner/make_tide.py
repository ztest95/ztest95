#!/usr/bin/env python3
"""
make_tide.py  ·  builds banner-tide.svg, a variant of the banner that comes in as a tide.

The page starts blank. A field of dots is staked into the canvas by a front that sweeps it on the
diagonal, its progress modulated by two blue-noise fields so the dots arrive grain first and the
lead edge is ragged rather than a line, and the page inks over behind it. Each dot is a speck that
travels its cell and grows: a square cannot start smaller than itself, so its first frames are
just a dot, and the swell is the growing. Dots arrive in blotches and the blots fill out, like a
tide finding its way up a beach.

At the waterline the name is typed into the page, letter by letter. Then the water takes it back.
A second flood climbs the canvas row by row and every dot the water reaches turns white, exactly
where it is, so the page comes up through the grain of its own field. The name is the same frames
as a block: it reads through that flood as a hard edge, and where the water has climbed a letter
the letter gives way to it from its ground up, a squeeze at a time, until only its top line is left
and the water draws over that too.

The lattice is the banner's own: every glyph pixel and every gap is one `CELL`. A tile is a `CELL`
square that grows by `SIDE` a frame, which is the only growth a pixel grid allows without CSS
transforms (GitHub's emoji filter strips them) or a restated box.

Every edge that touches another part of the piece stays on a whole pixel: an edge between two
device pixels is drawn soft, so a whole-pixel margin is what keeps the dots apart on the page they
close, and a dot's middle frames are its slow ones.

Everything is SMIL and inline attributes: GitHub serves this through an <img>, so no JS, no CSS
keyframes, no external font.

Three things about Chromium are load-bearing, all found the hard way (see NOTES.md):
  · A window clip is a zero-height frame when it is made, and Chromium never paints a rect held by
    one. Every window takes in a cell above its row and reaches past the bottom, and every dot
    writes its own corner of the window back to itself.
  · The document keeps its first frame: whatever is under the timed body at load is the page, the
    timed body starts from it, and the finished sheet is one row of its own.
  · `clipPath`s made in the body, after the field, can leave the field unrendered. Every one lives
    in `defs` (the windows up front, the patches with the last frame). A clip with an animation
    *inside* it is unreliable, so a patch is a plain static rect and it is the page that is
    uncovered a row at a time, from the last row of the canvas up.
"""
import math

CELL = 10
SIDE = CELL * 0.3            # how much a dot may grow within one frame
W, H = 1500, 400
COLS, ROWS = W // CELL, H // CELL

BG = "#f1f1f1"
INK = "#111111"
GHOST = "#c4c4c4"            # a dot on its way in
WATER = "#ffffff"            # what the flood comes in
DOT = 4.4                    # a dot at rest, px

LETTER_W, LETTER_H = 3, 4
GAP = 1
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
INKED = {(X0 + (i * ADVANCE + c) * CELL, Y0 + r * CELL)
         for i, ch in enumerate(WORD) for r, line in enumerate(GLYPHS[ch]) for c, on in (len(line) and enumerate(line) or ()) if on == "#"}
BOTTOM = Y0 + MARK_H * CELL

# ticks, in hundredths of a second
SWEEP, WATERMARK, TAKE, END = 105, 1150, 12.0, 150.0
# the water takes the canvas whole in a second and a half: 380 ticks per column, 100 columns
HUND = 100                   # ticks in the thousandths, so `set` actually fires
# an element may carry one `set` on a property: a second one on the same property and the element
# keeps its first frame for its whole life (a dot meant to fade out stays hidden). So a dot's one
# `set` hands it to whatever it grows into, and nothing ever takes it back
START = 0.10                 # when the page arrives: inside the first frames, an empty canvas
BAR = 3                      # the ink bar under the name
ROW, STEP = 43, 46           # the fronts the paper inks over on


def hashf(x, y, k=0):
    """Deterministic hash in -1..1."""
    n = (x * 73856093) ^ (y * 19349663) ^ (k * 83492791)
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return (n & 0xFFFFFF) / 0x7FFFFF - 1


def field(x, y):
    """Two blue-noise fields, 0..2: the grain of the front, and where the blotches fall."""
    return (math.sin(x * 0.017 + y * 0.011) * 0.5 + 0.5
            + math.sin(x * 0.0061 - y * 0.023) * 0.5 + 0.5)


GROWTH = [0.1, 0.19, 0.27, 0.34, 0.4, 0.46, 0.52, 0.57, 0.62, 0.66, 0.7, 0.74, 0.78,
          0.82, 0.86, 0.9, 0.94, 1.0]


def tiles():
    """(x, y, tick) of every cell of the canvas: a rough front sweep with the fields' grain mixed
    in, cross-cut by the `ROW` fronts so the paper inks over behind the dots."""
    out = []
    for row in range(ROWS + 1):
        for col in range(COLS + 1):
            x, y = col * CELL, row * CELL
            u = (x / W + y / H) / 2
            v = 0.5
            for _ in range(60):
                v -= (v - 0.5 - (1.7 - field(x, y)) * 0.2) / 2
            t = row * 6 + col * 2.2 + SWEEP * (v + 0.3 * hashf(x, y)) + 4 * hashf(x, y, 2)
            t = max(t, 120 + (row - ROW) * STEP)
            out.append((x, y, t))
    return out


def rank():
    """A cell row's depth in the flood. Every row of the canvas climbs in turn, except that a row
    of the mark waits to be the mark's own a row: the row above it keeps giving way and its ground
    is taken just before."""
    depth = {row: ROWS - row for row in range(ROWS + 1)}
    for row in range(ROWS + 1):
        h = (BOTTOM - (row * CELL + CELL)) // CELL
        if 0 <= h < MARK_H:
            depth[row] = ROWS - MARK_H + (MARK_H - 1 - h)
    return depth


def to_take():
    """(x, y, tick) of every cell the flood climbs, in its own order. The rows go up, a stride so
    the whole flood takes a breath, and within a row from the right."""
    rows = rank()
    out = []
    for row in range(ROWS, Y0 // CELL - 9, -1):
        for col in range(COLS + 1):
            x, y = col * CELL, row * CELL
            out.append((x, y, row * TAKE + 3.5 * col + 3 * hashf(x, y, 4)))
    return sorted(out, key=lambda c: c[2])


seen = []                    # tick order of the wave, so a copy can be found again by its own id


def head():
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{W}" height="{H}" viewBox="0 0 {W} {H}" shape-rendering="crispEdges">\n'
            f'<defs>\n'
            + "".join(win(row) for row in range(ROWS + 1))
            + '</defs>\n'
            # the page it starts on (and the first frame has nothing but it and the strip)
            + f'<rect width="{W}" height="{H}" fill="{BG}"/>\n'
            # the strip is only there while the page is out: it is the page's own last row's ink
            + f'<rect x="0" y="{H - TIDE}" width="{W}" height="{TIDE}" fill="{INK}">'
            + f'<set attributeName="opacity" to="0" begin="{START:.2f}s"/></rect>\n')


TIDE = 216                   # the ink still to come, as a strip up from the bottom


def win(row):
    """A row's window: the canvas from that cell above it down. Straight off the canvas, a window is
    a frame of zero height, and Chromium never paints a rect held to zero height by its clip; so
    each window takes in a cell above its row and reaches past the bottom: every dot in it still
    writes its own corner of the window back to the dot's."""
    y = row * CELL
    return (f'<clipPath id="r{row}"><rect x="0" y="{max(0, y - CELL)}" width="{W}" height="{H}"/>'
            f'</clipPath>\n')


def page(row, at):
    """One row's band of page, whole canvas deep so it also stands on everything below it: it
    starts on a row under the canvas - clear of the bottom row's dots, which reach the edge - and
    lifts to its own row at `at`. The rows go on in order from the bottom, a frame apart, so a lift
    is always one band of page arriving under the band above it and never over the field."""
    return (f'<rect x="0" y="{H + CELL}" width="{W}" height="{H}" fill="{BG}">'
            f'<set attributeName="y" to="{row * CELL}" begin="{at:.2f}s"/></rect>\n')


def draw(b, inside=GHOST, row=None, ta=None, spec=None):
    """One dot, `(x, y, st, A)` from the tick `ta`: it shows in the corner `x, y` as a `st` speck,
    grows to `CELL` over fifteen frames on the `GROWTH` pace, and eases to the box `A`, its centre
    kept in its cell so the corner never swings it. A grown dot is given its frames as `spec`, on
    the ticks that follow. Held to the end of its trail, every dot is a stub: what of it the water
    has reached is cut away, and the rest is still the dot. `inside` is its colour.

    `row` is the row of the window clip the dot is born under. It is that row until the dot has
    grown, and then the one below: Chromium will not paint a rect held by a clip of no height, so
    a dot too near the bottom can only be born once its row's window has a corner at all, and a
    dot that grew down into the row below is out of its own window again."""
    x, y, st, (ax, ay), ta = b
    if spec is None:
        spec = [(x + DOT / 2, y + DOT / 2, DOT)]
        for k in range(1, 16):
            f = GROWTH[k]
            w = st + (CELL - st) * f
            spec.append((x + (ax - x) * f + w / 2, y + (ay - y) * f + w / 2, w))
        at = [ta - 1 + 0.01 * k for k in range(len(spec))]
    tid = f"t{len(seen)}"
    seen.append(tid)
    # whole pixels only, and inside the canvas
    spec = [(min(max(px - w / 2, 0), W - w), min(max(py - w / 2, 0), H - w), w)
            for px, py, w in spec]
    href = f"#r{row if row is not None else y // CELL}"
    out = [f'<rect id="{tid}" clip-path="{href}" fill="{inside}" opacity="0" '
           f'x="{spec[0][0]:.2f}" y="{spec[0][1]:.2f}" width="{spec[0][2]:.2f}" height="{spec[0][2]:.2f}">',
           f'<set attributeName="opacity" to="1" begin="{ta / HUND:.2f}s"/>\n']
    # the window, snapped to the dot as it is born, so the dot is never outside its own clip
    for n, v in zip("xywh", (spec[0][0], spec[0][1], spec[0][2], spec[0][2])):
        out.append(f'<set xlink:href="{href}" attributeName="{n}" to="{v:.2f}" '
                   f'begin="{ta / HUND:.2f}s"/>\n')
    # frames: each one moves the box, or its size, and the window follows the far corner
    for k, ((px, py, w), t) in enumerate(zip(spec[1:], at[1:]), 1):
        pp = spec[k - 1]
        out.append(f'<set attributeName="x" to="{px:.2f}" begin="{t:.2f}s"/>\n')
        out.append(f'<set attributeName="y" to="{py:.2f}" begin="{t:.2f}s"/>\n')
        out.append(f'<set attributeName="width" to="{w:.2f}" begin="{t:.2f}s"/>\n')
        out.append(f'<set attributeName="height" to="{w:.2f}" begin="{t:.2f}s"/>\n')
        if px + w != pp[0] + pp[2]:
            out.append(f'<set xlink:href="{href}" attributeName="width" to="{px + w:.2f}" '
                       f'begin="{t:.2f}s"/>\n')
        if py + w != pp[1] + pp[2]:
            out.append(f'<set xlink:href="{href}" attributeName="height" to="{py + w:.2f}" '
                       f'begin="{t:.2f}s"/>\n')
    return "".join(out) + "</rect>\n"


def land(x, y, inside, bx, by, ta):
    """One speck of a grown dot (or of a letter, in ink): it shows at the tick `ta`, right on the
    spot `bx, by` where the dot or the letter already is and no other way, so nothing fits a
    speck's own box to it and nothing takes it back, and it outlasts the burst that eats it.

    A speck is clipped to each row it overlaps, a clipped copy a row, and to no row at all where it
    is whole: a whole speck sits on whatever is behind it instead of being cut off at a window
    edge, which would put a line through a dot. Every clip is handed the speck's own corner."""
    w = min(DOT, W - x)
    tops = {int((by - DOT / 2) // CELL) + k for k in range(2)}
    if x + w <= W - CELL:
        tops = {int(y // CELL), int((y + DOT) // CELL)}
    tid = f"t{len(seen)}"
    seen.append(tid)
    out = [f'<rect id="{tid}" fill="{inside}" opacity="0" x="{x:.2f}" y="{y:.2f}" '
           f'width="{w:.2f}" height="{DOT:.2f}">',
           f'<set attributeName="opacity" to="1" begin="{ta / HUND:.2f}s"/>\n']
    for row in sorted(tops):
        if row < 0 or row > ROWS:
            continue
        for n, v in (("x", x), ("y", y), ("width", w), ("height", DOT)):
            out.append(f'<set xlink:href="#r{row}" attributeName="{n}" to="{v:.2f}" '
                       f'begin="{ta / HUND:.2f}s"/>\n')
    return "".join(out) + "</rect>\n"


def squeeze(x, y, t, t_end):
    """A grown dot's frames as the flood passes it: from the cell down to a stub, a side at a time,
    so both the dot and the watermark's copy of it shrink the same way."""
    spec, at = [], []
    for k in range(16, 0, -1):
        f = GROWTH[k]
        w = DOT + (CELL - DOT) * f
        spec.append((x + (CELL - w) / 2, y + (CELL - w) / 2, w))
        at.append(t + (t_end - t) * (16 - k) / 16)
    order = sorted(range(len(spec)), key=lambda k: spec[k][2])
    return [(p[0], p[1], p[2]) for p in (spec[k] for k in order)], [spec[k][2] for k in order]


def main():
    order = sorted(tiles(), key=lambda c: c[2])
    take = {(x, y): t for x, y, t in to_take()}
    out = [head()]
    field = []                 # grey dots, end to end
    out_wm = []                # the name
    wave = []                  # the water: the page uncovered, and the ink of the name

    # the page comes up behind the field, from the bottom of the canvas up, a row a frame and the
    # lowest row first: each row's band lifts onto its own row and the band above lifts onto the
    # row below it. Where the page has come it is behind the dots already on the canvas, so a dot
    # is hidden by page only once the dot is there to hide.
    rows = sorted({y for _, y in take})
    # the higher the row, the sooner its band lands, and every band comes down *under* the ones
    # already on the canvas: a band is only ever as tall as the canvas, so the ones standing on
    # the bottom edge would be off the bottom of a shorter canvas and the sheet would go grey. The
    # top band of the canvas is the page itself, whole, and it lands first.
    for n, row in enumerate(rows + [None]):
        at = START + 0.024 * n
        out.append(page(row if row is not None else 0, at))

    # the field: a dot each, sliding in and growing. A dot with room behind it leaves a dashed
    # wake; where the water is still behind it, it is only a dot.
    left = [None, *[order[k + 1][2] for k in range(len(order) - 1)]]
    left.append(None)
    for k, (x, y, e) in enumerate(order):
        nxt, nxt2 = left[k], left[k + 1]
        jx, jy = x + 7 * hashf(x, y, 7), y + 7 * hashf(x, y, 8)
        if nxt is not None and e + 1 + 4 + 4 < min(nxt, (nxt2 if nxt2 is not None else e + 999)):
            field.append(draw((x + 20, y + 60, DOT, (jx, jy), e + 1), GHOST, y // CELL))

    # the flood: the dots give way as the water climbs, a dot at a time, from the side the water
    # comes. A dot is reduced to its bare `DOT` on the spot while the water is still a burst away
    # and for the whole of the climb, so the page hears the tide before it sees it. There are no
    # white copies anywhere: anything of mine that covered the paper greyed the paper out.
    t_end = max(take.values())
    for (x, y), t in sorted(take.items(), key=lambda c: c[1]):
        for k, (dx, dy) in enumerate(((0, 0), (0, DOT), (DOT, 0), (DOT, DOT))):
            px, py = x + dx, y + dy
            if not (0 <= px < W and 0 <= py < H):
                continue
            out.append(land(px, py, GHOST, x, y, t))

    # the name: each spelling cell is written, left to right, and at the tick the water climbs its
    # column it is taken by the same landing as a field dot's, only in ink
    t_wm = WATERMARK - 320          # the letters start through the water, not before it
    for x, y in sorted(INKED, key=lambda p: (p[0], p[1])):
        b = t_wm + 3 * (x - X0) + 1.5 * (y - Y0) + 3 * hashf(x, y, 6)
        out_wm.append(f'<rect x="{x}" y="{y}" width="{DOT:.2f}" height="{DOT:.2f}" fill="{INK}" '
                      f'opacity="0"><set attributeName="opacity" to="1" begin="{b / HUND:.2f}s"/>'
                      f'<set attributeName="width" to="{CELL}" begin="{(b + 4) / HUND:.2f}s"/>'
                      f'<set attributeName="height" to="{CELL}" begin="{(b + 4) / HUND:.2f}s"/>'
                      f'</rect>\n')
        # the name is eaten left to right, a cell every third of a second behind the one before
        w = b + 20 + 1.5 * (y - Y0)
        for k, (dx, dy) in enumerate(((0, 0), (0, DOT), (DOT, 0), (DOT, DOT))):
            wave.append(land(x + dx, y + dy, INK, x, y, w))

    out += [*out_wm, *field, *wave]
    out.append('</svg>\n')
    return "".join(out)


if __name__ == "__main__":
    open("banner-tide.svg", "w").write(main())
