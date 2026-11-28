#!/usr/bin/env python3
"""

make_tide.py  ·  builds banner-tide.svg, a variant of the banner that comes in as a tide.

An empty canvas with a strip of ink along its foot. The strip runs out, the page rises, and a tide
of grey dots breaks out of the top-left corner: a steep diagonal front, ragging with the dots' own
arrival times, that grows its dots as it goes. Then the water comes back in from the left and eats.

A dot is never painted and never grows into white: it is already in its cell as a bare `DOT`, is
seen to be there when the water is a burst away, and the burst takes it from the side it comes,
showing more of it, until it and the dot are a whole cell of page. The water is shallow enough to
cut across the name as it is typed, so the name gives way half written; nothing is laid over a dot.

Everything is SMIL and inline attributes: GitHub serves this through an <img>, so no JS, no CSS
keyframes, no external font. The lattice is the banner's own, and the frame is a hundredth of a
second (`HUND`).

Six things about Chromium are load-bearing here, every one of them found the hard way:
  · An element may carry ONE `set` on a property. Put a second on the same property and the element
    keeps its first frame for good, so a dot meant to fade stays hidden; hand a dot its one `set`
    and let something else cover it.
  · Never point a clip at a speck from rest. Every speck writes its own corner into the clip holding
    it, at the tick it appears, or the clip cuts it to nothing.
  · Same tick, same property, across two clips (a speck that straddles a row) and only one applies.
  · `clipPath` in `defs` only, and a window clip that is a frame of no height never paints anything
    under it: each window takes in a cell above its row and reaches past the bottom.
  · Two timed changes to the same property need room between them. A hundredth of a second is only
    sampled in its last frame; a fade needs about a tenth.
  · `clip-path="url(#id)"` fails on this engine; `clip-path="#id"` works.
  · The page is a stack of full-height row bands, lifted off the bottom edge a band at a time,
    never one sheet laid over the field: under a sheet the field stops being painted at all.
"""
import math

CELL = 10
W, H = 1500, 400
COLS, ROWS = W // CELL, H // CELL

BG = "#f1f1f1"
INK = "#111111"
GHOST = "#c4c4c4"            # a dot on its way in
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

HUND = 100                   # ticks in the thousandths, so `set` actually fires
START = 0.10                 # when the page arrives: inside the first frames, an empty canvas

# ticks
SWEEP = 45                   # how far the tide's noise field swings a cell either way
WATERMARK = 1280             # the name is typed from here on, over about 4.5s
TAKE = 12.0                  # the water's fall, per row down the canvas: the front a shallow diagonal
ROW, STEP = 43, 46           # rows the tide is slowed on, so the blotches have room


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
    """(x, y, tick) of every cell of the canvas: a diagonal front with noise on it, so it rags, taken
    out of the two sine fields so it rags in blotches as well as grain, and held back a mile at the
    `ROW` lines so the blotches have the room to read."""
    out = []
    for row in range(ROWS + 1):
        for col in range(COLS + 1):
            x, y = col * CELL, row * CELL
            v = 0.5
            for _ in range(60):
                v -= (v - 0.5 - (1.7 - field(x, y)) * 0.2) / 2
            t = row * 6 + col * 2.2 + SWEEP * v + 6 * hashf(x, y)
            t = max(t, 120 + (row - ROW) * STEP)
            out.append((x, y, t))
    return out


def to_take():
    """(x, y, tick) of every cell the water eats, in its own order. The flood falls out of the top of
    the canvas and is shallow, so it runs across the whole width while it comes down: each column is
    about a tenth of a second behind the one before it, and the top rows are eaten first."""
    out = []
    for row in range(ROWS, Y0 // CELL - 9, -1):
        for col in range(COLS + 1):
            x, y = col * CELL, row * CELL
            out.append((x, y, row * TAKE + 10.5 * col + 2 * hashf(x, y, 4)))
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
    """One grey dot, `(x, y, st, A)` from the tick `ta`: it shows in the corner `x, y` as a `st`
    speck, grows to `CELL` over fifteen frames on the `GROWTH` pace, and eases to the box `A`, its
    centre kept in its cell so the corner never swings it. A grown dot is given its frames as
    `spec`, on the ticks that follow. It carries one `set` per property and outlasts its entry: what
    of it the water meets is cut away by the `land` specks and the page, so it is never taken back.

    `row` is the row of its window clip. It is born under that row's window, whose corner still has
    to be written, and a dot grown into the row below is caught by that row's window in turn."""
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

    # the page rises from the bottom of the canvas, a band a frame, the lowest row first. Nothing
    # is under a band yet but the page still to come, so no band can hide a dot: the field is all
    # drawn after every band. The last one is the canvas itself, whole, and the page from then on.
    rows = sorted({y for _, y in take})
    for n, row in enumerate(rows + [None]):
        at = START + 0.024 * n
        out.append(page(row if row is not None else 0, at))

    # the field: a dot each, sliding in and growing. A dot with the canvas behind it for a beat
    # slides in off its own cell and is seen to travel; where the tide is on its heels, it is only
    # a dot.
    left = [None, *[order[k + 1][2] for k in range(len(order) - 1)]]
    left.append(None)
    for k, (x, y, e) in enumerate(order):
        nxt, nxt2 = left[k], left[k + 1]
        jx, jy = x + 7 * hashf(x, y, 7), y + 7 * hashf(x, y, 8)
        if nxt is not None and e + 1 + 4 + 4 < min(nxt, (nxt2 if nxt2 is not None else e + 999)):
            field.append(draw((x + 20, y + 60, DOT, (jx, jy), e + 1), GHOST, y // CELL))

    # the water: the dot's corners, growing from the side it comes, so the page eats the dot. The
    # corners are in from the tick, so a dot half in its cell is only ever eaten halfway.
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
        w = b + 26 + 1.5 * (y - Y0)
        for k, (dx, dy) in enumerate(((0, 0), (0, DOT), (DOT, 0), (DOT, DOT))):
            wave.append(land(x + dx, y + dy, INK, x, y, w))

    out += [*out_wm, *field, *wave]
    out.append('</svg>\n')
    return "".join(out)


if __name__ == "__main__":
    open("banner-tide.svg", "w").write(main())
