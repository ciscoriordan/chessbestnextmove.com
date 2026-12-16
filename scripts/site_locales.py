"""Website languages and their source App Store localizations."""

STORE_LOCALES = {
    'en-US': ('en', 'English'),
    'es-ES': ('es', 'Español (España)'),
    'es-MX': ('es-MX', 'Español (Latinoamérica)'),
    'pt-BR': ('pt-BR', 'Português (Brasil)'),
    'fr-FR': ('fr', 'Français'),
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
}
LANGUAGES = {path: label for path, label in STORE_LOCALES.values()}

CAPTURE_FALLBACKS = {}
