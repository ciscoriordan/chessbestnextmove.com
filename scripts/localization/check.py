#!/usr/bin/env python3
"""Validate generated localized pages and the imported flag assets without network calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from PIL import Image
import website
import source_downloads
from import_screenshots import source_tag_for_build
from site_locales import CAPTURE_FALLBACKS, CAPTURE_LOCALES, RTL_LANGUAGES, STORE_LOCALES

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--preview', action='store_true', help='Allow captures from unpublished, locally tagged source candidates')
args = parser.parse_args()
root=website.ROOT
problems=[]
count=0
archives = source_downloads.records()
if not archives:
    problems.append('Missing source archives')
sums = (root / 'downloads/SHA256SUMS.txt').read_text()
if sums != ''.join(f"{row['sha256']}  {row['file']}\n" for row in archives.values()):
    problems.append('Source archive checksums differ from manifest')
wordmarks=json.loads((root/'images/wordmarks/manifest.json').read_text())['locales']
if wordmarks.keys() != website.LANGUAGES.keys() or {
        entry['appStoreLocale']: language for language,entry in wordmarks.items() if entry['appStoreLocale']
} != {
        locale: language for locale,(language,_) in STORE_LOCALES.items()}:
    problems.append('wordmarks must cover every website language and its App Store locale')
for language,mark in wordmarks.items():
    wordmark=root/mark['image']
    data=wordmark.read_bytes()
    title=ET.fromstring(data).find('{http://www.w3.org/2000/svg}title')
    if title is None or title.text != mark['name'] or hashlib.sha256(data).hexdigest() != mark['sha256']:
        problems.append(f'{language}: wrong wordmark title or checksum')
for language in website.LANGUAGES:
    mark=wordmarks[language]
    app_name=mark['name']
    for page in website.PAGES:
        path=root/page if language=='en' else root/language/page
        soup=BeautifulSoup(path.read_text(),'html.parser')
        count+=1
        def check(condition,message):
            if not condition:problems.append(f'{path.relative_to(root)}: {message}')
        check(soup.html.get('lang')==language,'wrong html language')
        if language in RTL_LANGUAGES:
            check(soup.html.get('dir') == 'rtl', 'language must read right to left')
        check({x['hreflang']: x['href'] for x in soup.select('link[rel=alternate][hreflang]')}
              == {code: website.page_url(code, page) for code in website.LANGUAGES}
              | {'x-default': website.page_url('en', page)}, 'incorrect language alternatives')
        check(app_name in soup.title.get_text(), 'page title must use the localized App Store name')
        for metadata in soup.select('meta[property="og:title"], meta[property="og:description"], meta[name="description"]'):
            check(app_name==website.APP_NAME or website.APP_NAME not in metadata['content'], 'metadata contains the English app name')
        if app_name!=website.APP_NAME:
            check(website.APP_NAME not in soup.get_text(' ',strip=True), 'page copy contains the English app name')
        for image in soup.select('img.wordmark'):
            check(image.get('alt')==app_name, 'wordmark must have the localized accessible name')
            check(image.get('height')==str(mark['height']) and image.get('width')==str(mark['width']),
                  'wordmark dimensions differ from the manifest')
            source=urlsplit(image['src'])
            actual=(root/source.path.lstrip('/') if source.path.startswith('/') else path.parent/source.path).resolve()
            check(actual==root/mark['image'], 'wordmark uses the wrong locale')
            check(source.query=='v='+mark['sha256'][:12], 'wordmark cache key is stale')
        if page!='404.html':
            expected_url=website.page_url(language, page)
            canonical=soup.select_one('link[rel=canonical]')
            share_url=soup.select_one('meta[property="og:url"]')
            share_image=soup.select_one('meta[property="og:image"]')
            check(canonical is not None and canonical['href']==expected_url, 'incorrect canonical URL')
            check(share_url is not None and share_url['content']==expected_url, 'incorrect sharing URL')
            check(share_image is not None and share_image['content']==website.ORIGIN+'/images/app-icon-1024.png',
                  'incorrect sharing image URL')
        check({x['hreflang'] for x in soup.select('.language-picker a')}
              == set(website.LANGUAGES), 'incorrect language choices')
        check(len(soup.select('.language-picker [aria-current=page]'))==1,'missing selected language')
        for tag in soup.select('.language-picker img'):
            check(tag.get('alt')=='','flag must be decorative')
        for tag in soup.find_all(True):
            if tag.name=='img':check('alt' in tag.attrs,'image has no alternative text')
            for attribute in ['href','src']:
                value=tag.get(attribute)
                if not value:continue
                parts=urlsplit(value)
                if parts.scheme or parts.netloc:
                    if attribute=='src':check(False,'external resource '+value)
                    continue
                local=(root/unquote(parts.path).lstrip('/') if parts.path.startswith('/') else path.parent/unquote(parts.path)) if parts.path else path
                if local.is_dir():local=local/'index.html'
                check(local.exists(),'missing local target '+value)
                if local.exists() and parts.fragment and local.suffix=='.html':
                    target=BeautifulSoup(local.read_text(),'html.parser')
                    check(target.find(id=unquote(parts.fragment)) is not None,'missing fragment '+value)
        if page == 'source.html':
            downloads = soup.select('.archive-grid a')
            check(len(downloads) == len(archives), 'wrong number of archive links')
            check({a['id']:a['href'] for a in downloads} ==
                  {t:source_downloads.BASE + r['file'] for t, r in archives.items()}, 'wrong source archive links')
            check(soup.find('a', href='/downloads/SHA256SUMS.txt') is not None, 'missing checksums')
            check(soup.find('a', href='/downloads/' + source_downloads.PATCH + '.txt') is not None, 'missing patch')
        if page == 'terms.html':
            check(soup.find('a', href='source.html#repository') is not None, 'missing source download link')
        if page=='index.html':
            check(soup.select_one('#watch-title').get_text(strip=True)=='Apple Watch', 'Watch heading must be Apple Watch')
            check(soup.select_one('#ipad-title').get_text(strip=True)=='iPad', 'iPad heading must be iPad')
            check(len(soup.select('.shots-section .shot'))==5, 'expected five current iPhone screenshots')
            check(len(soup.select('.shots-wide .shot'))==2, 'expected two current iPad screenshots')
            watch_link=soup.select_one('.watch-shot')
            check(watch_link is not None and watch_link.img is not None and watch_link['href']==watch_link.img['src'],
                  'Watch screenshot must link to its native-size image')
            dialog=soup.select_one('dialog.screenshot-preview')
            close=dialog.select_one('form[method=dialog] button') if dialog else None
            check(dialog is not None and bool(dialog.get('aria-label')) and close is not None
                  and bool(close.get('aria-label')), 'screenshot preview and close control need accessible names')
            for image in soup.select('.shot img, .watch-screen'):
                asset=urlsplit(image['src'])
                local=(path.parent/asset.path).resolve()
                check((f'images/watch/{language}.webp' if 'watch-screen' in image.get('class',[]) else f'images/screens/{language}/') in asset.path,
                      'screenshot uses another language')
                if local.exists():
                    checksum=hashlib.sha256(local.read_bytes()).hexdigest()[:12]
                    check(asset.query=='v='+checksum, 'screenshot cache key is stale')
                    with Image.open(local) as pixels:
                        check(pixels.size==(int(image['width']),int(image['height'])), 'screenshot dimensions differ from markup')
            for anchor in soup.select('.shot'):
                asset=urlsplit(anchor['href'])
                file=path.parent/asset.path
                check(f'images/screens/{language}/' in asset.path, 'full-size screenshot uses another language')
                if file.exists():
                    check(asset.query=='v='+hashlib.sha256(file.read_bytes()).hexdigest()[:12],
                          'full-size screenshot cache key is stale')
            check(len(soup.select('.opening .display img'))==2,'icon and wordmark must share title row')
            for selector, store, url in (
                ('.app-store-link', 'App Store', 'https://apps.apple.com/app/id6813529654'),
                ('.google-play-link', 'Google Play',
                 'https://play.google.com/store/apps/details?id=com.motomatic.chessbestmove'),
            ):
                button=soup.select_one(f'.download a.store-download{selector}')
                check(button is not None and button.get('href')==url, f'wrong {store} listing link')
                store_name = 'App Storu' if language == 'cs' and store == 'App Store' else store
                check(button is not None and store_name in button.get_text(' ',strip=True),
                      f'{store} button needs a visible, accessible link name')
        if page=='support.html':
            setup=soup.select_one('#apple-watch ol.watch-setup')
            check(setup is not None and len(setup.find_all('li',recursive=False))>=4,
                  'Watch setup must be an ordered list of steps')
urls=ET.fromstring((root/'sitemap.xml').read_text()).findall('.//{*}loc')
expected_urls={website.page_url(language, page) for language in website.LANGUAGES
               for page in website.PAGES if page!='404.html'}
if len(urls)!=len(expected_urls) or {url.text for url in urls}!=expected_urls:
    problems.append('sitemap must list all public pages in all website locales')
if f'Sitemap: {website.ORIGIN}/sitemap.xml' not in (root/'robots.txt').read_text().splitlines():
    problems.append('robots.txt must point to the site sitemap')
manifest=json.loads((root/'images/flags/manifest.json').read_text())
for flag in (root/'images/flags').glob('*.svg'):
    expected=manifest['files'][flag.stem]['sha256']
    if hashlib.sha256(flag.read_bytes()).hexdigest()!=expected:problems.append('changed flag '+flag.name)
    tree=ET.fromstring(flag.read_text())
    for element in tree.iter():
        if element.tag.split('}')[-1] in {'script','foreignObject','image'}:problems.append('unsafe flag '+flag.name)
screens=json.loads((root/'images/screens/manifest.json').read_text())
watch=json.loads((root/'images/watch/manifest.json').read_text())
def valid_capture_source(source):
    version = source.get('appVersion', '')
    build = str(source.get('appBuild', '1'))
    if source.get('unpublishedSource') and not args.preview:
        problems.append('Import screenshots again after publishing ' + source['sourceTag'])
    return (re.fullmatch(r'\d+\.\d+(?:\.\d+)?', version)
            and re.fullmatch(r'[1-9]\d*', build)
            and source.get('sourceTag') == source_tag_for_build(version, build)
            and re.fullmatch(r'[0-9a-f]{40}', source.get('sourceCommit', '')))

for family, source in [('phone/tablet', screens), ('Watch', watch)]:
    if not valid_capture_source(source):
        problems.append('invalid corresponding source for ' + family + ' captures')
for listing_locale, (language, _) in CAPTURE_LOCALES.items():
    capture_locale = CAPTURE_FALLBACKS.get(listing_locale, listing_locale)
    entries = [*screens['locales'].get(language, {}).values(), watch['locales'].get(language, {})]
    revisions = {entry.get('previewRevision') for entry in entries}
    if revisions != {None} and (len(revisions) != 1 or not re.fullmatch('[a-f0-9]{40}', next(iter(revisions)) or '')):
        problems.append('mismatched native gallery revisions ' + language)
    movies = root / 'videos' / language / 'manifest.json'
    if movies.is_file():
        batch = json.loads(movies.read_text())
        home = BeautifulSoup((root / language / 'index.html').read_text(), 'html.parser')
        links = {a['href'] for a in home.select('.opening a[href]')}
        revision = batch.get('previewRevision')
        if revision:
            entries = [*screens['locales'][language].values(), watch['locales'][language]]
            if not re.fullmatch('[a-f0-9]{40}', revision) or not all(
                r.get('previewRevision') == revision and re.fullmatch('[a-f0-9]{64}', r.get('captureManifestSHA256', ''))
                and 'sourceTag' not in r for r in entries
            ):
                problems.append('mismatched native preview sources ' + language)
        for kind in ('phone', 'pad', 'search'):
            video = batch['videos'][kind]
            path = movies.parent / video['file']
            sha = video['sha256']
            if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
                problems.append('incorrect preview video ' + str(path))
            if f'../videos/{language}/{path.name}?v={sha[:12]}' not in links:
                problems.append('missing preview video link ' + str(path))
    if len(screens['locales'].get(language,{}))!=7:
        problems.append('missing reviewed screenshots '+language)
    for scene in screens['locales'].get(language,{}).values():
        if 'sourceTag' in scene and not valid_capture_source(scene):
            problems.append('invalid corresponding source for '+language+'/'+scene['sourceImage'])
        if scene.get('captureLocale')!=capture_locale:
            problems.append('incorrect capture language '+language+'/'+scene['sourceImage'])
        if scene.get('presentation')!='native-capture':
            problems.append('screenshot must use the native capture '+language+'/'+scene['sourceImage'])
        for asset in scene['images'].values():
            file=root/'images/screens'/asset['image']
            if not file.exists() or hashlib.sha256(file.read_bytes()).hexdigest()!=asset['sha256']:
                problems.append('changed screenshot '+asset['image'])
    file=root/'images/watch'/watch['locales'][language]['image']
    if 'sourceTag' in watch['locales'][language] and not valid_capture_source(watch['locales'][language]):
        problems.append('invalid corresponding source for Watch capture '+language)
    if watch['locales'][language].get('captureLocale') != capture_locale:
        problems.append('incorrect Watch capture language '+language)
    if hashlib.sha256(file.read_bytes()).hexdigest()!=watch['locales'][language]['webSHA256']:
        problems.append('changed Watch screenshot '+language)
if problems:raise SystemExit('\n'.join(problems))
print(f'{count} pages: language navigation, links, fragments, images, and sitemap valid; {len(website.LANGUAGES)} circular flags checked.')
