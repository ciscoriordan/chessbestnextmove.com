#!/usr/bin/env python3
"""Validate generated localized pages and the imported flag assets without network calls."""
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from PIL import Image
import website
from site_locales import CAPTURE_FALLBACKS, STORE_LOCALES

root=website.ROOT
problems=[]
count=0
for language in website.LANGUAGES:
    for page in website.PAGES:
        path=root/page if language=='en' else root/language/page
        soup=BeautifulSoup(path.read_text(),'html.parser')
        count+=1
        def check(condition,message):
            if not condition:problems.append(f'{path.relative_to(root)}: {message}')
        check(soup.html.get('lang')==language,'wrong html language')
        check({x['hreflang'] for x in soup.select('link[rel=alternate][hreflang]')}
              == set(website.LANGUAGES) | {'x-default'}, 'incorrect language alternatives')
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
        if page=='index.html':
            check(soup.select_one('#watch-title').get_text(strip=True)=='Apple Watch', 'Watch heading must be Apple Watch')
            check(soup.select_one('#ipad-title').get_text(strip=True)=='iPad', 'iPad heading must be iPad')
            check(len(soup.select('.shots-section .shot'))==5, 'expected five current iPhone screenshots')
            check(len(soup.select('.shots-wide .shot'))==2, 'expected two current iPad screenshots')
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
            badge=soup.select_one('.app-store-link')
            check(badge is not None and bool(badge.get('aria-label')), 'App Store badge needs an accessible link name')
            check(badge is not None and badge.img is not None and badge.img.get('alt')=='', 'App Store badge image must be decorative')
            check(badge is not None and badge.img is not None and badge.img.get('src','').endswith(f'app-store-badges/{language}.svg'), 'wrong App Store badge language')
        if page=='support.html':
            setup=soup.select_one('#apple-watch ol.watch-setup')
            check(setup is not None and len(setup.find_all('li',recursive=False))>=4,
                  'Watch setup must be an ordered list of steps')
urls=ET.fromstring((root/'sitemap.xml').read_text())
if len(urls)!=len(website.LANGUAGES)*(len(website.PAGES)-1):
    problems.append('sitemap must list all public pages in all website locales')
manifest=json.loads((root/'images/flags/manifest.json').read_text())
for flag in (root/'images/flags').glob('*.svg'):
    expected=manifest['files'][flag.stem]['sha256']
    if hashlib.sha256(flag.read_bytes()).hexdigest()!=expected:problems.append('changed flag '+flag.name)
    tree=ET.fromstring(flag.read_text())
    for element in tree.iter():
        if element.tag.split('}')[-1] in {'script','foreignObject','image'}:problems.append('unsafe flag '+flag.name)
badge_manifest=json.loads((root/'images/app-store-badges/manifest.json').read_text())
screens=json.loads((root/'images/screens/manifest.json').read_text())
watch=json.loads((root/'images/watch/manifest.json').read_text())
if screens['sourceTag']!=watch['sourceTag'] or screens['sourceCommit']!=watch['sourceCommit']:
    problems.append('phone/tablet and Watch screenshots use different app sources')
for listing_locale, (language, _) in STORE_LOCALES.items():
    capture_locale = CAPTURE_FALLBACKS.get(listing_locale, listing_locale)
    if len(screens['locales'].get(language,{}))!=7:
        problems.append('missing reviewed screenshots '+language)
    for scene in screens['locales'].get(language,{}).values():
        if scene.get('captureLocale')!=capture_locale:
            problems.append('incorrect capture language '+language+'/'+scene['sourceImage'])
        if scene.get('presentation')!='native-capture':
            problems.append('screenshot must use the native capture '+language+'/'+scene['sourceImage'])
        for asset in scene['images'].values():
            file=root/'images/screens'/asset['image']
            if not file.exists() or hashlib.sha256(file.read_bytes()).hexdigest()!=asset['sha256']:
                problems.append('changed screenshot '+asset['image'])
    file=root/'images/watch'/watch['locales'][language]['image']
    if watch['locales'][language].get('captureLocale') != capture_locale:
        problems.append('incorrect Watch capture language '+language)
    if hashlib.sha256(file.read_bytes()).hexdigest()!=watch['locales'][language]['webSHA256']:
        problems.append('changed Watch screenshot '+language)
for language in website.LANGUAGES:
    badge=root/f'images/app-store-badges/{language}.svg'
    if not badge.exists() or hashlib.sha256(badge.read_bytes()).hexdigest()!=badge_manifest['files'][language]['sha256']:
        problems.append('missing or changed App Store badge '+language)
if problems:raise SystemExit('\n'.join(problems))
print(f'{count} pages: language navigation, links, fragments, images, and sitemap valid; {len(STORE_LOCALES)} circular flags checked.')
