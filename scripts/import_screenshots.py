#!/usr/bin/env python3
"""Import reviewed native iPhone and iPad captures in all seven languages."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from PIL import Image
from site_locales import CAPTURE_FALLBACKS, STORE_LOCALES

SITE = Path(__file__).resolve().parents[1]
OUT = SITE / 'images/screens'
IPHONE = [('Result', 'result'), ('Mate', 'mate'), ('Readout', 'readout'),
          ('Home', 'home'), ('Settings', 'settings')]
IPAD = [('Result', 'ipad-result'), ('Mate', 'ipad-mate')]
THUMB_WIDTH = 560
FULL_LONG_EDGE = 1500


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def public_source_commit(tag):
    """Record the public corresponding-source tag, not an internal capture checkout."""
    reference = 'refs/tags/' + tag
    response = subprocess.check_output([
        'git', 'ls-remote', 'https://github.com/ciscoriordan/chess-best-move.git',
        reference, reference + '^{}'], text=True)
    refs = {name: commit for commit, name in (row.split() for row in response.splitlines())}
    assert reference in refs, 'Publish the corresponding-source tag before importing screenshots'
    return refs.get(reference + '^{}', refs[reference])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path, help='Contains the koubou-preview and koubou-raw folders')
    parser.add_argument('--review-dir', type=Path, help='Review folder if it is not RELEASE/screenshot-review')
    parser.add_argument('--source-tag', required=True)
    args = parser.parse_args()
    review_dir = args.review_dir or args.release / 'screenshot-review'
    audit = json.loads((review_dir / 'manifest.json').read_text())
    assert args.source_tag == 'v' + audit['version']
    required_captures = {CAPTURE_FALLBACKS.get(locale, locale) for locale in STORE_LOCALES}
    assert required_captures <= audit['locales'].keys(), 'Missing reviewed captures for a website language'
    plans = []
    record = {'appVersion': audit['version'], 'sourceTag': args.source_tag,
              'sourceCommit': public_source_commit(args.source_tag),
              'renderer': 'native capture', 'locales': {}}
    for listing_locale, (locale, _) in STORE_LOCALES.items():
        store_locale = CAPTURE_FALLBACKS.get(listing_locale, listing_locale)
        folder = args.release / ('koubou-preview' + ('' if store_locale == 'en-US' else '-' + store_locale))
        manifest = json.loads((folder / 'manifest.json').read_text())
        assert manifest['sourceCommit'] == audit['sourceCommit'] and manifest['renderer'] == 'koubou'
        raw_folder = args.release / ('koubou-raw' + ('' if store_locale == 'en-US' else '-' + store_locale))
        raw_manifest = json.loads((raw_folder / 'manifest.json').read_text())
        assert raw_manifest['sourceCommit'] == audit['sourceCommit']
        assert raw_manifest['version'] == manifest['version']
        assert raw_manifest['captureHarnessSHA256'] == manifest['captureHarnessSHA256']
        assert raw_manifest['captureTool']['name'] == 'StoreScreens'
        reviewed = {row['file']: row['sha256'] for row in audit['locales'][store_locale]}
        for family, screens in [('iPhone', IPHONE), ('iPad', IPAD)]:
            device = next(row for row in manifest['devices'] if family in row['deviceType'])
            raw_device = next(row for row in raw_manifest['devices'] if row['deviceType'] == device['deviceType'])
            assert raw_device['locale'] == device['locale'] == store_locale
            for name, stem in screens:
                shot = next(row for row in device['screenshots'] if row['name'] == name)
                artwork = folder / shot['filename']
                assert digest(artwork) == shot['renderedSHA256'] == reviewed[str(artwork.relative_to(args.release))]
                raw_shot = next(row for row in raw_device['screenshots'] if row['name'] == name)
                source = raw_folder / raw_shot['filename']
                checksum = digest(source)
                assert checksum == raw_shot['rawSHA256'] == shot['rawSHA256']
                assert raw_shot['capturedAt'] == shot['capturedAt']
                plans.append((locale, store_locale, stem, source, shot, checksum))
    # Validate all sources before replacing generated assets. Failed imports leave
    # the previous published set intact.
    with tempfile.TemporaryDirectory(prefix='cbm-web-screens-') as temporary:
        staged = Path(temporary) / 'screens'
        for locale, store_locale, stem, source, shot, checksum in plans:
            folder = staged / locale
            folder.mkdir(parents=True, exist_ok=True)
            images = {}
            with Image.open(source) as original:
                picture = original.convert('RGB')
                sizes = [(stem + '-thumb', (THUMB_WIDTH, round(picture.height * THUMB_WIDTH / picture.width))),
                         (stem, (round(picture.width * FULL_LONG_EDGE / picture.height), FULL_LONG_EDGE))]
                for name, dimensions in sizes:
                    destination = folder / (name + '.webp')
                    picture.resize(dimensions, Image.Resampling.LANCZOS).save(destination, 'WEBP', quality=90, method=6)
                    images[name] = {'image': str(destination.relative_to(staged)),
                                    'dimensions': list(dimensions), 'sha256': digest(destination)}
            record['locales'].setdefault(locale, {})[stem] = {
                'sourceImage': source.name, 'sourceSHA256': checksum, 'presentation': 'native-capture',
                'captureLocale': store_locale,
                'reviewedArtworkSHA256': shot['renderedSHA256'],
                'capturedAt': shot['capturedAt'], 'images': images}
        (staged / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n')
        if OUT.exists():
            shutil.rmtree(OUT)
        shutil.copytree(staged, OUT)
    print(f'Imported {len(plans)} reviewed screenshots in {len(STORE_LOCALES)} website locales')


if __name__ == '__main__':
    main()
