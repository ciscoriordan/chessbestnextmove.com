#!/usr/bin/env python3
"""Frame verified Watch captures with Koubou and import localized website images."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import copy
import subprocess
import sys
import tempfile
from io import BytesIO

# macOS does not search Homebrew's shared libraries by default. CairoSVG uses
# the system Cairo library even when Python itself is managed by mise.
if sys.platform == 'darwin':
    os.environ.setdefault('DYLD_FALLBACK_LIBRARY_PATH', '/opt/homebrew/lib:/usr/local/lib:/usr/lib')

import cairosvg
import yaml

from PIL import Image, ImageChops
from koubou.frame_manager import resolve_frames_path
from import_screenshots import public_source_commit, update_shared_source, validate_source_tag
from site_locales import CAPTURE_FALLBACKS, CAPTURE_LOCALES, WEBSITE_ONLY_LOCALES

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('captures', type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument('--source-tag')
    source.add_argument('--app-preview', type=Path, help='Native app-only preview metadata from the same batch')
    parser.add_argument('--preview-source', type=Path, help='Preview only. Clean local checkout of the tagged public source candidate.')
    parser.add_argument('--locales', nargs='+', choices=CAPTURE_LOCALES, help='Replace only these website capture locales.')
    args = parser.parse_args()
    locales = args.locales or CAPTURE_LOCALES
    manifest = json.loads((args.captures / 'manifest.json').read_text())
    required_captures = {CAPTURE_FALLBACKS.get(locale, locale) for locale in locales}
    assert required_captures <= manifest['locales'].keys(), 'Missing Watch captures for a website language'
    assert manifest.get('captureMethod') == 'xctest', 'Require app-readiness UI test captures'
    assert len(manifest.get('testResultBundles', [])) >= len(required_captures)
    build = manifest.get('build', '1')
    if args.app_preview:
        assert args.locales and not args.preview_source
        assert set(locales) <= WEBSITE_ONLY_LOCALES.keys()
        revision = args.app_preview.read_text().strip()
        assert revision == manifest['sourceCommit'] and manifest.get('resultCapture')
        provenance = {'previewRevision': revision, 'captureManifestSHA256':
                      hashlib.sha256((args.captures / 'manifest.json').read_bytes()).hexdigest()}
    else:
        validate_source_tag(args.source_tag, manifest['version'], build)
        provenance = {'appVersion': manifest['version'], 'appBuild': build, 'sourceTag': args.source_tag,
                      'sourceCommit': public_source_commit(args.source_tag, args.preview_source)}
    configuration = yaml.safe_load((ROOT / 'scripts/koubou-watch.yml').read_text())
    frames = resolve_frames_path()
    assert frames is not None, 'Run kou setup-frames first'
    frame = frames / (configuration['device'] + '.png')
    assert hashlib.sha256(frame.read_bytes()).hexdigest() == configuration['frame_sha256']
    dimensions = configuration['output_size']
    render_dimensions = configuration['render_size']
    crop = configuration['output_crop']
    assert dimensions == [crop[2] - crop[0], crop[3] - crop[1]]
    mask_path = ROOT / 'scripts' / configuration['case_mask']
    mask = Image.open(BytesIO(cairosvg.svg2png(url=str(mask_path)))).getchannel('A')
    assert list(mask.size) == render_dimensions
    bounds = configuration['screen_bounds']
    assert bounds == {'x': 72, 'y': 192, 'width': 416, 'height': 496}
    images = {}
    for listing_locale in locales:
        locale, _ = CAPTURE_LOCALES[listing_locale]
        store_locale = CAPTURE_FALLBACKS.get(listing_locale, listing_locale)
        entry = manifest['locales'][store_locale]
        source = args.captures / entry['file']
        assert hashlib.sha256(source.read_bytes()).hexdigest() == entry['sha256']
        with Image.open(source) as image:
            assert image.mode == 'RGB' and image.size == (416, 496)
            images[locale] = source.resolve()
    output = ROOT / 'images/watch'
    output.mkdir(parents=True, exist_ok=True)
    record = {**provenance, 'capture': manifest['captureMode'],
              'dimensions': dimensions, 'nativeDimensions': [416, 496],
              'renderer': subprocess.check_output(['kou', '--version'], text=True).strip(),
              'frame': configuration['device'], 'frameSHA256': configuration['frame_sha256'],
              'framing': {'band': False, 'renderDimensions': render_dimensions,
                          'crop': crop, 'mask': 'scripts/' + configuration['case_mask'],
                          'maskSHA256': hashlib.sha256(mask_path.read_bytes()).hexdigest()},
              'locales': {}}
    if args.preview_source:
        provenance['unpublishedSource'] = True
    if args.locales:
        previous = json.loads((output / 'manifest.json').read_text())
        for key in ('dimensions', 'nativeDimensions', 'frame', 'frameSHA256', 'framing'):
            assert record[key] == previous[key], f'Full import needed when Watch {key} changes'
        record = previous
    with tempfile.TemporaryDirectory(prefix='cbm-web-watch-') as temporary:
        work = Path(temporary)
        config = {'project': {'name': 'Chess Best Move website Watch',
                             'device': configuration['device'], 'output_size': render_dimensions,
                             'output_dir': 'rendered'}, 'screenshots': {}}
        for locale, source in images.items():
            content = copy.deepcopy(configuration['content'])
            for layer in content:
                layer['asset'] = str(source if layer['asset'] == 'SCREEN' else frame)
            config['screenshots'][locale] = {'background': configuration['background'],
                                            'frame': False, 'content': content}
        path = work / 'koubou.yml'
        path.write_text(yaml.safe_dump(config, sort_keys=False))
        result = subprocess.run(['kou', 'generate', str(path), '--output', 'json'], cwd=work,
                                capture_output=True, text=True)
        if result.returncode:
            raise RuntimeError('Koubou failed: ' + result.stderr[-2000:])
        staged = {}
        for listing_locale in locales:
            locale, _ = CAPTURE_LOCALES[listing_locale]
            store_locale = CAPTURE_FALLBACKS.get(listing_locale, listing_locale)
            candidates = list((work / 'rendered').rglob(locale + '.png'))
            assert len(candidates) == 1
            with Image.open(candidates[0]) as image:
                assert list(image.size) == render_dimensions and image.mode == 'RGBA'
                assert image.getpixel((0, 0))[3] == 0, 'Device artwork must remain transparent'
                image.putalpha(ImageChops.multiply(image.getchannel('A'), mask))
                image = image.crop(crop)
                assert list(image.size) == dimensions
                # The central display must retain the native pixels. This catches
                # incorrect automatic bounds that move or crop text inside a bezel.
                with Image.open(images[locale]) as native:
                    center = (64, 64, 352, 432)
                    framed_center = (bounds['x'] + center[0] - crop[0],
                                     bounds['y'] + center[1] - crop[1],
                                     bounds['x'] + center[2] - crop[0],
                                     bounds['y'] + center[3] - crop[1])
                    difference = ImageChops.difference(native.crop(center).convert('RGB'),
                                                      image.crop(framed_center).convert('RGB'))
                    assert difference.getbbox() is None, 'Framing changed native display geometry'
                    assert image.crop(framed_center).getchannel('A').getextrema() == (255, 255), \
                        'Case mask obscured the native display'
                target = work / (locale + '.webp')
                image.save(target, 'WEBP', quality=90, method=6)
            staged[locale] = target.read_bytes()
            entry = manifest['locales'][store_locale]
            record['locales'][locale] = {'image': locale + '.webp', 'sourceSHA256': entry['sha256'],
                'captureLocale': store_locale, 'webSHA256': hashlib.sha256(staged[locale]).hexdigest(),
                'capturedAt': entry['capturedAt'], **provenance}
        for locale, data in staged.items():
            (output / (locale + '.webp')).write_bytes(data)
    if not args.app_preview:
        update_shared_source(record, record['locales'].values(), provenance)
    (output / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n')
    print(f'Imported Watch captures for {len(locales)} website locales')


if __name__ == '__main__':
    main()
