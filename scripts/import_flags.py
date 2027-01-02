#!/usr/bin/env python3
"""Copy the language picker's circular SVGs from a local svg-flags checkout."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    'en': 'circle/languages/en-us.svg',
    'en-GB': 'circle/countries/gb.svg',
    'en-AU': 'circle/countries/au.svg',
    'en-CA': 'circle/languages/en-ca.svg',
    'pt-PT': 'circle/countries/pt.svg',
    'zh-Hant': 'circle/other/locales/tw.svg',
    'ca': 'circle/states/es-ct.svg',
    'hr': 'circle/languages/hr.svg',
    'hu': 'circle/languages/hu.svg',
    'sl': 'circle/languages/sl.svg',
    'es': 'circle/languages/es.svg',
    'es-MX': 'circle/languages/es-mx.svg',
    'pt-BR': 'circle/countries/br.svg',
    'fr': 'circle/languages/fr.svg',
    'de': 'circle/languages/de.svg',
    'it': 'circle/languages/it.svg',
    'tr': 'circle/languages/tr.svg',
    'bn': 'circle/countries/bd.svg',
    'gu': 'circle/countries/in.svg',
    'kn': 'circle/countries/in.svg',
    'ml': 'circle/countries/in.svg',
    'mr': 'circle/countries/in.svg',
    'or': 'circle/countries/in.svg',
    'pa': 'circle/countries/in.svg',
    'ta': 'circle/countries/in.svg',
    'te': 'circle/countries/in.svg',
    'ur': 'circle/countries/pk.svg',
    'hi': 'circle/languages/hi.svg',
    'pl': 'circle/languages/pl.svg',
    'nl': 'circle/languages/nl.svg',
    'sv': 'circle/languages/sv.svg',
    'el': 'circle/languages/el.svg',
    'ar': 'circle/languages/ar.svg',
    'da': 'circle/languages/da.svg',
    'id': 'circle/languages/id.svg',
    'he': 'circle/languages/he.svg',
    'ro': 'circle/languages/ro.svg',
    'nb': 'circle/languages/no.svg',
    'fi': 'circle/languages/fi.svg',
    'sk': 'circle/languages/sk.svg',
    'uk': 'circle/languages/uk.svg',
    'cs': 'circle/languages/cs.svg',
    'vi': 'circle/languages/vi.svg',
    'ru': 'circle/languages/ru.svg',
    'th': 'circle/languages/th.svg',
    'ms': 'circle/languages/ms.svg',
    'ko': 'circle/languages/ko.svg',
    'zh-Hans': 'circle/languages/zh.svg',
    'ja': 'circle/languages/ja.svg',
    'fr-CA': 'circle/languages/fr-ca.svg',
    'fil': 'circle/countries/ph.svg',
    'kk': 'circle/countries/kz.svg',
}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('checkout',type=Path)
    args=parser.parse_args()
    origin=args.checkout.resolve()
    revision=subprocess.check_output(['git','-C',str(origin),'rev-parse','HEAD'],text=True).strip()
    destination=ROOT/'images/flags'
    destination.mkdir(parents=True,exist_ok=True)
    manifest={'repository':'https://github.com/ciscoriordan/svg-flags','revision':revision,'license':'MIT','files':{}}
    for locale,relative in FILES.items():
        data=(origin/relative).read_bytes()
        tree=ET.fromstring(data)
        for node in tree.iter():
            if node.tag.rsplit('}',1)[-1] in {'script','foreignObject','image'}:
                raise ValueError(f'Unexpected SVG element in {relative}')
            for name,value in node.attrib.items():
                if name.rsplit('}',1)[-1]=='href' and not value.startswith('#'):
                    raise ValueError(f'External resource in {relative}')
        (destination/f'{locale}.svg').write_bytes(data)
        manifest['files'][locale]={'source':relative,'sha256':hashlib.sha256(data).hexdigest()}
    shutil.copyfile(origin/'LICENSE',destination/'LICENSE.txt')
    (destination/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(f'Imported {len(FILES)} circular flags from {revision[:12]}.')


if __name__=='__main__':main()
