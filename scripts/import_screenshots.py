#!/usr/bin/env python3
"""Make the home page's screenshot images from the App Store screenshot set.

Usage:
    python3 scripts/import_screenshots.py <folder of framed App Store screenshots>

The folder is the output of the app's screenshot capture step: one PNG per
screen, already drawn inside a device frame and already carrying its caption
rendered into the picture. Those files are about 1300 by 2900 pixels and over a
megabyte each, which is right for the App Store and far too heavy for a web
page, so this script writes two smaller copies of each one into images/screens/:

- <name>-thumb.webp, THUMB_WIDTH pixels wide, which is what the grid on the home
  page loads. It is about twice the width the picture is drawn at, so it stays
  sharp on a high-density display.
- <name>.webp, FULL_LONG_EDGE pixels on its long edge, which is what opens when
  the picture is clicked.

Both copies are WebP at QUALITY. WebP was measured against PNG on this exact
set: a 256 color PNG of the same thumbnail is about twice the size of the WebP
and further from the full color original, because a palette of 256 entries
cannot hold the soft shadow under the device frame or the shading of the board
squares. Every browser that can run the pages has read WebP since 2020, and
GitHub Pages serves it with the right media type from the file name alone, so
there is no fallback copy and no <picture> element to keep in step.

Only the screens listed in IPHONE and IPAD are imported. The remaining iPad
screens of the set repeat the captions of their iPhone twins and show nothing
the iPhone grid does not, so they are left out rather than committed unused.
The two that are imported repeat their captions too, but they are the only
pictures of the wide layout, where the board and the analysis sit side by side.

Re-run this after every screenshot capture. The committed images are build
products of the capture output; nothing here is edited by hand. The script
prints the pixel size of every file it writes, which is what the width and
height attributes in index.html have to say.

Requirements: Pillow (python3 -m pip install pillow).
"""

import hashlib
import sys
from pathlib import Path

from PIL import Image

SITE = Path(__file__).resolve().parent.parent
OUT = SITE / "images/screens"

# Source file name (without .png) -> the name used in images/screens/ and in the markup.
IPHONE = [
    ("iPhone_6.9_Home", "home"),
    ("iPhone_6.9_Check", "check"),
    ("iPhone_6.9_Editor", "editor"),
    ("iPhone_6.9_Result", "result"),
    ("iPhone_6.9_Readout", "readout"),
    ("iPhone_6.9_Mate", "mate"),
    ("iPhone_6.9_Settings", "settings"),
]

IPAD = [
    ("iPad_Pro_13_Result", "ipad-result"),
    ("iPad_Pro_13_Editor", "ipad-editor"),
]

# The grid draws a picture at most about 280 pixels wide, so twice that covers a
# two and a three times display without carrying a file nobody needs.
THUMB_WIDTH = 560

# The full size picture is opened on its own, where the limit is the height of a
# browser window rather than a column width.
FULL_LONG_EDGE = 1500

# High enough that the interface text in the pictures stays crisp: at this
# setting each thumbnail is measurably closer to the full color original than
# the 256 color PNG it replaces, at about half the bytes.
QUALITY = 90

# Slowest and smallest of the WebP encoder's settings. These files are written
# once per capture and served to everyone, so the encoder's time is worth it.
METHOD = 6


def write(source: Path, stem: str) -> list:
    """Write the thumbnail and the full size copy of one screenshot."""
    with Image.open(source) as shot:
        # The frames are saved with an alpha channel that is opaque everywhere; dropping it
        # avoids carrying a channel of solid 255s into every copy.
        picture = shot.convert("RGB")
        written = []
        for name, width, height in (
            (f"{stem}-thumb.webp", THUMB_WIDTH, round(picture.height * THUMB_WIDTH / picture.width)),
            (f"{stem}.webp", round(picture.width * FULL_LONG_EDGE / picture.height), FULL_LONG_EDGE),
        ):
            target = OUT / name
            resized = picture.resize((width, height), Image.Resampling.LANCZOS)
            resized.save(target, "WEBP", quality=QUALITY, method=METHOD)
            written.append((target, width, height))
        return written


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    captured = Path(sys.argv[1]).expanduser().resolve()
    if not captured.is_dir():
        raise SystemExit(f"Not a folder of captured screenshots: {captured}")

    OUT.mkdir(parents=True, exist_ok=True)

    # Anything left from an earlier run under a different name or format would sit in the
    # repository unreferenced, so the folder is emptied first and rewritten from the capture.
    for stale in sorted(OUT.iterdir()):
        if stale.is_file():
            stale.unlink()

    written = []
    for source_stem, stem in IPHONE + IPAD:
        source = captured / f"{source_stem}.png"
        if not source.is_file():
            raise SystemExit(f"{source} is missing. Capture the screenshots again before running this.")
        written += write(source, stem)

    total = 0
    for path, width, height in written:
        size = path.stat().st_size
        total += size
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        print(f"{str(path.relative_to(SITE)):36} {width:>5} x {height:<5} {size:>8} bytes  sha256 {digest}")
    print(f"\n{len(written)} files, {total / 1024:.0f} kB in total.")
    print("The width and height attributes in index.html are the thumbnail sizes above; "
          "update them if THUMB_WIDTH changes.")


if __name__ == "__main__":
    main()
