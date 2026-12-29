"""Adapt the original text without changing URLs, markup, code or license titles."""
import re

SPELLINGS = {
    'analyze':'analyse', 'analyzes':'analyses', 'analyzing':'analysing', 'analyzed':'analysed',
    'behavior':'behaviour', 'canceled':'cancelled', 'canceling':'cancelling',
    'center':'centre', 'color':'colour', 'colors':'colours', 'colored':'coloured',
    'customize':'customise', 'license':'licence', 'licenses':'licences',
    'optimized':'optimised', 'rasterized':'rasterised', 'recognize':'recognise',
    'recognized':'recognised', 'recognizes':'recognises',
}
TOKENS = re.compile(
    r'<(?:code|pre)\b[^>]*>.*?</(?:code|pre)>|<[^>]+>|https?://[^\s<]+|'
    r'(?:GNU (?:Lesser )?General Public|SIL Open Font|Open Database|Apache|MIT) License|'
    r'\b[A-Za-z]+\b', re.DOTALL
)

def adapt(source, locale):
    def replace(match):
        word = match.group()
        key = word.lower()
        if locale == 'en-CA' and (key.startswith('analy') or 'iz' in key):
            return word
        alt = SPELLINGS.get(key)
        if not alt:
            return word
        return alt.upper() if word.isupper() else alt.capitalize() if word.istitle() else alt
    return TOKENS.sub(replace, source)
