#!/usr/bin/env python3
"""Import reviewed native iPhone and iPad captures for website locales."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from PIL import Image
from site_locales import CAPTURE_FALLBACKS, CAPTURE_LOCALES

SITE = Path(__file__).resolve().parents[1]
OUT = SITE / 'images/screens'
IPHONE = [('Result', 'result'), ('Mate', 'mate'), ('Readout', 'readout'),
          ('Home', 'home'), ('Settings', 'settings')]
IPAD = [('Result', 'ipad-result'), ('Mate', 'ipad-mate')]
THUMB_WIDTH = 560
FULL_LONG_EDGE = 1500


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_tag_for_build(version, build):
    return f'v{version}' if str(build) == '1' else f'v{version}-build.{build}'


def validate_source_tag(tag, version, build):
    expected = source_tag_for_build(version, build)
    assert tag == expected, f'The capture requires the corresponding-source tag {expected}'


def update_shared_source(record, entries, source):
    """A release can arrive in batches, including a separate Filipino capture."""
    if set(record['locales']) != {path for path, _ in CAPTURE_LOCALES.values()}:
        return
    if all(all(entry.get(key) == value for key, value in source.items())
           and not entry.get('unpublishedSource') for entry in entries):
        record.update(source)


def pinned_build(release, source_commit):
    pinned = release / 'src-pinned'
    assert (pinned / '.pinned-commit').read_text().strip() == source_commit
    project = (pinned / 'project.yml').read_text()
    return re.search(r'^\s*CURRENT_PROJECT_VERSION:\s*"(\d+)"', project, re.MULTILINE).group(1)


def public_source_commit(tag, preview_source=None):
    """Record the public corresponding-source tag, not an internal capture checkout."""
    reference = 'refs/tags/' + tag
    if preview_source is not None:
        # Keep the candidate commit separate from any private capture checkout.
        # The default path still requires the public remote, including for release imports.
        def git(*args):
            return subprocess.check_output(['git', '-C', str(preview_source), *args], text=True).strip()
        commit = git('rev-parse', '--verify', reference + '^{commit}')
        if git('rev-parse', 'HEAD') != commit or git('status', '--porcelain'):
            raise ValueError('The local source preview must be clean and checked out at the selected tag')
        project = git('show', commit + ':project.yml')
        version = re.search(r'^\s*MARKETING_VERSION:\s*"([0-9.]+)"', project, re.MULTILINE).group(1)
        build = re.search(r'^\s*CURRENT_PROJECT_VERSION:\s*"(\d+)"', project, re.MULTILINE).group(1)
        validate_source_tag(tag, version, build)
        return commit
    response = subprocess.check_output([
        'git', 'ls-remote', 'https://github.com/ciscoriordan/chess-best-move.git',
        reference, reference + '^{}'], text=True)
    refs = {name: commit for commit, name in (row.split() for row in response.splitlines())}
    assert reference in refs, 'Publish the corresponding-source tag before importing screenshots'
    return refs.get(reference + '^{}', refs[reference])


def write_screen(staged, locale, stem, source):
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
    return images


def import_home(release, source_tag):
    """Refresh Home from verified native StoreScreens captures, keeping the other screens."""
    pinned = release / 'src-pinned'
    commit = (pinned / '.pinned-commit').read_text().strip()
    version = re.search(r'^\s*MARKETING_VERSION:\s*"([\d.]+)"',
                        (pinned / 'project.yml').read_text(), re.MULTILINE).group(1)
    build = pinned_build(release, commit)
    validate_source_tag(source_tag, version, build)
    public_commit = public_source_commit(source_tag)
    records = json.loads((OUT / 'manifest.json').read_text())
    with tempfile.TemporaryDirectory(prefix='cbm-web-home-') as temporary:
        staged = Path(temporary)
        for listing_locale, (locale, _) in CAPTURE_LOCALES.items():
            capture_locale = CAPTURE_FALLBACKS.get(listing_locale, listing_locale)
            suffix = '' if capture_locale == 'en-US' else '-' + capture_locale
            folder = release / ('koubou-raw' + suffix)
            manifest = json.loads((folder / 'manifest.json').read_text())
            provenance = manifest['captureTool']
            assert manifest['sourceCommit'] == commit and provenance['name'] == 'StoreScreens'
            assert digest(folder / provenance['manifestFile']) == provenance['manifestSHA256']
            device, = manifest['devices']
            shot, = device['screenshots']
            assert 'iPhone' in device['deviceType'] and device['locale'] == capture_locale and shot['name'] == 'Home'
            source = folder / shot['filename']
            assert digest(source) == shot['rawSHA256']
            records['locales'][locale]['home'] = {
                'appVersion': version, 'appBuild': build, 'sourceTag': source_tag, 'sourceCommit': public_commit,
                'sourceImage': source.name, 'sourceSHA256': shot['rawSHA256'],
                'captureLocale': capture_locale, 'capturedAt': shot['capturedAt'],
                'presentation': 'native-capture', 'captureHarnessSHA256': manifest['captureHarnessSHA256'],
                'images': write_screen(staged, locale, 'home', source),
            }
        (staged / 'manifest.json').write_text(json.dumps(records, indent=2) + '\n')
        shutil.copytree(staged, OUT, dirs_exist_ok=True)
    print(f'Imported {len(CAPTURE_LOCALES)} native Home screenshots from {source_tag}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('release', type=Path, help='Contains the koubou-preview and koubou-raw folders')
    parser.add_argument('--review-dir', type=Path, help='Review folder if it is not RELEASE/screenshot-review')
    parser.add_argument('--source-tag', required=True)
    parser.add_argument('--preview-source', type=Path, help='Preview only. Clean local checkout of the tagged public source candidate.')
    parser.add_argument('--locales', nargs='+', choices=CAPTURE_LOCALES, help='Replace only these website capture locales.')
    parser.add_argument('--home-only', action='store_true', help='Refresh only Home from the native phone captures.')
    args = parser.parse_args()
    if args.home_only:
        if args.preview_source:
            parser.error("Home-only updates require a published source tag")
        if args.locales:
            parser.error('--home-only refreshes every website locale')
        import_home(args.release, args.source_tag)
        return
    locales = args.locales or CAPTURE_LOCALES
    review_dir = args.review_dir or args.release / 'screenshot-review'
    audit = json.loads((review_dir / 'manifest.json').read_text())
    build = pinned_build(args.release, audit['sourceCommit']) if '-build.' in args.source_tag else '1'
    validate_source_tag(args.source_tag, audit['version'], build)
    required_captures = {CAPTURE_FALLBACKS.get(locale, locale) for locale in locales}
    assert required_captures <= audit['locales'].keys(), 'Missing reviewed captures for a website language'
    plans = []
    record = {'appVersion': audit['version'], 'appBuild': build, 'sourceTag': args.source_tag,
              'sourceCommit': public_source_commit(args.source_tag, args.preview_source),
              'renderer': 'native capture', 'locales': {}}
    provenance = {key: record[key] for key in ('appVersion', 'appBuild', 'sourceTag', 'sourceCommit')}
    if args.preview_source:
        provenance['unpublishedSource'] = True
    if args.locales:
        record = json.loads((OUT / 'manifest.json').read_text())
    for listing_locale in locales:
        locale, _ = CAPTURE_LOCALES[listing_locale]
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
            record['locales'].setdefault(locale, {})[stem] = {
                **provenance,
                'sourceImage': source.name, 'sourceSHA256': checksum, 'presentation': 'native-capture',
                'captureLocale': store_locale,
                'reviewedArtworkSHA256': shot['renderedSHA256'],
                'capturedAt': shot['capturedAt'], 'images': write_screen(staged, locale, stem, source)}
        update_shared_source(record, (shot for gallery in record['locales'].values()
                                      for shot in gallery.values()), provenance)
        (staged / 'manifest.json').write_text(json.dumps(record, indent=2) + '\n')
        if OUT.exists() and not args.locales:
            shutil.rmtree(OUT)
        shutil.copytree(staged, OUT, dirs_exist_ok=True)
    print(f'Imported {len(plans)} reviewed screenshots in {len(locales)} website locales')


if __name__ == '__main__':
    main()
