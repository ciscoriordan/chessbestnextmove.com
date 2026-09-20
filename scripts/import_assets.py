#!/usr/bin/env python3
"""Copy the app's fonts into the site, and cut the site's icon images from the app icon.

Usage:
    python3 scripts/import_assets.py <path to the app's source checkout>
    python3 scripts/import_assets.py <path to the app's source checkout> <path to the text fonts>

The app checkout must contain App/Resources/Fonts and App/Resources/AppIcon.icon.
The script writes:

- fonts/NotoSansSymbols2-Chess.woff2 and its OFL text, from the app. The app
  bundles this face for the chess piece characters and it is the only face the
  app bundles; the site subsets it to the chess piece block (U+2654 to U+265F),
  which the OFL allows because the font has no Reserved Font Name.
- fonts/BricolageGrotesque-Variable-Latin.woff2, fonts/IBMPlexMono-*.woff2 and
  their OFL texts, ONLY when a second argument names a folder holding their
  released TrueType files. These two are the site's text faces, not the app's:
  the app sets its text in SF Pro and SF Mono, so nothing in the app checkout can
  rebuild them, and without that argument the committed WOFF2 files are left
  alone. IBM Plex Mono is only compressed to WOFF2 (no subsetting, no renaming,
  glyph and name data unchanged) because "Plex" is a Reserved Font Name and the
  fonts must ship unmodified; the compression is checked table by table and
  glyph by glyph. Bricolage Grotesque is subset to the Latin characters and
  punctuation the site uses, with every variation axis and layout feature kept,
  which the OFL allows because that font has no Reserved Font Name either.
- images/icon-96.png, the mark in the site header, at three times its 32 px box.
- images/apple-touch-icon-180.png, the icon iOS and iPadOS use for a web clip.

images/app-icon-1024.png IS NOT GENERATED HERE, AND IS NOT DERIVED FROM ANYTHING
IN THE APP CHECKOUT. It is the app icon exported from Icon Composer at 1024 px,
committed to this repository as a source file. The app icon is an Icon Composer
document, App/Resources/AppIcon.icon, holding two flat SVG layers, and what
Icon Composer draws from them is not those layers: it adds the glass highlight
on the arrow, the drop shadow under it, the edge lighting and the rounded mask.
None of that can be reproduced by rendering the SVGs, so the export is a real
input. Re-export it from Icon Composer and commit it whenever the app icon
changes; do not delete it as a build product and do not try to regenerate it.

The app checkout is still needed for the icon: App/Resources/AppIcon.icon/Assets/board.svg
gives the board color behind the rounded corners, which is what fills the corners
of the Apple touch icon.

The favicon is a separate drawing, not a resized app icon, because a resized app
icon does not survive 16 px. See scripts/draw_favicon.py.

Requirements: fontTools with brotli, and Pillow (python3 -m pip install fonttools brotli pillow).
"""

import hashlib
import shutil
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.ttLib import woff2
from PIL import Image

SITE = Path(__file__).resolve().parent.parent

LATIN_UNICODES = (
    "U+0020-007E,U+00A0-00FF,U+0131,U+0152-0153,U+02C6,U+02DA,U+02DC,"
    "U+2002-2014,U+2018-201E,U+2022,U+2026,U+2032-2033,U+2039-203A,U+2044,"
    "U+20AC,U+2122,U+2190-2193,U+2212,U+2215,U+25A0"
)
CHESS_UNICODES = "U+2654-265F"

# The site header's mark is a 32 px box, so 96 px covers a three times display.
# The Apple touch icon is the size iOS and iPadOS ask for.
HEADER_MARK_SIZE = 96
TOUCH_ICON_SIZE = 180


def compress_unmodified(source: Path, target: Path) -> None:
    woff2.compress(str(source), str(target))
    # Check that decompressing gives back the same tables (the WOFF2 container is lossless).
    original = TTFont(str(source), recalcBBoxes=False, recalcTimestamp=False)
    roundtrip = TTFont(str(target), recalcBBoxes=False, recalcTimestamp=False)
    # The WOFF2 format drops a DSIG table (a signature cannot survive recompression), the head
    # table's whole-file checksum changes, and head.flags gains bit 11, which the WOFF2
    # specification sets to mark a lossless conversion. Everything else must come back unchanged.
    for tag in original.keys():
        if tag in ("GlyphOrder", "DSIG"):
            continue
        if tag == "head":
            for field in ("fontRevision", "unitsPerEm", "created", "modified", "macStyle", "xMin", "yMin", "xMax", "yMax"):
                if getattr(original["head"], field) != getattr(roundtrip["head"], field):
                    raise SystemExit(f"{target.name}: head.{field} changed during WOFF2 compression")
            if (original["head"].flags | 0x0800) != (roundtrip["head"].flags | 0x0800):
                raise SystemExit(f"{target.name}: head.flags changed during WOFF2 compression")
            continue
        a = original.getTableData(tag)
        b = roundtrip.getTableData(tag)
        if tag in ("glyf", "loca"):
            # Transformed tables are rebuilt; compare the parsed glyph outlines instead.
            continue
        if a != b:
            raise SystemExit(f"{target.name}: table {tag} changed during WOFF2 compression")
    glyphs_a = original["glyf"]
    glyphs_b = roundtrip["glyf"]
    for name in original.getGlyphOrder():
        if glyphs_a[name].compile(glyphs_a) != glyphs_b[name].compile(glyphs_b):
            raise SystemExit(f"{target.name}: glyph {name} changed during WOFF2 compression")


def subset_to_woff2(source: Path, target: Path, unicodes: str) -> None:
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["*"]
    options.name_IDs = ["*"]
    options.name_legacy = True
    options.name_languages = ["*"]
    options.notdef_outline = True
    options.recalc_timestamp = False
    font = subset.load_font(str(source), options)
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=subset.parse_unicodes(unicodes))
    subsetter.subset(font)
    subset.save_font(font, str(target), options)


def board_corner_color(board_svg: Path) -> str:
    """The color of the app icon's board at all four corners of the square.

    The board layer is flat rectangles: one covering the whole canvas and one per
    dark square of the checker. Icon Composer then masks the square into a rounded
    shape, so the corners of the export are transparent and the Apple touch icon
    has to put them back. This reads the color rather than repeating it here, and
    fails loudly if the four corners ever stop agreeing, because a checker whose
    corners differ cannot be filled back in with one color.
    """
    root = ElementTree.parse(board_svg).getroot()
    width = float(root.get("width"))
    height = float(root.get("height"))
    rectangles = [
        (
            float(rect.get("x", 0)),
            float(rect.get("y", 0)),
            float(rect.get("width")),
            float(rect.get("height")),
            rect.get("fill"),
        )
        for rect in root.iter("{http://www.w3.org/2000/svg}rect")
    ]
    fills = set()
    for corner_x, corner_y in ((0.5, 0.5), (width - 0.5, 0.5),
                               (0.5, height - 0.5), (width - 0.5, height - 0.5)):
        covering = [
            fill for x, y, w, h, fill in rectangles
            if x <= corner_x <= x + w and y <= corner_y <= y + h
        ]
        if not covering:
            raise SystemExit(f"{board_svg.name}: no rectangle covers the corner at {corner_x}, {corner_y}")
        fills.add(covering[-1])  # the last one drawn is the one on top
    if len(fills) != 1:
        raise SystemExit(f"{board_svg.name}: the four corners are no longer one color: {sorted(fills)}")
    return fills.pop()


def write_icons(export: Path, board_svg: Path, images_out: Path) -> None:
    with Image.open(export) as icon:
        icon = icon.convert("RGBA")
        if icon.size != (1024, 1024):
            raise SystemExit(f"{export.name}: expected a 1024 px export, found {icon.width}x{icon.height}")
        if icon.getpixel((0, 0))[3] != 0:
            raise SystemExit(f"{export.name}: the corners are not transparent, so this is not the square export")

        # The header mark keeps the export's own rounded mask and its transparent
        # corners, and the stylesheet does not round it again: the image carries the
        # shape and the edge lighting that go with it.
        icon.resize((HEADER_MARK_SIZE, HEADER_MARK_SIZE), Image.Resampling.LANCZOS).save(
            images_out / f"icon-{HEADER_MARK_SIZE}.png", optimize=True
        )

        # The Apple touch icon must be an opaque square with square corners: iOS and
        # iPadOS round it themselves, and transparent corners come out as black ones.
        # Filling with the board color behind the mask puts back exactly what the mask
        # took away, and the part that does not match the export's edge lighting is
        # outside the rounding the system applies, so it is never shown.
        touch = Image.new("RGBA", (TOUCH_ICON_SIZE, TOUCH_ICON_SIZE), board_corner_color(board_svg))
        touch.alpha_composite(icon.resize((TOUCH_ICON_SIZE, TOUCH_ICON_SIZE), Image.Resampling.LANCZOS))
        touch.convert("RGB").save(images_out / f"apple-touch-icon-{TOUCH_ICON_SIZE}.png", optimize=True)


def write_app_fonts(fonts_in: Path, fonts_out: Path) -> list:
    """The one face the app bundles: Noto Sans Symbols 2, for the chess pieces."""
    subset_to_woff2(
        fonts_in / "NotoSansSymbols2-Regular.ttf",
        fonts_out / "NotoSansSymbols2-Chess.woff2",
        CHESS_UNICODES,
    )
    shutil.copyfile(fonts_in / "NotoSansSymbols2-OFL.txt", fonts_out / "NotoSansSymbols2-OFL.txt")
    return [fonts_out / "NotoSansSymbols2-Chess.woff2", fonts_out / "NotoSansSymbols2-OFL.txt"]


def write_text_fonts(sources: Path, fonts_out: Path) -> list:
    """The site's own text faces, from a folder holding their released TrueType files."""
    written = []
    for weight in ("Regular", "Medium", "SemiBold"):
        compress_unmodified(sources / f"IBMPlexMono-{weight}.ttf", fonts_out / f"IBMPlexMono-{weight}.woff2")
        written.append(fonts_out / f"IBMPlexMono-{weight}.woff2")
    subset_to_woff2(
        sources / "BricolageGrotesque-Variable.ttf",
        fonts_out / "BricolageGrotesque-Variable-Latin.woff2",
        LATIN_UNICODES,
    )
    written.append(fonts_out / "BricolageGrotesque-Variable-Latin.woff2")
    for name in ("BricolageGrotesque-OFL.txt", "IBMPlexMono-OFL.txt"):
        shutil.copyfile(sources / name, fonts_out / name)
        written.append(fonts_out / name)
    return written


def main() -> None:
    if not 2 <= len(sys.argv) <= 3:
        raise SystemExit(__doc__)
    app = Path(sys.argv[1]).expanduser().resolve()
    text_fonts = Path(sys.argv[2]).expanduser().resolve() if len(sys.argv) == 3 else None
    fonts_in = app / "App/Resources/Fonts"
    icon_document = app / "App/Resources/AppIcon.icon"
    if not fonts_in.is_dir() or not icon_document.is_dir():
        raise SystemExit(f"Not an app checkout: {app}")
    if text_fonts is not None and not text_fonts.is_dir():
        raise SystemExit(f"Not a folder of text font sources: {text_fonts}")
    export = SITE / "images/app-icon-1024.png"
    if not export.is_file():
        raise SystemExit(
            f"{export.relative_to(SITE)} is missing. It is the app icon exported from Icon "
            "Composer at 1024 px and lives in this repository; nothing here can regenerate it."
        )

    fonts_out = SITE / "fonts"
    fonts_out.mkdir(exist_ok=True)
    written = write_app_fonts(fonts_in, fonts_out)
    if text_fonts is not None:
        written += write_text_fonts(text_fonts, fonts_out)

    images_out = SITE / "images"
    images_out.mkdir(exist_ok=True)
    write_icons(export, icon_document / "Assets/board.svg", images_out)
    written += [
        images_out / f"icon-{HEADER_MARK_SIZE}.png",
        images_out / f"apple-touch-icon-{TOUCH_ICON_SIZE}.png",
    ]

    for path in written:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        print(f"{path.relative_to(SITE)}  {path.stat().st_size:>8} bytes  sha256 {digest}")
    if text_fonts is None:
        print("\nBricolage Grotesque and IBM Plex Mono were left alone: the app does not bundle "
              "them, so their TrueType sources have to be named as a second argument to rebuild "
              "the WOFF2 files in fonts/.")
    print(f"\n{export.relative_to(SITE)} was read, not written. Re-export it from Icon Composer "
          "when the app icon changes.")
    print("The favicon is drawn separately: python3 scripts/draw_favicon.py")


if __name__ == "__main__":
    main()
