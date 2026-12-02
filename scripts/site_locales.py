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
}
LANGUAGES = {path: label for path, label in STORE_LOCALES.values()}

# Polish store and website text are localized. The released app still falls
# back to English for Polish users, so show its actual English interface.
CAPTURE_FALLBACKS = {'pl': 'en-US'}
