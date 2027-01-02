"""Import native captures from a verified release batch and optional app-only videos."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

from import_screenshots import SITE, digest, write_screen
from site_locales import CAPTURE_LOCALES, WEBSITE_ONLY_LOCALES

SCENES = {
    'phone': {'result': 'Solution', 'mate': 'Mate', 'readout': 'MoveStyle',
              'home': 'Home', 'settings': 'Settings'},
    'pad': {'ipad-result': 'Solution', 'ipad-mate': 'Mate'},
}


def read(path):
    return json.loads(path.read_text())


def write(path, record):
    path.write_text(json.dumps(record, indent=2) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch', type=Path)
    parser.add_argument('language', choices=CAPTURE_LOCALES)
    args = parser.parse_args()
    language, _ = CAPTURE_LOCALES[args.language]
    include_movies = args.language in WEBSITE_ONLY_LOCALES
    batch = args.batch.resolve()
    revision = batch / 'source-commit.txt'
    commit = revision.read_text().strip()
    assert re.fullmatch('[a-f0-9]{40}', commit)
    native = batch / 'videos' / args.language
    screens = SITE / 'images/screens'
    screen_index = read(screens / 'manifest.json')
    captures = {}
    videos = {}
    with tempfile.TemporaryDirectory(dir=SITE) as tmp:
        stage = Path(tmp)
        for device, scenes in SCENES.items():
            folder = native / device
            recording = read(folder / 'recording.json')
            assert recording['name'] == 'StoreScreens' and recording['locale'] == args.language
            assert recording['sourceCommit'] == commit and recording['labels']['language'] == language
            receipt = folder.resolve().parents[1] / 'storescreens-raw/manifest.json'
            assert digest(receipt) == recording['manifestSHA256']
            assert digest(receipt.parents[1] / 'ScreenshotTests.swift') == recording['testSHA256']
            for scene, name in scenes.items():
                image = folder / (name + '.png')
                assert digest(image) == recording['files'][image.name]
                captures[scene] = dict(
                    previewRevision=commit, captureLocale=args.language, presentation='native-capture',
                    sourceImage=image.name, sourceSHA256=digest(image),
                    captureHarnessSHA256=recording['testSHA256'], captureManifestSHA256=digest(receipt),
                    capturedAt=read(receipt)['generatedAt'], images=write_screen(stage, language, scene, image))
        for kind in (('search', 'phone', 'pad') if include_movies else ()):
            report = native / (kind + '-check.json')
            verified = read(report)
            assert verified['locale'] == args.language
            master = verified['masters'][kind]
            assert master['recording']['sourceCommit'] == commit
            movie = native / master['file']
            assert movie.parent == native and digest(movie) == master['sha256']
            name = kind + '.mp4'
            web = stage / name
            subprocess.run(['ffmpeg', '-v', 'error', '-i', str(movie), '-vf',
                            "scale='min(1280,iw)':-2", '-pix_fmt', 'yuv420p', '-map_metadata', '-1',
                            '-c:v', 'libx264', '-crf', '20', '-preset', 'fast', '-threads', '4',
                            '-c:a', 'copy', '-movflags', '+faststart', str(web)], check=True)
            videos[kind] = dict(file=name, sha256=digest(web), masterSHA256=digest(movie),
                                verificationSHA256=digest(report))
        captures_root = batch / 'watch-captures'
        isolated = captures_root / 'runs' / args.language
        if (isolated / 'manifest.json').is_file():
            captures_root = isolated
        subprocess.run([sys.executable, str(SITE / 'scripts/import_watch_screenshots.py'),
                        str(captures_root), '--app-preview', str(revision),
                        '--locales', args.language], check=True)
        if include_movies:
            target = SITE / 'videos' / language
            target.mkdir(parents=True, exist_ok=True)
            for item in videos.values():
                os.replace(stage / item['file'], target / item['file'])
            write(target / 'manifest.json', dict(previewRevision=commit, videos=videos))
        (screens / language).mkdir(exist_ok=True)
        for image in (stage / language).iterdir():
            os.replace(image, screens / language / image.name)
        screen_index['locales'][language] = captures
        write(screens / 'manifest.json', screen_index)


if __name__ == '__main__':
    main()
