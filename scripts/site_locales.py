"""Website languages and their source App Store localizations."""

STORE_LOCALES = {
    'en-US': ('en', 'English (US)'),
    'en-GB': ('en-GB', 'English (UK)'),
    'en-AU': ('en-AU', 'English (Australia)'),
    'en-CA': ('en-CA', 'English (Canada)'),
    'ca': ('ca', 'Català'),
    'hr': ('hr', 'Hrvatski'),
    'hu': ('hu', 'Magyar'),
    'sl-SI': ('sl', 'Slovenščina'),
    'es-ES': ('es', 'Español (España)'),
    'es-MX': ('es-MX', 'Español (Latinoamérica)'),
    'pt-PT': ('pt-PT', 'Português (Portugal)'),
    'pt-BR': ('pt-BR', 'Português (Brasil)'),
    'fr-FR': ('fr', 'Français (France)'),
    'de-DE': ('de', 'Deutsch'),
    'it': ('it', 'Italiano'),
    'tr': ('tr', 'Türkçe'),
    'hi': ('hi', 'हिन्दी'),
    'pl': ('pl', 'Polski'),
    'nl-NL': ('nl', 'Nederlands'),
    'sv': ('sv', 'Svenska'),
    'el': ('el', 'Ελληνικά'),
    'ar-SA': ('ar', 'العربية'),
    'da': ('da', 'Dansk'),
    'id': ('id', 'Bahasa Indonesia'),
    'he': ('he', 'עברית'),
    'ro': ('ro', 'Română'),
    'no': ('nb', 'Norsk bokmål'),
    'fi': ('fi', 'Suomi'),
    'sk': ('sk', 'Slovenčina'),
    'uk': ('uk', 'Українська'),
    'cs': ('cs', 'Čeština'),
    'vi': ('vi', 'Tiếng Việt'),
    'ru': ('ru', 'Русский'),
    'th': ('th', 'ไทย'),
    'ms': ('ms', 'Bahasa Melayu'),
    'ko': ('ko', '한국어'),
    'zh-Hant': ('zh-Hant', '繁體中文'),
    'zh-Hans': ('zh-Hans', '简体中文'),
    'ja': ('ja', '日本語'),
    'fr-CA': ('fr-CA', 'Français (Canada)'),
}
# These languages have native app captures but no separate App Store listing.
WEBSITE_ONLY_LOCALES = {'fil': ('fil', 'Filipino'), 'kk': ('kk', 'Қазақша')}
CAPTURE_LOCALES = {**STORE_LOCALES, **WEBSITE_ONLY_LOCALES}
LANGUAGES = {path: label for path, label in CAPTURE_LOCALES.values()}
RTL_LANGUAGES = {'ar', 'he'}

CAPTURE_FALLBACKS = {}
