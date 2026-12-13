#!/usr/bin/env python3
"""Import the official localized Google Play download badges as supplied."""

from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from urllib.request import urlopen

from PIL import Image

from site_locales import LANGUAGES

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://play.google.com/intl/en_us/badges/static/images/badges/"
GOOGLE_LOCALES = {"es-MX": "es-419", "pt-BR": "pt-br"}


def download(locale):
    language = GOOGLE_LOCALES.get(locale, locale)
    url = f"{BASE}{language}_badge_web_generic.png"
    with urlopen(url, timeout=20) as response:
        data = response.read()
    with Image.open(BytesIO(data)) as image:
        bounds = image.convert("RGBA").getchannel("A").getbbox()
        if image.format != "PNG" or image.size != (646, 250) or bounds is None:
            raise ValueError(f"Unexpected Google Play badge dimensions for {locale}")
        visible_height = bounds[3] - bounds[1]
        if visible_height != (168 if locale == "en" else 192):
            raise ValueError(f"Google Play badge padding changed for {locale}")
    return data, {"source": url, "sha256": sha256(data).hexdigest(), "visibleHeight": visible_height}


def main():
    destination = ROOT / "images/google-play-badges"
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(download, LANGUAGES))
    files = {}
    destination.mkdir(parents=True, exist_ok=True)
    for locale, (data, details) in zip(LANGUAGES, results, strict=True):
        (destination / f"{locale}.png").write_bytes(data)
        files[locale] = details
    (destination / "manifest.json").write_text(json.dumps({
        "guidelines": "https://play.google.com/intl/en_us/badges/",
        "files": files,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
