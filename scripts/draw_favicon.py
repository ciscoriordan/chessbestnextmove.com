#!/usr/bin/env python3
"""Draw the favicon: images/favicon.svg and the PNG fallbacks beside it.

Usage:
    python3 scripts/draw_favicon.py

The favicon is the app icon's mark redrawn for small sizes. It is not a resized
copy of the app icon, and it must not become one: at 16 px a straight resize of
the 1024 px icon loses the arrowhead, which dissolves into an ambiguous green
tick, and turns the 3x3 board into noise. What survives at 16 px has to be drawn
for 16 px.

Three things are the same as the app icon, so the two read as one mark: the
green (ARROW), the dark board colors, and the shape of the arrow, a knight's
move that rises and turns right. Three things are deliberately different:

- The arrow is much larger relative to the canvas. An app icon needs empty space
  inside the springboard mask; a favicon does not, so the arrow here fills about
  seven eighths of the width instead of the app icon's two fifths, the shaft is
  proportionally nearly three times thicker, and the arrowhead is nearly two
  thirds of the canvas tall. At 16 px that gives a 4 px shaft and an arrowhead
  whose barbs clear the shaft by 3 px above and below.
- The board is 4x4 rather than the app icon's 3x3, and its dark squares are
  darker than the app's. 4x4 cells are 16 units wide, which is a whole number of
  pixels at 16, 32 and 48 px, so the checker stays crisp instead of smearing
  across pixel boundaries the way 3x3 cells (5 1/3 px at 16 px) do. The extra
  contrast is what keeps the checker visible at all once it is 4 px wide.
- The canvas is a full square with no rounded corners. Rounding costs three
  pixels per corner at 16 px and reads as damage rather than as a tile, and a
  board is square anyway.

Every coordinate below is a whole number of units in a 64-unit canvas, that is a
multiple of 0.25 px at 16 px, and the ones that matter are multiples of 4 units,
one whole pixel at 16 px. Keep it that way when changing anything here, then
render and look at the actual pixels at 16 px before calling it done.

Whole pixels alone are not enough. The arrowhead's two long edges are diagonals,
and a diagonal's slope decides whether it rasterizes into a readable staircase or
into a smear. So the head is exactly as long as it is tall from the center line
outward: HEAD_TIP_X - HEAD_BASE_X equals HEAD_HALF_HEIGHT, which puts both edges
at 45 degrees. A shallower head was tried first, 6 px long with barbs clearing
the shaft by 2 px. At 16 px its barbs collapsed into one stray pixel above the
shaft and one below, and its point went blunt, so the mark read as a nub rather
than as an arrow. Keep the 45 degrees, and keep the barbs at 3 px.

The arrow is ONE closed filled path with no strokes, for the same reason
arrow.svg in the app is: a stroked path plus a separate filled triangle gets
joined by some renderers into one contour with a line drawn between the two
subpaths. Do not reintroduce a second subpath.

Requirements: Pillow (python3 -m pip install pillow).
"""

import hashlib
import math
from pathlib import Path

from PIL import Image, ImageDraw

SITE = Path(__file__).resolve().parent.parent

# The canvas, in units. All geometry below is in these units.
CANVAS = 64

# Colors. ARROW and BOARD_LIGHT are the app icon's own values, from
# App/Resources/AppIcon.icon/Assets/arrow.svg and .../board.svg. BOARD_DARK is
# darker than the app icon's #302E2B on purpose: at 16 px the app's pair of
# board colors differ by too little to be seen at all, and an invisible checker
# is not a board.
ARROW = "#9BDF5A"
BOARD_LIGHT = "#3B3935"
BOARD_DARK = "#262421"

# The board: cells per side. The top left cell is BOARD_LIGHT, as in the app icon.
BOARD_CELLS = 4

# The arrow. SHAFT_LEFT/SHAFT_RIGHT are the vertical shaft's two edges, so the
# shaft is 16 units wide and its half-width, 8, is also the radius of the turn at
# the top and of the round cap at the bottom. SHAFT_TOP is the top edge of the
# horizontal run, which puts its center line at SHAFT_TOP + 8 = 24. Together these
# leave 4 units, one pixel at 16 px, clear on all four sides of the canvas: the
# left edge of the shaft, the bottom of its cap, the upper barb and the point each
# stop one pixel short of the edge.
SHAFT_LEFT = 4
SHAFT_RIGHT = 20
SHAFT_TOP = 16
CAP_CENTER_Y = 52       # center of the semicircular cap; the cap ends 8 units below
HEAD_BASE_X = 40        # where the arrowhead's back edge crosses the shaft
HEAD_TIP_X = 60         # the point of the arrowhead
HEAD_HALF_HEIGHT = 20   # half of the arrowhead's back edge, 12 units past each shaft edge

# PNG fallback sizes, for browsers that do not take an SVG favicon.
PNG_SIZES = (16, 32, 48)

# Supersampling factor for the PNG fallbacks. Every edge in the geometry lands on
# a whole subpixel at this factor for all three sizes, and box downsampling then
# averages exact areas, which is what a rasterizer's antialiasing does. Do not
# switch to LANCZOS here: it rings, and a 16 px favicon has no pixels to spare.
SUPERSAMPLE = 16


def arrow_segments():
    """The arrow as one closed contour: straight runs and two circular arcs.

    Each item is either ("line", (x, y)) for a straight run to that point, or
    ("arc", (cx, cy), r, start_degrees, end_degrees) sweeping from start to end
    through increasing angles, with angles measured in the SVG's coordinate
    system, where y grows downward. The contour starts at the first point
    returned and closes back onto it.
    """
    half = (SHAFT_RIGHT - SHAFT_LEFT) / 2
    center_x = SHAFT_LEFT + half           # center line of the vertical shaft
    center_y = SHAFT_TOP + half            # center line of the horizontal run
    start = (SHAFT_LEFT, CAP_CENTER_Y)
    return start, [
        # Up the outside of the vertical shaft to where the turn begins.
        ("line", (SHAFT_LEFT, SHAFT_TOP + half)),
        # The outside of the turn: a quarter circle from pointing left to pointing up.
        ("arc", (center_x, center_y), half, 180.0, 270.0),
        # Right along the top of the horizontal run, to the back of the arrowhead.
        ("line", (HEAD_BASE_X, SHAFT_TOP)),
        # The arrowhead: up to the upper barb, out to the point, down to the lower barb.
        ("line", (HEAD_BASE_X, center_y - HEAD_HALF_HEIGHT)),
        ("line", (HEAD_TIP_X, center_y)),
        ("line", (HEAD_BASE_X, center_y + HEAD_HALF_HEIGHT)),
        # Back to the underside of the horizontal run and left to the inside corner,
        # which is sharp, as it is on a round-joined stroke.
        ("line", (HEAD_BASE_X, SHAFT_TOP + 2 * half)),
        ("line", (SHAFT_RIGHT, SHAFT_TOP + 2 * half)),
        # Down the inside of the vertical shaft.
        ("line", (SHAFT_RIGHT, CAP_CENTER_Y)),
        # The round cap at the bottom: a half circle back to the starting point.
        ("arc", (center_x, CAP_CENTER_Y), half, 0.0, 180.0),
    ]


def arrow_path_data():
    """The same contour as an SVG path, with real arc commands."""
    start, segments = arrow_segments()
    parts = [f"M {_n(start[0])} {_n(start[1])}"]
    for segment in segments:
        if segment[0] == "line":
            x, y = segment[1]
            parts.append(f"L {_n(x)} {_n(y)}")
        else:
            _, center, radius, _, end_degrees = segment
            x = center[0] + radius * math.cos(math.radians(end_degrees))
            y = center[1] + radius * math.sin(math.radians(end_degrees))
            # large-arc-flag 0: both arcs here are a half circle or less.
            # sweep-flag 1: increasing angle, which is clockwise on screen.
            parts.append(f"A {_n(radius)} {_n(radius)} 0 0 1 {_n(x)} {_n(y)}")
    parts.append("Z")
    return " ".join(parts)


def arrow_polygon(steps=64):
    """The same contour flattened to points, for drawing with Pillow."""
    start, segments = arrow_segments()
    points = [start]
    for segment in segments:
        if segment[0] == "line":
            points.append(segment[1])
        else:
            _, center, radius, start_degrees, end_degrees = segment
            for step in range(1, steps + 1):
                angle = math.radians(start_degrees + (end_degrees - start_degrees) * step / steps)
                points.append((center[0] + radius * math.cos(angle),
                               center[1] + radius * math.sin(angle)))
    return points


def board_cells():
    """The dark squares of the checker, as (x, y, width, height) in units."""
    size = CANVAS / BOARD_CELLS
    return [(column * size, row * size, size, size)
            for row in range(BOARD_CELLS)
            for column in range(BOARD_CELLS)
            if (row + column) % 2 == 1]


def _n(value):
    """A number for an SVG attribute, without a trailing .0."""
    return f"{value:g}"


def write_svg(target):
    squares = "\n".join(
        f'  <rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" fill="{BOARD_DARK}"/>'
        for x, y, w, h in board_cells()
    )
    target.write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {CANVAS} {CANVAS}"'
        f' width="{CANVAS}" height="{CANVAS}">\n'
        "  <!-- Generated by scripts/draw_favicon.py. Edit the constants there, not this file.\n"
        "       The app icon's mark redrawn for 16 px: a bigger arrow on a coarser, higher\n"
        "       contrast board, with the shaft and the board on whole pixels at 16, 32 and\n"
        "       48 px and the arrowhead's edges at 45 degrees. -->\n"
        f'  <rect width="{CANVAS}" height="{CANVAS}" fill="{BOARD_LIGHT}"/>\n'
        f"{squares}\n"
        f'  <path d="{arrow_path_data()}" fill="{ARROW}"/>\n'
        "</svg>\n",
        encoding="utf-8",
    )


def write_pngs(directory):
    polygon = arrow_polygon()
    for size in PNG_SIZES:
        scale = size * SUPERSAMPLE / CANVAS
        big = Image.new("RGB", (size * SUPERSAMPLE,) * 2, BOARD_LIGHT)
        draw = ImageDraw.Draw(big)
        for x, y, w, h in board_cells():
            draw.rectangle(
                [x * scale, y * scale, (x + w) * scale - 1, (y + h) * scale - 1],
                fill=BOARD_DARK,
            )
        draw.polygon([(x * scale, y * scale) for x, y in polygon], fill=ARROW)
        big.resize((size, size), Image.Resampling.BOX).save(
            directory / f"favicon-{size}.png", optimize=True
        )


def main():
    images = SITE / "images"
    images.mkdir(exist_ok=True)
    write_svg(images / "favicon.svg")
    write_pngs(images)
    for path in [images / "favicon.svg"] + [images / f"favicon-{size}.png" for size in PNG_SIZES]:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        print(f"{path.relative_to(SITE)}  {path.stat().st_size:>6} bytes  sha256 {digest}")


if __name__ == "__main__":
    main()
