#!/usr/bin/env python3
"""Validate generated localized pages and the imported flag assets without network calls."""
import hashlib
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit
import xml.etree.ElementTree as ET
from bs4 import BeautifulSoup
import website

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
        check(len(soup.select('link[rel=alternate][hreflang]'))==8,'missing language alternatives')
        check(len(soup.select('.language-picker a'))==7,'missing language choice')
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
            check(len(soup.select('.opening .display img'))==2,'icon and wordmark must share title row')
            badge=soup.select_one('.app-store-link')
            check(badge is not None and bool(badge.get('aria-label')), 'App Store badge needs an accessible link name')
            check(badge is not None and badge.img is not None and badge.img.get('alt')=='', 'App Store badge image must be decorative')
            check(badge is not None and badge.img is not None and badge.img.get('src','').endswith(f'app-store-badges/{language}.svg'), 'wrong App Store badge language')
urls=ET.fromstring((root/'sitemap.xml').read_text())
if len(urls)!=42:problems.append('sitemap must list 42 public pages')
manifest=json.loads((root/'images/flags/manifest.json').read_text())
for flag in (root/'images/flags').glob('*.svg'):
    expected=manifest['files'][flag.stem]['sha256']
    if hashlib.sha256(flag.read_bytes()).hexdigest()!=expected:problems.append('changed flag '+flag.name)
    tree=ET.fromstring(flag.read_text())
    for element in tree.iter():
        if element.tag.split('}')[-1] in {'script','foreignObject','image'}:problems.append('unsafe flag '+flag.name)
badge_manifest=json.loads((root/'images/app-store-badges/manifest.json').read_text())
for language in website.LANGUAGES:
    badge=root/f'images/app-store-badges/{language}.svg'
    if not badge.exists() or hashlib.sha256(badge.read_bytes()).hexdigest()!=badge_manifest['files'][language]['sha256']:
        problems.append('missing or changed App Store badge '+language)
if problems:raise SystemExit('\n'.join(problems))
print(f'{count} pages: language navigation, links, fragments, images, and sitemap valid; 7 circular flags checked.')
