#!/usr/bin/env python3
"""Import the unchanged localized App Store badges used by the owner's Tonos site."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen
import xml.etree.ElementTree as ET
from site_locales import LANGUAGES

ROOT = Path(__file__).resolve().parents[1]
BASE = 'https://tonospolytonic.com/assets/app-store-badges/'
APPLE_TEMPLATE = 'https://tools.applemediaservices.com/api/badges/download-on-the-app-store/black/{}?size=250x83'
APPLE_LOCALES = {'hi': 'hi-in', 'pl': 'pl-pl', 'es-MX': 'es-mx', 'nl': 'nl-nl', 'sv': 'sv-se'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--locales', nargs='+', choices=LANGUAGES)
    args = parser.parse_args()
    destination = ROOT / 'images/app-store-badges'
    manifest_path = destination / 'manifest.json'
    files = {}
    payloads = {}
    for language in args.locales or LANGUAGES:
        url = (APPLE_TEMPLATE.format(APPLE_LOCALES[language]) if language in APPLE_LOCALES
               else BASE + language.lower() + '.svg')
        with urlopen(url, timeout=30) as response:
            data = response.read()
        tree = ET.fromstring(data)
        if tree.tag.split('}')[-1] != 'svg':
            raise ValueError(f'Not an SVG badge: {language}')
        for element in tree.iter():
            if element.tag.split('}')[-1] in {'script', 'foreignObject', 'image'}:
                raise ValueError(f'Unexpected external or executable badge content: {language}')
        payloads[language] = data
        files[language] = {'source': url, 'sha256': hashlib.sha256(data).hexdigest()}
    destination.mkdir(parents=True, exist_ok=True)
    for language, data in payloads.items():
        (destination / f'{language}.svg').write_bytes(data)
    manifest = {'description': 'Unmodified Apple App Store badges, matching the Tonos website.',
                'guidelines': 'https://developer.apple.com/app-store/marketing/guidelines/',
                'files': files}
    if args.locales:
        manifest = json.loads(manifest_path.read_text())
        manifest['files'].update(files)
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    print(f'Imported {len(files)} localized App Store badges.')


if __name__ == '__main__':
    main()
