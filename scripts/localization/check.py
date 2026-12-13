#!/usr/bin/env python3
"""Validate generated localized pages and the imported flag assets without network calls."""
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
from PIL import Image
import website
from site_locales import CAPTURE_FALLBACKS, STORE_LOCALES

root=website.ROOT
problems=[]
count=0
wordmark=root/'images/wordmark.svg'
wordmark_svg=ET.fromstring(wordmark.read_text())
wordmark_title=wordmark_svg.find('{http://www.w3.org/2000/svg}title')
if wordmark_title is None or wordmark_title.text != website.APP_NAME:
    problems.append('wordmark SVG must use the current app name')
wordmark_key='v='+hashlib.sha256(wordmark.read_bytes()).hexdigest()[:12]
for language in website.LANGUAGES:
    for page in website.PAGES:
        path=root/page if language=='en' else root/language/page
        soup=BeautifulSoup(path.read_text(),'html.parser')
        count+=1
        def check(condition,message):
            if not condition:problems.append(f'{path.relative_to(root)}: {message}')
        check(soup.html.get('lang')==language,'wrong html language')
        check({x['hreflang']: x['href'] for x in soup.select('link[rel=alternate][hreflang]')}
              == {code: website.page_url(code, page) for code in website.LANGUAGES}
              | {'x-default': website.page_url('en', page)}, 'incorrect language alternatives')
        check(website.APP_NAME in soup.title.get_text(), 'page title must use the current app name')
        for image in soup.select('img.wordmark'):
            check(image.get('alt')==website.APP_NAME, 'wordmark must have the current accessible name')
            check(image.get('height')==wordmark_svg.get('height') and image.get('width')==wordmark_svg.get('width'),
                  'wordmark dimensions differ from SVG')
            check(urlsplit(image['src']).query==wordmark_key, 'wordmark cache key is stale')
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
            badge=soup.select_one('.app-store-link')
            check(badge is not None and bool(badge.get('aria-label')), 'App Store badge needs an accessible link name')
            check(badge is not None and badge.img is not None and badge.img.get('alt')=='', 'App Store badge image must be decorative')
            check(badge is not None and badge.img is not None and badge.img.get('src','').endswith(f'app-store-badges/{language}.svg'), 'wrong App Store badge language')
            play=soup.select_one('.google-play-link')
            check(play is not None and bool(play.get('aria-label')), 'Google Play badge needs an accessible link name')
            check(play is not None and play.get('href')=='https://play.google.com/store/apps/details?id=com.motomatic.chessbestmove', 'wrong Google Play listing')
            check(play is not None and play.img is not None and play.img.get('alt')=='', 'Google Play badge image must be decorative')
            check(play is not None and play.img is not None and play.img.get('src','').endswith(f'google-play-badges/{language}.png'), 'wrong Google Play badge language')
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
badge_manifest=json.loads((root/'images/app-store-badges/manifest.json').read_text())
screens=json.loads((root/'images/screens/manifest.json').read_text())
watch=json.loads((root/'images/watch/manifest.json').read_text())
def valid_capture_source(source):
    return (re.fullmatch(r'\d+\.\d+(?:\.\d+)?', source.get('appVersion', ''))
            and source.get('sourceTag') == 'v' + source['appVersion']
            and re.fullmatch(r'[0-9a-f]{40}', source.get('sourceCommit', '')))

for family, source in [('phone/tablet', screens), ('Watch', watch)]:
    if not valid_capture_source(source):
        problems.append('invalid corresponding source for ' + family + ' captures')
for listing_locale, (language, _) in STORE_LOCALES.items():
    capture_locale = CAPTURE_FALLBACKS.get(listing_locale, listing_locale)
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
for language in website.LANGUAGES:
    badge=root/f'images/app-store-badges/{language}.svg'
    if not badge.exists() or hashlib.sha256(badge.read_bytes()).hexdigest()!=badge_manifest['files'][language]['sha256']:
        problems.append('missing or changed App Store badge '+language)
if problems:raise SystemExit('\n'.join(problems))
print(f'{count} pages: language navigation, links, fragments, images, and sitemap valid; {len(STORE_LOCALES)} circular flags checked.')
