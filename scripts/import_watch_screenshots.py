#!/usr/bin/env python3
"""Import verified native Watch captures as localized WebP images for the website."""
import argparse
import hashlib
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LOCALES = {'en-US': 'en', 'es-ES': 'es', 'pt-BR': 'pt-BR', 'fr-FR': 'fr',
           'de-DE': 'de', 'it': 'it', 'tr': 'tr'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', type=Path)
    parser.add_argument('--source-tag', required=True)
    args = parser.parse_args()
    manifest = json.loads((args.captures / 'manifest.json').read_text())
    assert set(manifest['locales']) == set(LOCALES)
    assert manifest['captureMode'] == 'native launch, no preview data'
    assert args.source_tag == 'v' + manifest['version']
    images = {}
    for store_locale, locale in LOCALES.items():
        entry = manifest['locales'][store_locale]
        source = args.captures / entry['file']
        assert hashlib.sha256(source.read_bytes()).hexdigest() == entry['sha256']
        with Image.open(source) as image:
            assert image.mode == 'RGB' and image.size == (416, 496)
            images[locale] = image.copy()
    output = ROOT / 'images/watch'
    output.mkdir(parents=True, exist_ok=True)
    record = {'appVersion': manifest['version'], 'sourceTag': args.source_tag,
              'capture': manifest['captureMode'], 'dimensions': [416, 496], 'locales': {}}
    for store_locale, locale in LOCALES.items():
        destination = output / f'{locale}.webp'
        images[locale].save(destination, 'WEBP', quality=90, method=6)
        entry = manifest['locales'][store_locale]
        record['locales'][locale] = {'image': destination.name, 'sourceSHA256': entry['sha256'],
            'webSHA256': hashlib.sha256(destination.read_bytes()).hexdigest(),
            'capturedAt': entry['capturedAt']}
    (output / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n')
    print('Imported seven localized native Watch captures with provenance')


if __name__ == '__main__':
    main()
