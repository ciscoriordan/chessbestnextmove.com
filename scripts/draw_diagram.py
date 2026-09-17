#!/usr/bin/env python3
"""Draw the chess diagram on the landing page as inline SVG.

Usage:
    python3 scripts/draw_diagram.py

The position and the best move are set in the constants below. The script replaces
everything between the markers <!-- diagram:start --> and <!-- diagram:end --> in
index.html, so run it again after changing a constant instead of editing the SVG by hand.
The readout under the diagram (move, spoken move, evaluation and line) is plain HTML in
index.html and has to be updated to match.

Pieces are the Noto Sans Symbols 2 chess glyphs (fonts/NotoSansSymbols2-Chess.woff2),
converted to SVG paths so the diagram never depends on font loading and never falls back
to an emoji. A white piece is the solid glyph filled with paper under the outline glyph in
ink; a black piece is the solid glyph in ink (the app's design, section 6, PieceGlyph).
The arrow follows section 7 of the app's design document: shaft 0.20 of a square, tail
0.30 from the from-square's center, tip 0.10 before the to-square's center, head 0.44 long
and 0.56 wide, a knight move drawn as an L, and a paint order of dark edge, white halo and
cobalt fill inside one group.

The position was checked with Stockfish 19: White mates in 4 starting with Nf7+, and no
other move mates as fast.

Requirements: fontTools with brotli (python3 -m pip install fonttools brotli).
"""

from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

SITE = Path(__file__).resolve().parent.parent
PAGE = SITE / "index.html"
FONT = SITE / "fonts/NotoSansSymbols2-Chess.woff2"

FEN = "r3r2k/1p4pp/p1pq4/5bN1/2Q5/2P5/PP3PPP/3RR1K1 w - - 0 1"
MOVE_FROM = "g5"
MOVE_TO = "f7"
MOVE_CORNER = "g7"  # knight moves: the square where the L turns (two squares first)

S = 100  # square size in SVG units
PIECE_SCALE = 0.82  # glyph em size as a fraction of the square (design.md, PieceGlyph)

NAMES = {"k": "king", "q": "queen", "r": "rook", "b": "bishop", "n": "knight", "p": "pawn"}
OUTLINE = {"k": 0x2654, "q": 0x2655, "r": 0x2656, "b": 0x2657, "n": 0x2658, "p": 0x2659}
SOLID = {"k": 0x265A, "q": 0x265B, "r": 0x265C, "b": 0x265D, "n": 0x265E, "p": 0x265F}


def square_center(name: str) -> tuple[float, float]:
    file = ord(name[0]) - ord("a")
    rank = int(name[1])
    return (file + 0.5) * S, (8 - rank + 0.5) * S


def fmt(value: float) -> str:
    text = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def glyph_paths(font: TTFont) -> dict[str, str]:
    """Path data for each glyph, scaled to the square and centered on its bounding box."""
    glyphs = font.getGlyphSet()
    cmap = font.getBestCmap()
    upm = font["head"].unitsPerEm
    scale = PIECE_SCALE * S / upm
    paths = {}
    for kind in NAMES:
        # Center both glyphs of a kind on the outline glyph's box, so the paper fill of a
        # white piece lines up with its outline.
        outline_glyph = glyphs[cmap[OUTLINE[kind]]]
        bounds = BoundsPen(glyphs)
        outline_glyph.draw(bounds)
        x_min, y_min, x_max, y_max = bounds.bounds
        cx = (x_min + x_max) / 2
        cy = (y_min + y_max) / 2
        for style, table in (("outline", OUTLINE), ("solid", SOLID)):
            pen = SVGPathPen(glyphs, ntos=fmt)
            # Font units are y-up; SVG is y-down. Map the box center to (0, 0).
            transform = (scale, 0, 0, -scale, -cx * scale, cy * scale)
            glyphs[cmap[table[kind]]].draw(TransformPen(pen, transform))
            paths[f"{style}-{kind}"] = pen.getCommands()
    return paths


def parse_board(fen: str) -> list[tuple[str, str]]:
    placement = fen.split()[0]
    pieces = []
    for row, rank_text in enumerate(placement.split("/")):
        file = 0
        for char in rank_text:
            if char.isdigit():
                file += int(char)
                continue
            square = "abcdefgh"[file] + str(8 - row)
            pieces.append((square, char))
            file += 1
    return pieces


def describe(pieces: list[tuple[str, str]]) -> str:
    order = "kqrbnp"
    parts = []
    for color, test in (("White", str.isupper), ("Black", str.islower)):
        items = []
        for kind in order:
            squares = sorted(sq for sq, ch in pieces if test(ch) and ch.lower() == kind)
            if not squares:
                continue
            name = NAMES[kind] + ("s" if len(squares) > 1 else "")
            items.append(f"{name} {' '.join(squares)}" if len(squares) > 1 else f"{name} {squares[0]}")
        parts.append(f"{color}: " + ", ".join(items) + ".")
    return " ".join(parts)


def arrow_markup() -> str:
    tail_center = square_center(MOVE_FROM)
    corner = square_center(MOVE_CORNER)
    tip_center = square_center(MOVE_TO)

    def toward(a, b, distance):
        ax, ay = a
        bx, by = b
        length = ((bx - ax) ** 2 + (by - ay) ** 2) ** 0.5
        return ax + (bx - ax) / length * distance, ay + (by - ay) / length * distance

    tail = toward(tail_center, corner, 0.30 * S)
    tip = toward(tip_center, corner, 0.10 * S)
    head_length = 0.44 * S
    head_half = 0.28 * S
    base = toward(tip, corner, head_length)
    # The head's base runs across the second leg.
    dx, dy = tip[0] - base[0], tip[1] - base[1]
    length = (dx * dx + dy * dy) ** 0.5
    nx, ny = -dy / length, dx / length
    left = (base[0] + nx * head_half, base[1] + ny * head_half)
    right = (base[0] - nx * head_half, base[1] - ny * head_half)

    def pts(*points):
        return " ".join(f"{fmt(x)},{fmt(y)}" for x, y in points)

    def layer(expand, extra_class):
        # Expanding the outline: a wider shaft stroke, a tail pushed back, and a stroked head.
        shaft_width = 0.20 * S + 2 * expand
        start = toward(tail, corner, -expand) if expand else tail
        shaft = (
            f'<polyline points="{pts(start, corner, base)}" fill="none" '
            f'stroke-width="{fmt(shaft_width)}" stroke-linejoin="round" stroke-linecap="butt"/>'
        )
        head = f'<polygon points="{pts(left, tip, right)}"'
        if expand:
            head += f' stroke-width="{fmt(2 * expand)}" stroke-linejoin="round"'
        head += "/>"
        return f'<g class="{extra_class}">{shaft}{head}</g>'

    one_pixel = 2  # about one screen pixel at the diagram's usual display size
    return (
        '<g class="arrow">'
        + layer(0.05 * S + one_pixel, "arrow-edge")
        + layer(0.05 * S, "arrow-halo")
        + layer(0, "arrow-fill")
        + "</g>"
    )


def build_svg() -> str:
    font = TTFont(str(FONT))
    paths = glyph_paths(font)
    pieces = parse_board(FEN)

    out = []
    out.append(
        f'<svg class="diagram" viewBox="0 0 {8 * S} {8 * S}" role="img" '
        'aria-labelledby="diagram-title diagram-desc" xmlns="http://www.w3.org/2000/svg">'
    )
    out.append('<title id="diagram-title">Example position, White to move</title>')
    out.append(
        '<desc id="diagram-desc">'
        + describe(pieces)
        + f" A blue arrow shows the best move: knight from {MOVE_FROM} to {MOVE_TO}.</desc>"
    )
    out.append("<defs>")
    for key, data in paths.items():
        out.append(f'<path id="pc-{key}" d="{data}"/>')
    out.append("</defs>")

    out.append('<g class="squares">')
    for row in range(8):
        for file in range(8):
            dark = (row + file) % 2 == 1
            out.append(
                f'<rect class="{"sq-dark" if dark else "sq-light"}" x="{file * S}" y="{row * S}" '
                f'width="{S}" height="{S}"/>'
            )
    out.append("</g>")

    out.append('<g class="coords" aria-hidden="true">')
    for row in range(8):
        out.append(f'<text x="{fmt(0.06 * S)}" y="{fmt(row * S + 0.25 * S)}">{8 - row}</text>')
    for file in range(8):
        out.append(
            f'<text x="{fmt((file + 1) * S - 0.06 * S)}" y="{fmt(8 * S - 0.08 * S)}" '
            f'text-anchor="end">{"abcdefgh"[file]}</text>'
        )
    out.append("</g>")

    out.append('<g class="pieces">')
    for square, char in pieces:
        x, y = square_center(square)
        kind = char.lower()
        where = f'x="{fmt(x)}" y="{fmt(y)}"'
        if char.isupper():
            out.append(f'<use href="#pc-solid-{kind}" {where} class="piece-paper"/>')
            out.append(f'<use href="#pc-outline-{kind}" {where} class="piece-ink"/>')
        else:
            out.append(f'<use href="#pc-solid-{kind}" {where} class="piece-ink"/>')
    out.append("</g>")

    out.append(arrow_markup())
    out.append("</svg>")
    return "\n".join(out)


def main() -> None:
    page = PAGE.read_text()
    start = "<!-- diagram:start -->"
    end = "<!-- diagram:end -->"
    before, rest = page.split(start, 1)
    _, after = rest.split(end, 1)
    PAGE.write_text(before + start + "\n" + build_svg() + "\n" + end + after)
    print(f"Updated {PAGE.name}")


if __name__ == "__main__":
    main()
