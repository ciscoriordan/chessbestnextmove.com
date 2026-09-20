#!/usr/bin/env python3
"""Import the site's typeface, and cut the site's icon images from the app icon.

Usage:
    python3 scripts/import_assets.py <path to the app's source checkout>
    python3 scripts/import_assets.py <path to the app's source checkout> <path to the typeface>

The app checkout must contain App/Resources/Fonts and App/Resources/AppIcon.icon.
The script writes:

- fonts/NotoSansSymbols2-OFL.txt, from the app. Noto Sans Symbols 2 is the one
  typeface the app bundles, for the chess piece characters that the system font
  does not have, and the Source Code page links this license text for it. The
  website itself does not load that font: it draws no chess characters.
- fonts/GFSDidot-Regular.woff2 and fonts/GFSDidot-OFL.txt, ONLY when a second
  argument names a folder holding GFSDidot-Regular.ttf and its OFL.txt. GFS Didot
  is the website's display typeface and nothing in the app checkout can rebuild
  it; without that argument the committed WOFF2 file is left alone. Its released
  TrueType file and license are published by the Greek Font Society through the
  Google Fonts repository, at ofl/gfsdidot/ in github.com/google/fonts.

  The font is compressed to WOFF2 and nothing else: no subsetting and no
  renaming. "GFS Didot" is a Reserved Font Name under the SIL Open Font License,
  so a changed copy may not carry that name, and the compression is therefore
  checked table by table and glyph by glyph. At 55 kB whole it is smaller than a
  subset of most text faces, so nothing is lost by shipping all of it.
- images/icon-96.png and images/icon-384.png, the mark in the site header and the larger
  mark above the title of the home page, each at three times the box it is drawn in.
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
The mark above the home page's title is cut from that export, like the other two.

The app checkout is still needed for the icon: App/Resources/AppIcon.icon/Assets/board.svg
gives the board color behind the rounded corners, which is what fills the corners
of the Apple touch icon.

The favicon is a separate drawing, not a resized app icon, because a resized app
icon does not survive 16 px. See scripts/draw_favicon.py.

The screenshots on the home page come from scripts/import_screenshots.py.

Requirements: fontTools with brotli, and Pillow (python3 -m pip install fonttools brotli pillow).
"""

import hashlib
import shutil
import sys
import xml.etree.ElementTree as ElementTree
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.ttLib import woff2
from PIL import Image

SITE = Path(__file__).resolve().parent.parent

# The site header's mark is a 32 px box and the home page's mark is a 116 px box, so 96 px
# and 384 px cover a three times display of each. The Apple touch icon is the size iOS and
# iPadOS ask for.
HEADER_MARK_SIZE = 96
HERO_MARK_SIZE = 384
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
        for size in (HEADER_MARK_SIZE, HERO_MARK_SIZE):
            icon.resize((size, size), Image.Resampling.LANCZOS).save(
                images_out / f"icon-{size}.png", optimize=True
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
    """The license text of the one face the app bundles: Noto Sans Symbols 2.

    The app uses it for the chess piece characters. The website draws no chess
    characters, so it does not load the font, but the Source Code page credits it
    with the rest of the app's third-party components and links this text.
    """
    shutil.copyfile(fonts_in / "NotoSansSymbols2-OFL.txt", fonts_out / "NotoSansSymbols2-OFL.txt")
    return [fonts_out / "NotoSansSymbols2-OFL.txt"]


def write_text_fonts(sources: Path, fonts_out: Path) -> list:
    """The site's display typeface, from a folder holding its released TrueType file."""
    compress_unmodified(sources / "GFSDidot-Regular.ttf", fonts_out / "GFSDidot-Regular.woff2")
    shutil.copyfile(sources / "OFL.txt", fonts_out / "GFSDidot-OFL.txt")
    return [fonts_out / "GFSDidot-Regular.woff2", fonts_out / "GFSDidot-OFL.txt"]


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
        raise SystemExit(f"Not a folder holding GFSDidot-Regular.ttf and OFL.txt: {text_fonts}")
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
        images_out / f"icon-{HERO_MARK_SIZE}.png",
        images_out / f"apple-touch-icon-{TOUCH_ICON_SIZE}.png",
    ]

    for path in written:
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        print(f"{path.relative_to(SITE)}  {path.stat().st_size:>8} bytes  sha256 {digest}")
    if text_fonts is None:
        print("\nGFS Didot was left alone: the app does not bundle it, so its TrueType source has "
              "to be named as a second argument to rebuild fonts/GFSDidot-Regular.woff2.")
    print(f"\n{export.relative_to(SITE)} was read, not written. Re-export it from Icon Composer "
          "when the app icon changes.")
    print("The favicon is drawn separately: python3 scripts/draw_favicon.py")
    print("The screenshots come from: python3 scripts/import_screenshots.py <captured screenshots>")


if __name__ == "__main__":
    main()
