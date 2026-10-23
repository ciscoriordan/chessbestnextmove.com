#!/usr/bin/env python3
"""Frame verified Watch captures with Koubou and import localized website images."""
import argparse
import hashlib
import json
from pathlib import Path
import copy
import subprocess
import tempfile

import yaml

from PIL import Image, ImageChops
from koubou.frame_manager import resolve_frames_path
from import_screenshots import public_source_commit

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
    assert manifest.get('captureMethod') == 'xctest', 'Require app-readiness UI test captures'
    assert len(manifest.get('testResultBundles', [])) >= len(LOCALES)
    assert args.source_tag == 'v' + manifest['version']
    configuration = yaml.safe_load((ROOT / 'scripts/koubou-watch.yml').read_text())
    frames = resolve_frames_path()
    assert frames is not None, 'Run kou setup-frames first'
    frame = frames / (configuration['device'] + '.png')
    assert hashlib.sha256(frame.read_bytes()).hexdigest() == configuration['frame_sha256']
    dimensions = configuration['output_size']
    bounds = configuration['screen_bounds']
    assert bounds == {'x': 72, 'y': 192, 'width': 416, 'height': 496}
    images = {}
    for store_locale, locale in LOCALES.items():
        entry = manifest['locales'][store_locale]
        source = args.captures / entry['file']
        assert hashlib.sha256(source.read_bytes()).hexdigest() == entry['sha256']
        with Image.open(source) as image:
            assert image.mode == 'RGB' and image.size == (416, 496)
            images[locale] = source.resolve()
    output = ROOT / 'images/watch'
    output.mkdir(parents=True, exist_ok=True)
    record = {'appVersion': manifest['version'], 'sourceTag': args.source_tag,
              'sourceCommit': public_source_commit(args.source_tag), 'capture': manifest['captureMode'],
              'dimensions': dimensions, 'nativeDimensions': [416, 496],
              'renderer': subprocess.check_output(['kou', '--version'], text=True).strip(),
              'frame': configuration['device'], 'frameSHA256': configuration['frame_sha256'],
              'locales': {}}
    with tempfile.TemporaryDirectory(prefix='cbm-web-watch-') as temporary:
        work = Path(temporary)
        config = {'project': {'name': 'Chess Best Move website Watch',
                             'device': configuration['device'], 'output_size': dimensions,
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
        for store_locale, locale in LOCALES.items():
            candidates = list((work / 'rendered').rglob(locale + '.png'))
            assert len(candidates) == 1
            with Image.open(candidates[0]) as image:
                assert list(image.size) == dimensions and image.mode == 'RGBA'
                assert image.getpixel((0, 0))[3] == 0, 'Device artwork must remain transparent'
                # The central display must retain the native pixels. This catches
                # incorrect automatic bounds that move or crop text inside a bezel.
                with Image.open(images[locale]) as native:
                    center = (64, 64, 352, 432)
                    framed_center = (136, 256, 424, 624)
                    difference = ImageChops.difference(native.crop(center).convert('RGB'),
                                                      image.crop(framed_center).convert('RGB'))
                    assert difference.getbbox() is None, 'Framing changed native display geometry'
                target = work / (locale + '.webp')
                image.save(target, 'WEBP', quality=90, method=6)
            staged[locale] = target.read_bytes()
            entry = manifest['locales'][store_locale]
            record['locales'][locale] = {'image': locale + '.webp', 'sourceSHA256': entry['sha256'],
                'webSHA256': hashlib.sha256(staged[locale]).hexdigest(), 'capturedAt': entry['capturedAt']}
        for locale, data in staged.items():
            (output / (locale + '.webp')).write_bytes(data)
    (output / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n')
    print('Imported seven localized Watch captures with Koubou case/band artwork and provenance')


if __name__ == '__main__':
    main()
