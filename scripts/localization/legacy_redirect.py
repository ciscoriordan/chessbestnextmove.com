#!/usr/bin/env python3
"""Write the legacy GitHub Pages redirects after the new domain is reachable."""

import argparse
from html import escape
from pathlib import Path
import json

import website


LEGACY_HOST = "chessbestmove.app"


def redirect_page(target):
    link = escape(target, quote=True)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Chess Best Next Move</title>
<link rel="canonical" href="{link}">
<script>
const target = new URL({json.dumps(website.ORIGIN)});
target.pathname = window.location.pathname;
target.search = window.location.search;
target.hash = window.location.hash;
window.location.replace(target.href);
</script>
<meta http-equiv="refresh" content="0; url={link}">
</head>
<body>
<p>This website has moved. <a href="{link}">Continue to Chess Best Next Move</a>.</p>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("legacy_checkout", type=Path)
    args = parser.parse_args()
    checkout = args.legacy_checkout.resolve()
    if checkout == website.ROOT or (checkout / "CNAME").read_text().strip() != LEGACY_HOST:
        raise SystemExit("Use a separate checkout of the legacy GitHub Pages site.")
    if website.ORIGIN != "https://chessbestnextmove.com":
        raise SystemExit("Build redirects from the new canonical site.")

    for locale in website.LANGUAGES:
        for page in website.PAGES:
            directory = checkout if locale == "en" else checkout / locale
            target = website.page_url(locale, "index.html" if page == "404.html" else page)
            (directory / page).write_text(redirect_page(target))


if __name__ == "__main__":
    main()
