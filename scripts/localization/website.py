#!/usr/bin/env python3
"""Extract, translate with DeepL, and build static localized pages reproducibly."""
import argparse
from collections import Counter
import hashlib
import html
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit

from bs4 import BeautifulSoup, Comment, NavigableString
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import source_downloads
from site_locales import LANGUAGES, RTL_LANGUAGES
from regional_english import adapt

DATA = ROOT / 'localization'
ORIGIN = 'https://' + (ROOT / 'CNAME').read_text().strip()
APP_NAME = 'Chess Best Next Move'
DEEPL_TARGETS = {'es': 'ES', 'es-MX': 'ES-419', 'pt-BR': 'PT-BR', 'fr': 'FR', 'de': 'DE',
                 'it': 'IT', 'tr': 'TR', 'hi': 'HI', 'pl': 'PL', 'nl': 'NL', 'da': 'DA', 'id': 'ID',
                 'ru': 'RU', 'th': 'TH', 'ms': 'MS', 'ko': 'KO', 'zh-Hans': 'ZH-HANS', 'ja': 'JA', 'fr-CA': 'FR-CA'}
TARGETS = (*DEEPL_TARGETS, 'sv', 'el', 'ar', 'he', 'ro', 'nb', 'fi', 'sk', 'uk', 'cs', 'vi', 'fil', 'en-GB', 'en-AU', 'en-CA', 'pt-PT', 'zh-Hant', 'ca', 'hr', 'hu', 'sl', 'kk', 'bn', 'gu', 'kn', 'ml', 'mr', 'or', 'pa', 'ta', 'te', 'ur')
PAGES = ['index.html','support.html','privacy.html','terms.html','source.html','samples.html','404.html']
BLOCKS = {'title','h1','h2','h3','h4','p','li','dt','dd','th','td','button','figcaption'}
CONTEXT = f'Translate the interface and website of {APP_NAME}, an iPhone and iPad app for studying chess positions from screenshots. Keep {APP_NAME}, Motomatic LLC, Stockfish, App Store, Siri, VoiceOver, TestFlight, GPLv3 and URLs unchanged. Use Apple official terminology for Photos, Shortcuts, Settings, Control Center, Action button, Back Tap and Apple Account. Translate chess terms as chess, not business. Use natural, concise language and normal capitalization for the target language. Preserve all HTML tags and attributes.'


def page_url(locale, page):
    directory = '' if locale == 'en' else locale + '/'
    return f"{ORIGIN}/{directory}{'' if page == 'index.html' else page}"


def key(text):
    return hashlib.sha256(text.encode()).hexdigest()[:20]


def entries(soup):
    chosen = []
    for tag in soup.find_all(list(BLOCKS) + ['a','span']):
        if tag.find_parent(['script','style','pre','code']) or tag.find_parent(class_='language-picker'):
            continue
        if tag.find(list(BLOCKS)):
            continue
        if any(parent in chosen for parent in tag.parents):
            continue
        text = tag.get_text(' ', strip=True)
        if not re.search('[A-Za-z]', text) or text in {APP_NAME,'Motomatic LLC','Stockfish 19','App Store','GPLv3','Siri','VoiceOver','TestFlight'} or text.startswith(('https://','support@')):
            continue
        chosen.append(tag)
        yield tag, None, tag.decode_contents()
    for tag in soup.find_all(True):
        for attribute in ('alt','aria-label'):
            text = tag.get(attribute)
            if text and text != APP_NAME:
                yield tag, attribute, text
        if tag.name == 'meta' and (tag.get('name') == 'description' or tag.get('property') in {'og:title','og:description'}):
            yield tag, 'content', tag['content']


def extract():
    result = {}
    for page in PAGES:
        soup = BeautifulSoup((DATA/'en'/page).read_text(), 'html.parser')
        for _,_,text in entries(soup):
            item=result.setdefault(key(text), {'source':text,'pages':[]})
            if page not in item['pages']: item['pages'].append(page)
    return result


def translate(source, locale):
    destination = DATA/'deepl'/f'{locale}.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    saved = json.loads(destination.read_text()) if destination.exists() else {}
    pending=[(k,v) for k,v in source.items() if k not in saved]
    token=os.environ.get('DEEPL_API_KEY')
    if not token: token=(Path.home()/'.config/chessbestmove/deepl-api-key').read_text().strip()
    for offset in range(0,len(pending),35):
        batch=pending[offset:offset+35]
        payload={'text':[v['source'] for _,v in batch],'source_lang':'EN','target_lang':DEEPL_TARGETS[locale],'tag_handling':'html','context':CONTEXT,'preserve_formatting':True}
        for attempt in range(4):
            response=requests.post('https://api-free.deepl.com/v2/translate',headers={'Authorization':'DeepL-Auth-Key '+token},json=payload,timeout=90)
            if response.status_code not in {429,500,502,503,504}: break
            time.sleep(2 ** attempt)
        if not response.ok: raise RuntimeError(f'DeepL failed: HTTP {response.status_code}')
        translated=response.json()['translations']
        if len(translated)!=len(batch): raise RuntimeError('Incomplete translation response')
        for (k,v),item in zip(batch,translated):
            saved[k]={'source':v['source'],'translation':item['text'],'translatedAt':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())}
        destination.write_text(json.dumps(saved,ensure_ascii=False,indent=2)+'\n')
        print(f'{locale}: {min(offset+len(batch),len(pending))}/{len(pending)}',flush=True)


def picker(soup,locale,page):
    old=soup.select_one('.language-picker')
    if old: old.decompose()
    details=soup.new_tag('details',attrs={'class':'language-picker'})
    summary=soup.new_tag('summary',attrs={'lang':locale})
    asset_prefix='' if locale=='en' else '../'
    summary.append(soup.new_tag('img',src=asset_prefix+f'images/flags/{locale}.svg',alt='',width='22',height='22'))
    name=soup.new_tag('span');name.string=LANGUAGES[locale];summary.append(name)
    details.append(summary)
    listing=soup.new_tag('ul')
    for code,name in LANGUAGES.items():
        item=soup.new_tag('li')
        prefix='' if locale=='en' else '../'
        href=prefix+('' if code=='en' else code+'/')+('' if page=='index.html' else page)
        anchor=soup.new_tag('a',href=href or './',attrs={'lang':code,'hreflang':code})
        if code==locale: anchor['aria-current']='page'
        anchor.append(soup.new_tag('img',src=asset_prefix+f'images/flags/{code}.svg',alt='',width='20',height='20'))
        label=soup.new_tag('span');label.string=name;anchor.append(label)
        item.append(anchor); listing.append(item)
    details.append(listing)
    soup.select_one('.site-header .wrap').append(details)


def normalize_links(source, translation):
    """DeepL sometimes splits one link into consecutive links around individual words.

    Rejoin only a single original link, with identical attributes and text-only gaps.
    Leave separate links, changed destinations, and other markup for validation to reject.
    """
    original=BeautifulSoup(source,'html.parser')
    result=BeautifulSoup(translation,'html.parser')
    attributes=lambda tag: tuple(sorted((k,str(v)) for k,v in tag.attrs.items()))
    originals=Counter(attributes(tag) for tag in original.find_all('a'))
    for attrs,count in originals.items():
        if count!=1: continue
        links=[tag for tag in result.find_all('a') if attributes(tag)==attrs]
        if len(links)<2 or any(link.parent is not links[0].parent for link in links): continue
        first,last=links[0],links[-1]
        between=[]
        for node in first.next_siblings:
            between.append(node)
            if node is last: break
        if any(not isinstance(node,NavigableString) and node not in links for node in between): continue
        for node in between:
            if isinstance(node,NavigableString): first.append(node.extract())
            else:
                for child in list(node.contents): first.append(child.extract())
                node.decompose()
    return str(result)


def checked_translation(source, raw, reviewed, locale, entry_key, draft):
    item=source[entry_key]
    review=reviewed.get(entry_key)
    machine=raw.get(entry_key)
    if not machine and not review:
        raise RuntimeError(f'Missing translation: {locale}, {entry_key}')
    if machine and machine['source']!=item['source']:
        raise RuntimeError(f'Stale DeepL draft: {locale}, {entry_key}')
    if review and review.get('source')!=item['source']:
        raise RuntimeError(f'Stale editorial review: {locale}, {entry_key}')
    if not draft and not review:
        raise RuntimeError(f'Editorial review required: {locale}, {entry_key}. Use --draft only for local previews.')
    value=review['translation'] if review else machine['translation']
    value=normalize_links(item['source'],value)
    # Translators may reorder inline elements, but must not change destinations or
    # identifiers. Replacing text must not quietly change navigation or markup.
    def markup(text):
        soup=BeautifulSoup(text,'html.parser')
        return Counter((tag.name,tuple(sorted((k,str(v)) for k,v in tag.attrs.items()))) for tag in soup.find_all(True))
    if markup(value)!=markup(item['source']):
        raise RuntimeError(f'Translation changed HTML markup: {locale}, {entry_key}')
    return value


def apply_app_name(soup, locale, wordmark):
    title = wordmark['name']
    if title != APP_NAME:
        for node in soup.find_all(string=lambda value: value and APP_NAME in value):
            if isinstance(node, Comment) or node.parent.name in {'script', 'style'}:
                continue
            value = str(node)
            if node.parent.name == 'title':
                value = re.sub(re.escape(APP_NAME) + r'\s*:\s*', title + ' — ', value, count=1)
            node.replace_with(value.replace(APP_NAME, title))
        for tag in soup.find_all(True):
            attributes = ('alt', 'aria-label')
            if tag.name == 'meta' and (tag.get('name') == 'description' or tag.get('property') in {'og:title', 'og:description'}):
                attributes += ('content',)
            for attribute in attributes:
                value = tag.get(attribute, '')
                if APP_NAME in value:
                    if tag.get('property') == 'og:title':
                        value = re.sub(re.escape(APP_NAME) + r'\s*:\s*', title + ' — ', value, count=1)
                    tag[attribute] = value.replace(APP_NAME, title)
    prefix = '' if locale == 'en' else '../'
    for image in soup.select('img.wordmark'):
        image['src'] = prefix + wordmark['image'] + '?v=' + wordmark['sha256'][:12]
        image['alt'] = title
        image['width'] = str(wordmark['width'])
        image['height'] = str(wordmark['height'])


def add_preview_links(soup, locale):
    """Expose verified movies where the storefront has no language slot."""
    folder = ROOT / 'videos' / locale
    titles = {'kk': ('Қазақша iOS нұсқасы әзірленіп жатыр.',
                     {'search': 'Қысқаша шолу', 'phone': 'iPhone бейнесі', 'pad': 'iPad бейнесі'})}
    if locale not in titles:
        return
    films = json.loads((folder / 'manifest.json').read_text())
    notice, names = titles[locale]
    intro = soup.new_tag('p', attrs={'class': 'launch-offer'})
    if films.get('previewRevision'):
        intro.append(notice)
        intro.append(soup.new_tag('br'))
    for idx, (kind, text) in enumerate(names.items()):
        film = films['videos'][kind]
        if idx:
            intro.append(', ')
        link = soup.new_tag('a', href=f"../videos/{locale}/{film['file']}?v={film['sha256'][:12]}")
        link.string = text
        intro.append(link)
    soup.select_one('.opening .launch-offer').insert_after(intro)


def build(source, draft=False):
    # Validate the complete translation set before replacing any published page.
    translations={}
    for locale in TARGETS:
        if locale.startswith('en-'):
            translations[locale]={k:adapt(item['source'],locale) for k,item in source.items()}
            continue
        raw_path=DATA/'deepl'/f'{locale}.json'
        raw=json.loads(raw_path.read_text()) if raw_path.exists() else {}
        review_path=DATA/'reviewed'/f'{locale}.json'
        reviewed=json.loads(review_path.read_text()) if review_path.exists() else {}
        translations[locale]={k:checked_translation(source,raw,reviewed,locale,k,draft) for k in source}
    urls=[]
    outputs={}
    stylesheet_version=hashlib.sha256((ROOT/'site.css').read_bytes()).hexdigest()[:12]
    gallery_version=hashlib.sha256((ROOT/'gallery.js').read_bytes()).hexdigest()[:12]
    wordmarks=json.loads((ROOT/'images/wordmarks/manifest.json').read_text())['locales']
    if wordmarks.keys() != LANGUAGES.keys():
        raise RuntimeError('The wordmark manifest must cover every website language')
    for locale in LANGUAGES:
        for page in PAGES:
            soup=BeautifulSoup((DATA/'en'/page).read_text(),'html.parser')
            for stylesheet in soup.select('link[rel=stylesheet][href="site.css"]'):
                stylesheet['href']='site.css?v='+stylesheet_version
            for gallery in soup.select('script[src="gallery.js"]'):
                gallery['src']='gallery.js?v='+gallery_version
            for image in soup.select('img[data-localized-src]'):
                image['src'] = image['data-localized-src'].replace('{locale}', locale)
                del image['data-localized-src']
            for anchor in soup.select('a[data-localized-href]'):
                anchor['href'] = anchor['data-localized-href'].replace('{locale}', locale)
                del anchor['data-localized-href']
            # Screenshot updates must not reuse old image bytes from a browser cache.
            for tag in soup.select('img[src], a[href]'):
                attribute = 'src' if tag.name == 'img' else 'href'
                asset = tag[attribute]
                if asset.startswith(('images/screens/', 'images/watch/')) and asset.endswith('.webp'):
                    checksum = hashlib.sha256((ROOT / asset).read_bytes()).hexdigest()[:12]
                    tag[attribute] = asset + '?v=' + checksum
            if locale!='en':
                for tag,attribute,text in [item for item in entries(soup) if item[1] is None]:
                    k=key(text)
                    value=translations[locale][k]
                    fragment=BeautifulSoup(value,'html.parser')
                    tag.clear()
                    for node in list(fragment.contents): tag.append(node)
                # Re-read attributes after replacing blocks: the old nested nodes are
                # detached by tag.clear(). Attribute values also need HTML entity decoding.
                for tag,attribute,text in [item for item in entries(soup) if item[1] is not None]:
                    value=translations[locale][key(text)]
                    tag[attribute]=html.unescape(value)
                for tag in soup.find_all(True):
                    for attribute in ('href','src'):
                        value=tag.get(attribute,'')
                        if not value or urlsplit(value).scheme or value.startswith(('#','/')): continue
                        if value in {'./','index.html'} or value.split('#')[0] in PAGES: continue
                        tag[attribute]='../'+value
            if page == 'index.html':
                add_preview_links(soup, locale)
            if page == 'source.html':
                source_downloads.render(soup)
            soup.html['lang']=locale
            if locale in RTL_LANGUAGES:
                soup.html['dir'] = 'rtl'
            apply_app_name(soup,locale,wordmarks[locale])
            canonical=page_url(locale,page)
            canonical_tag = soup.find('link',rel='canonical')
            if canonical_tag: canonical_tag['href']=canonical
            og=soup.find('meta',attrs={'property':'og:url'})
            if og: og['content']=canonical
            share_image=soup.find('meta',attrs={'property':'og:image'})
            if share_image: share_image['content']=ORIGIN+share_image['content']
            for old in soup.select('link[hreflang]'): old.decompose()
            for alternate in LANGUAGES:
                link=soup.new_tag('link',rel='alternate',hreflang=alternate,href=page_url(alternate,page))
                soup.head.append(link)
            soup.head.append(soup.new_tag('link',rel='alternate',hreflang='x-default',href=page_url('en',page)))
            picker(soup,locale,page)
            if page == '404.html':
                # The host serves the root 404 at arbitrary depths. Absolute local paths
                # keep its links valid even when the missing URL has several segments.
                for tag in soup.find_all(True):
                    for attribute in ('href','src'):
                        value=tag.get(attribute,'')
                        if not value or urlsplit(value).scheme or value.startswith(('#','/')): continue
                        if value.startswith('../'): tag[attribute]='/'+value.removeprefix('../')
                        elif value in {'./','index.html'}: tag[attribute]='/'+('' if locale=='en' else locale+'/')
                        elif value.split('#')[0] in PAGES: tag[attribute]='/'+('' if locale=='en' else locale+'/')+value
                        else: tag[attribute]='/'+value
            soup.insert(1,Comment(' Generated by scripts/localization/website.py. Edit localization/en or localization/reviewed instead. '))
            destination=ROOT/locale/page if locale!='en' else ROOT/page
            outputs[destination]=str(soup).rstrip()+'\n'
            if page != '404.html': urls.append(canonical)
    outputs[ROOT/'sitemap.xml']='<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'  <url><loc>{url}</loc></url>\n' for url in urls)+'</urlset>\n'
    outputs[ROOT/'robots.txt']=f'User-agent: *\nAllow: /\n\nSitemap: {ORIGIN}/sitemap.xml\n'
    for destination,content in outputs.items():
        destination.parent.mkdir(parents=True,exist_ok=True)
        destination.write_text(content)


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('action',choices=['extract','translate','build'])
    parser.add_argument('--locale',choices=list(TARGETS))
    parser.add_argument('--draft',action='store_true',help='Allow unreviewed translations for local previews.')
    args=parser.parse_args()
    if args.action == 'translate' and args.locale and args.locale not in DEEPL_TARGETS:
        parser.error(f'{args.locale} uses reviewed translations')
    source=extract()
    DATA.mkdir(exist_ok=True)
    (DATA/'source.json').write_text(json.dumps(source,ensure_ascii=False,indent=2)+'\n')
    print(f'{len(source)} strings, {sum(len(v["source"]) for v in source.values())} source characters',flush=True)
    if args.action=='translate':
        for locale in ([args.locale] if args.locale else DEEPL_TARGETS): translate(source,locale)
    if args.action=='build': build(source,draft=args.draft)
