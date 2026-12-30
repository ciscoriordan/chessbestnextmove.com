"""Refresh the reviewed download text while preserving the localized license grants."""

import json
import re
import website

DOWNLOAD = {
    'en': 'Download the source code for your version and build.',
    'ar': 'نزّل الشفرة المصدرية المطابقة لرقم الإصدار ورقم البناء لديك.',
    'ca': 'Descarrega el codi font de la teva versió i compilació.',
    'cs': 'Stáhněte si zdrojový kód pro svou verzi a sestavení.',
    'da': 'Hent kildekoden til din version og dit build.',
    'de': 'Lade den Quellcode für deine Version und Buildnummer herunter.',
    'el': 'Κατεβάστε τον πηγαίο κώδικα για την έκδοση και τον αριθμό δομής της εφαρμογής σας.',
    'es': 'Descarga el código fuente de tu versión y compilación.',
    'fi': 'Lataa oman versiosi ja koontiversiosi lähdekoodi.',
    'fil': 'I-download ang source code para sa iyong bersyon at build.',
    'fr': 'Téléchargez le code source correspondant à votre version et à votre numéro de build.',
    'he': 'הורידו את קוד המקור שמתאים לגרסה ולמספר ה-Build שלכם.',
    'hi': 'अपने वर्शन और बिल्ड का सोर्स कोड डाउनलोड करें।',
    'hr': 'Preuzmite izvorni kod za svoju verziju i broj međuverzije.',
    'hu': 'Töltse le a verziójának és a buildszámának megfelelő forráskódot.',
    'id': 'Unduh kode sumber yang sesuai dengan versi dan nomor build Anda.',
    'it': 'Scarica il codice sorgente della tua versione e build.',
    'ja': 'お使いのバージョンとビルドに対応するソースコードをダウンロードしてください。',
    'ko': '사용 중인 버전과 빌드에 맞는 소스 코드를 다운로드하세요.',
    'ms': 'Muat turun kod sumber untuk versi dan nombor binaan anda.',
    'nb': 'Last ned kildekoden for din versjon og ditt byggnummer.',
    'nl': 'Download de broncode voor jouw versie en buildnummer.',
    'pl': 'Pobierz kod źródłowy odpowiadający Twojej wersji i numerowi kompilacji.',
    'pt-BR': 'Baixe o código-fonte da sua versão e compilação.',
    'pt-PT': 'Descarregue o código-fonte da sua versão e compilação.',
    'ro': 'Descarcă codul sursă pentru versiunea și numărul tău de compilare.',
    'ru': 'Скачайте исходный код для своей версии и сборки.',
    'sk': 'Stiahnite si zdrojový kód pre svoju verziu a zostavu.',
    'sl': 'Prenesite izvorno kodo za svojo različico in številko gradnje.',
    'sv': 'Hämta källkoden för din version och ditt byggnummer.',
    'th': 'ดาวน์โหลดซอร์สโค้ดที่ตรงกับเวอร์ชันและหมายเลขบิลด์ของคุณ',
    'tr': 'Sürümünüze ve derleme numaranıza uygun kaynak kodunu indirin.',
    'uk': 'Завантажте вихідний код для своєї версії та збірки.',
    'vi': 'Tải mã nguồn cho phiên bản và số bản dựng của bạn.',
    'zh-Hans': '下载与你的版本号和构建号对应的源代码。',
    'zh-Hant': '下載與你的版本和建置編號相符的原始碼。',
}
DOWNLOAD['es-MX'] = DOWNLOAD['es']
DOWNLOAD['fr-CA'] = 'Téléchargez le code source correspondant à votre version et à votre numéro de compilation.'


def refresh():
    source = website.extract()
    text = DOWNLOAD['en']
    terms = next(item['source'] for item in source.values() if 'source.html#repository' in item['source'])
    patch = next(item['source'] for item in source.values() if '<code>src/shm.h</code>' in item['source'])
    assert website.key(text) in source
    for locale in website.TARGETS:
        if locale.startswith('en-'):
            continue
        path = website.DATA / 'reviewed' / f'{locale}.json'
        rows = json.loads(path.read_text())
        if '317369715cc1b313d06b' not in rows:
            assert all(website.key(item) in rows for item in (text, terms, patch))
            continue
        grant = rows['317369715cc1b313d06b']['translation'].split('<a')[0]
        notice = rows['14cd3bf725677eed7970']['translation'].split('<a')[0]
        if locale == 'th':
            grant = grant.split(' แหล่งที่มาที่สอดคล้อง')[0]
            notice = notice.split(' ดูรายละเอียดการเปลี่ยนแปลง')[0]
        else:
            # Retain the grant, including the second sentence in Japanese and Korean.
            grant = re.split(r'(?<=[.。।])\s*', grant, maxsplit=2 if locale in ('ja', 'ko') else 1)
            grant = ('' if locale == 'ja' else ' ').join(grant[:-1])
            notice = notice[:max(notice.rfind('. '), notice.rfind('。'), notice.rfind('।')) + 1]
        assert 'GPL' in grant and 'src/shm.h' in notice and '/tmp' in notice, locale
        join = '' if locale in ('ja', 'zh-Hans', 'zh-Hant') else ' '
        new_terms = grant + join + '<a href="source.html#repository">' + DOWNLOAD[locale] + '</a>'
        for key in ('317369715cc1b313d06b', '14cd3bf725677eed7970', 'ec71ada4e0fff7156607',
                    '57fafecca786b2a07fd8', 'b11bc38212db05465322', '45e5849c4c87a83b90d0',
                    '148aa1c36d8dbd02535a', '710cea57cc5da31e6dbe', '6e878e4341b8e8672308',
                    'fe11d23eefee62b5eba8', '75b6aca9e9cc62de5609'):
            if key not in source:
                rows.pop(key, None)
        for original, value in ((text, DOWNLOAD[locale]), (terms, new_terms), (patch, notice)):
            rows[website.key(original)] = dict(source=original, translation=value,
                origin='Website source archive migration', reviewedAt='2026-12-30')
        path.write_text(json.dumps(rows, ensure_ascii=False, indent=2) + '\n')


if __name__ == '__main__':
    refresh()
