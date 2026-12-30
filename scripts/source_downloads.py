"""Import complete, versioned ZIPs, render the source index and check its public downloads."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import subprocess
import time
import zipfile

import requests


ROOT = Path(__file__).resolve().parents[1]
FILES = ROOT / 'downloads'
INDEX = FILES / 'manifest.json'
PATCH = '0001-optional-no-system-wide-shm.patch'
SITE = 'ciscoriordan/chessbestnextmove.com'
RELEASE = 'source-downloads'
BASE = f'https://github.com/{SITE}/releases/download/{RELEASE}/'
TAG = re.compile(r'(android-)?v(\d+\.\d+(?:\.\d+)?)(?:-build\.(\d+))?')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def records():
    return json.loads(INDEX.read_text()) if INDEX.exists() else {}


def import_archives(directory):
    data = records()
    for row in json.loads((directory / 'archives.json').read_text()):
        tag = row['tag']
        match = TAG.fullmatch(tag)
        require(match and row['file'] == f'Chess-Best-Next-Move-{tag}.zip', tag)
        path = directory / row['file']
        with path.open('rb') as raw:
            require(file_digest(raw, 'sha256').hexdigest() == row['sha256'], f'{tag} checksum')
        require(path.stat().st_size == row['size'], f'{tag} length')
        prefix = path.stem + '/'
        with zipfile.ZipFile(path) as archive:
            patch = archive.read(prefix + 'Packages/ChessEngine/patches/' + PATCH)
            require(sha256(patch).hexdigest() == row['patchSHA256'], f'{tag} patch checksum')
            if match[1]:
                text = archive.read(prefix + 'Android/app/build.gradle.kts').decode()
                version = re.search(r'versionName\s*=\s*"([0-9.]+)"', text)[1]
                build = re.search(r'versionCode\s*=\s*(\d+)', text)[1]
            else:
                text = archive.read(prefix + 'project.yml').decode()
                version = re.search(r'MARKETING_VERSION:\s*"?([0-9.]+)', text)[1]
                build = re.search(r'CURRENT_PROJECT_VERSION:\s*"?(\d+)', text)[1]
        # Early iOS releases used a single tag per version even with increasing builds.
        require(version == match[2] and (not match[3] or build == match[3]), f'{tag} version')
        record = {key: row[key] for key in ('commit', 'file', 'sha256', 'size', 'patchSHA256')}
        record.update(version=version, build=build)
        require(tag not in data or data[tag] == record, f'Never replace an existing download: {tag}')
        data[tag] = record
        FILES.mkdir(exist_ok=True)
        destination = FILES / (PATCH + '.txt')
        require(not destination.exists() or destination.read_bytes() == patch,
                'A changed patch needs a new filename and link.')
        if not destination.exists():
            destination.write_bytes(patch)
    ordered = sorted(data, key=lambda t: (not t.startswith('android-'),
                     tuple(map(int, data[t]['version'].split('.'))), int(data[t]['build'])), reverse=True)
    INDEX.write_text(json.dumps({tag: data[tag] for tag in ordered}, indent=2) + '\n')
    (FILES / 'SHA256SUMS.txt').write_text(''.join(f"{data[t]['sha256']}  {data[t]['file']}\n" for t in ordered))
    print(f'{len(data)} source archives indexed.')


def render(soup):
    container = soup.select_one('[data-archives]')
    del container['data-archives']
    data = records()
    require(data, 'Import source archives first')
    shortcuts = soup.new_tag('div', attrs={'class':'archive-systems'})
    container.append(shortcuts)
    for platform in ('iOS', 'Android'):
        jump = soup.new_tag('a', href='#source-' + platform.lower())
        jump.string = platform
        shortcuts.append(jump)
        title = soup.new_tag('h3', id='source-' + platform.lower())
        title.string = platform
        grid = soup.new_tag('div', attrs={'class':'archive-grid', 'dir':'ltr'})
        container.extend([title, grid])
        for tag, row in data.items():
            if tag.startswith('android-') != (platform == 'Android'):
                continue
            link = soup.new_tag('a', id=tag, href=BASE + row['file'])
            link.string = f"{row['version']} ({row['build']})"
            size = soup.new_tag('small')
            size.string = f"ZIP  {row['size'] / 1e6:.1f} MB"
            link.append(size)
            grid.append(link)
    checksums = soup.new_tag('a', href='/downloads/SHA256SUMS.txt')
    checksums.string = 'SHA-256'
    shortcuts.append(checksums)
    patch = soup.new_tag('a', href='/downloads/' + PATCH + '.txt')
    patch.string = 'Stockfish 19, src/shm.h (.patch)'
    soup.select_one('#stockfish').append(patch)


def check_assets(public):
    data = records()
    info = json.loads(subprocess.check_output(['gh','release','view',RELEASE,'-R',SITE,'--json','isDraft,assets']))
    if public:
        require(not info['isDraft'], 'The download release is still a draft')
    assets = {asset['name']:asset for asset in info['assets']}
    patch_sha = sha256((FILES / (PATCH + '.txt')).read_bytes()).hexdigest()
    for tag, row in data.items():
        asset = assets.get(row['file'], {})
        require(asset.get('state') == 'uploaded' and asset.get('size') == row['size']
                and asset.get('digest') == 'sha256:' + row['sha256'], f'{tag} remote asset mismatch')
        require(row['patchSHA256'] == patch_sha, f'{tag} patch mismatch')
    if public:
        with ThreadPoolExecutor(max_workers=5) as pool:
            list(pool.map(check_download, data.values()))
    print(f'Validated {len(data)} release assets, public downloads checked: {public}')


def check_download(row):
    for delay in (0, 2, 6, 15):
        time.sleep(delay)
        try:
            with requests.get(BASE + row['file'], stream=True, timeout=30,
                              headers={'Range':'bytes=0-3'}) as response:
                if (response.status_code in (200, 206) and next(response.iter_content(4), None) == b'PK\x03\x04'
                    and (response.headers.get('Content-Range','').endswith('/' + str(row['size']))
                         or response.headers.get('Content-Length') == str(row['size']))):
                    return
        except requests.RequestException:
            pass
    raise ValueError('Download failed: ' + row['file'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('import', 'check', 'verify'))
    parser.add_argument('directory', nargs='?', type=Path)
    args = parser.parse_args()
    if args.action == 'import':
        if not args.directory:
            parser.error('Provide the directory containing archives.json and ZIPs')
        import_archives(args.directory)
    else:
        check_assets(args.action == 'verify')
