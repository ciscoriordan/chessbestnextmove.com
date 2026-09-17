#!/usr/bin/env python3
"""Copy the app's fonts and icon into the site, in web formats.

Usage:
    python3 scripts/import_assets.py <path to the app's source checkout>

The app checkout must contain App/Resources/Fonts and
App/Resources/Assets.xcassets/AppIcon.appiconset. The script writes:

- fonts/*.woff2 and fonts/*-OFL.txt
  * IBM Plex Mono: the TrueType files are only compressed to WOFF2 (no subsetting,
    no renaming, glyph and name data unchanged), because "Plex" is a Reserved
    Font Name and the fonts must ship unmodified.
  * Bricolage Grotesque: subset to the Latin characters and punctuation the site
    uses, with every variation axis and layout feature kept. Allowed by the OFL:
    the font has no Reserved Font Name.
  * Noto Sans Symbols 2: subset to the chess piece block (U+2654 to U+265F).
    Allowed by the OFL: the font has no Reserved Font Name.
- images/icon-*.png and images/icon-dark-*.png, resized from the 1024 px app icon.

Requirements: fontTools with brotli, and Pillow (python3 -m pip install fonttools brotli pillow).
"""

import hashlib
import shutil
import sys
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


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    app = Path(sys.argv[1]).expanduser().resolve()
    fonts_in = app / "App/Resources/Fonts"
    icons_in = app / "App/Resources/Assets.xcassets/AppIcon.appiconset"
    if not fonts_in.is_dir() or not icons_in.is_dir():
        raise SystemExit(f"Not an app checkout: {app}")

    fonts_out = SITE / "fonts"
    fonts_out.mkdir(exist_ok=True)
    for weight in ("Regular", "Medium", "SemiBold"):
        compress_unmodified(fonts_in / f"IBMPlexMono-{weight}.ttf", fonts_out / f"IBMPlexMono-{weight}.woff2")
    subset_to_woff2(
        fonts_in / "BricolageGrotesque-Variable.ttf",
        fonts_out / "BricolageGrotesque-Variable-Latin.woff2",
        LATIN_UNICODES,
    )
    subset_to_woff2(
        fonts_in / "NotoSansSymbols2-Regular.ttf",
        fonts_out / "NotoSansSymbols2-Chess.woff2",
        CHESS_UNICODES,
    )
    for name in ("BricolageGrotesque-OFL.txt", "IBMPlexMono-OFL.txt", "NotoSansSymbols2-OFL.txt"):
        shutil.copyfile(fonts_in / name, fonts_out / name)

    images_out = SITE / "images"
    images_out.mkdir(exist_ok=True)
    variants = {"icon": "AppIcon-1024.png", "icon-dark": "AppIcon-1024-dark.png"}
    sizes = (32, 96, 180)
    for prefix, filename in variants.items():
        with Image.open(icons_in / filename) as icon:
            icon = icon.convert("RGB")
            for size in sizes:
                icon.resize((size, size), Image.Resampling.LANCZOS).save(
                    images_out / f"{prefix}-{size}.png", optimize=True
                )

    for path in sorted(fonts_out.iterdir()) + sorted(images_out.glob("icon*.png")):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        print(f"{path.relative_to(SITE)}  {path.stat().st_size:>8} bytes  sha256 {digest}")


if __name__ == "__main__":
    main()
