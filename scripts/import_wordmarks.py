#!/usr/bin/env python3
"""Import outlined wordmarks from the App Store header artwork and its title snapshot."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from site_locales import STORE_LOCALES, WEBSITE_ONLY_LOCALES

SITE = Path(__file__).resolve().parents[1]
SVG = '{http://www.w3.org/2000/svg}'


def dimensions(svg):
    if 'width' in svg.attrib and 'height' in svg.attrib:
        return int(svg.attrib['width']), int(svg.attrib['height'])
    _, _, width, height = map(float, svg.attrib['viewBox'].split())
    return 224, round(224 * height / width)


def include_app_languages(output):
    # App-only languages use the original wordmark and have no storefront ID.
    for language, _ in WEBSITE_ONLY_LOCALES.values():
        output['locales'][language] = {**output['locales']['en'], 'appStoreLocale': None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('app_info', type=Path, help='App Store Connect app-info localizations JSON')
    parser.add_argument('headers', type=Path, nargs='+', help='Directories containing locale-specific App Store header artwork')
    parser.add_argument('--release', required=True)
    args = parser.parse_args()

    records = json.loads(args.app_info.read_text())['data']
    names = {row['attributes']['locale']: row['attributes']['name'] for row in records}
    if len(names) != len(records) or names.keys() != STORE_LOCALES.keys():
        parser.error('The app-info snapshot must contain exactly the website’s App Store locales')

    directory = SITE / 'images/wordmarks'
    output = {'appStoreRelease': args.release, 'locales': {}}
    staged = {}
    for store_locale, (language, _) in STORE_LOCALES.items():
        if store_locale.startswith('en-'):
            filename = 'images/wordmark.svg'
            data = (SITE / filename).read_bytes()
        else:
            filename = f'images/wordmarks/{language}.svg'
            matches = [header / store_locale / 'wordmark.svg' for header in args.headers]
            sources = [candidate for candidate in matches if candidate.is_file()]
            if not sources and (SITE / filename).exists():
                # Retain existing outlines only when their embedded title matches Apple.
                sources.append(SITE / filename)
            if len(sources) != 1:
                parser.error(f'Expected one reviewed wordmark for {store_locale}, found {len(sources)}')
            data = sources[0].read_bytes()
            staged[SITE / filename] = data

        svg = ET.fromstring(data)
        if svg.tag != SVG + 'svg' or [child.tag for child in svg] != [SVG + 'title', SVG + 'path']:
            parser.error(f'Unexpected SVG contents for {store_locale}')
        if svg[0].text != names[store_locale]:
            parser.error(f'The wordmark and App Store name differ for {store_locale}')
        if any(name not in {'width', 'height', 'viewBox'} for name in svg.attrib) or set(svg[1].attrib) != {'fill', 'd'}:
            parser.error(f'Unexpected wordmark attributes for {store_locale}')
        width, height = dimensions(svg)
        output['locales'][language] = {
            'appStoreLocale': store_locale, 'name': names[store_locale], 'image': filename,
            'width': width, 'height': height, 'sha256': hashlib.sha256(data).hexdigest(),
        }

    include_app_languages(output)
    directory.mkdir(parents=True, exist_ok=True)
    for path, content in staged.items():
        path.write_bytes(content)
    (directory / 'manifest.json').write_text(json.dumps(output, ensure_ascii=False, indent=2) + '\n')
    print(f'Imported {len(staged)} localized wordmarks from App Store artwork.')


if __name__ == '__main__':
    main()
