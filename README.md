# chessbestmove.app

Static website for Chess Best Next Move, the iPhone, iPad, and Apple Watch app by Motomatic LLC that analyzes chess positions from screenshots with Stockfish 19. GitHub Pages hosts the site at the domain in `CNAME`.

The site is plain HTML, one stylesheet, and small scripts. Localized HTML is generated before publishing. The site has no cookies or analytics. It serves its own fonts, images, and scripts. `menu.js` handles the mobile navigation and language picker. On Home, `gallery.js` opens the full-size iPhone, iPad, and Apple Watch screenshots in a native dialog. Escape, the close button, or a click outside the image closes it and returns focus to the selected screenshot. The links also open the original image when JavaScript is unavailable.

## Layout

```
.
├── index.html            # landing page: the wordmark, introduction, screenshots and details
├── support.html          # questions and answers, fair-play note, contact
├── privacy.html          # privacy policy
├── android/privacy.html  # privacy policy for the English Android app
├── terms.html            # Terms of Use (End User License Agreement), GPLv3-compatible
├── source.html           # GPLv3 notice, source downloads, Stockfish, network and font credits
├── samples.html          # sample screenshots to try the app on
├── 404.html              # served by GitHub Pages for any missing address
├── site.css              # the only stylesheet (fonts, color tokens, layout)
├── menu.js               # narrow-screen navigation and language-picker dismissal
├── _config.yml           # excludes notes, tools, and translation inputs from publishing
├── localization/         # English sources, immutable drafts, reviewed translations
├── {es,es-MX,pt-BR,fr,de,it,tr,hi,pl,nl,sv,el,ar}/ # generated translated pages
├── fonts/
│   ├── GFSDidot-Regular.woff2    # the headings; compressed only, otherwise unchanged
│   ├── GFSDidot-OFL.txt          # its SIL Open Font License text, linked from source.html
│   ├── NotoSansSymbols2-OFL.txt  # license for the app’s chess piece typeface
│   └── OleoScript-OFL.txt        # license for the app’s wordmark typeface
├── samples/              # the screenshots samples.html offers
├── images/
│   ├── wordmark.svg              # English outlined wordmark copied from the app
│   ├── wordmarks/                # localized App Store outlines and title manifest
│   ├── app-icon-1024.png         # the app icon exported from Icon Composer: a source file, not built here
│   ├── icon-96.png               # small app-icon export
│   ├── icon-384.png              # large app-icon export
│   ├── apple-touch-icon-180.png  # what iOS and iPadOS use for a web clip, cut from that export
│   ├── favicon.svg               # the favicon, drawn for small sizes rather than resized
│   ├── favicon-{16,32,48}.png    # the same drawing, for browsers that do not take an SVG favicon
│   └── screens/<language>/       # localized App Store screenshots, shrunk for the web
│       ├── <screen>-thumb.webp   # 560 px wide, what the home page loads
│       └── <screen>.webp         # 1500 px on the long edge, what opens when one is clicked
└── scripts/
    ├── import_assets.py       # cuts the three icon images, and imports the site's typeface
    ├── import_screenshots.py  # writes images/screens/ from the captured App Store screenshots
    └── draw_favicon.py        # draws images/favicon.svg and its PNG fallbacks
```

## Design

The page is dark and the screenshots are the content. A gradient runs from slate through deep navy to black, and the App Store screenshots, which are light, sit on it as the main thing the home page has to show. This is the house style of dualdegree.app, the other site by the same developer; the visual language was taken from it, not its toolchain, the stylesheet remains written by hand.

Home pairs the app icon with the outlined wordmark in one title row. The icon uses the existing 384 px export and scales from 52 to 96 px. Other pages show a smaller wordmark in the link back home. Each App Store locale uses its matching title in the wordmark, alternative text, page title, sharing metadata, and page copy. The Filipino and Kazakh sites use the English App Store wordmark and localized page copy. The English outline comes from the public app source. The translated outlines come from the localized App Store header artwork. CSS displays the black outlines in white, and the page generator includes each SVG checksum in its URL.

Other headings are set in GFS Didot, an editorial serif published by the Greek Font Society under the SIL Open Font License. It ships in one weight, so nothing on the site asks a browser for a bold or an italic copy of it, which the browser would fake; size carries the hierarchy instead. Running text is set in the reader's own system typeface, which on an iPhone, an iPad and a Mac is SF Pro, the face the app itself uses, so the text of the page and the text inside the screenshots are the same shapes. A monospace is used in one place only, for chess notation and file names (`.mono` and `code`), and it too is the system one, SF Mono on Apple devices. No monospace is downloaded.

Everything else follows from that: hairline rules instead of cards, and one cobalt accent, the color of the best-move arrow, kept for keyboard focus and for selection. The color tokens at the top of `site.css` carry the whole palette, with Increase Contrast variants that apply when the browser reports `prefers-contrast: more`.

GFS Didot is served from `fonts/` in this repository. It is deliberately not loaded from Google Fonts or any other content delivery network: this is the site of an app whose point is that pictures never leave the device, `privacy.html` says the site "loads nothing from other sites", and a font served from someone else's machine would send that machine the address of every visitor. `scripts/import_assets.py` compresses the released font to WOFF2 and changes nothing else, because "GFS Didot" is a Reserved Font Name and a changed copy may not carry it; the whole font is 55 kB, smaller than a subset of most text faces, so there is nothing to gain by cutting it down.

## Headings and links

English headings on this site are in title case: capitalize the principal words, and leave articles, coordinating conjunctions and prepositions lowercase unless one of them is the first or the last word of the heading ("Which Devices Does the App Run On?", "Choose from Photos, Paste and Drag and Drop"). Questions follow the same rule as any other heading. Three things stay as they are. The app’s own wording is the app’s and not ours, whether the heading quotes it ("The App Says “No board found”") or the heading is the name of a control the section describes ("Use latest screenshot", which is what that button reads); title-casing either one would make the page disagree with the app and with its own running text. Names that carry their own capitalization, such as VoiceOver, iCloud Keychain, App Store, Ask to Buy, Stockfish and the purchase names, keep it. A reference to a numbered section of GPLv3 keeps the lowercase "section" that the pages use everywhere else ("Additional Term under GPLv3 section 7"). Running text, page introductions and the small uppercase labels stay in sentence case. The inline “Fair Play” callout label uses title case, matching the Support heading. Where a link names a heading or a page, the two are written the same way: the header and footer lists say Privacy Policy, Terms of Use and Source Code, and each table of contents repeats its headings word for word.

Page links stay within the selected language. Shared assets use relative links, while the 404 page uses absolute paths for missing URLs at any depth. Canonical URLs, sharing metadata and the sitemap use the custom domain.

## Updating

The home page uses localized download buttons styled after the [Dual Degree site](https://dualdegree.app/).
The labels are HTML, so they are visible and also provide the accessible link names. The Apple
mark comes from the Dual Degree button, and the [Google Play prism](https://commons.wikimedia.org/wiki/File:Google_Play_2022_icon.svg)
shares its local SVG directory. Both buttons use the same CSS light sweep and respect reduced motion.
Generated stylesheet links include the CSS content hash so published layout changes cannot
reuse a previous stylesheet from the browser cache.

1. Edit English HTML in `localization/en/`, then run `python3 scripts/localization/website.py extract`. Review translations in `localization/reviewed/<language>.json` and run `python3 scripts/localization/website.py build`. Root HTML and language folders are generated; do not edit them directly. Update repeated navigation and footer markup in all seven English source pages. The builder generates language menus, canonical links, alternate-language links, and the sitemap. It validates every translation before replacing any output.
2. The header menu. Below 560 px the four header links collapse behind a Menu button. The links themselves are ordinary markup: `menu.js` puts the class `js-menu` on `<html>` as its first statement, and only then does `site.css` hide the row of links and show the button, so with JavaScript turned off, or if the file never arrives, the header keeps the four links it has always had. Keep it that way, and load `menu.js` from `<head>` without `defer` so the class is set before the first paint. The button carries `aria-expanded` and `aria-controls="site-menu"`, which is the `<ul>` of links, so a new header link is only a new `<li>` in that list.
3. The screenshots on the home page. After reviewing a new Koubou release set, run `python3 scripts/import_screenshots.py RELEASE_DIRECTORY --source-tag vVERSION`. The release directory contains the `koubou-preview` and `koubou-raw` folders. The review manifest defaults to `screenshot-review/manifest.json`. Use `--review-dir` for a versioned review folder. The importer selects the website locales from `scripts/site_locales.py`, including explicit capture fallbacks. It checks the rendered and raw-capture hashes and app source, then uses the native iPhone and iPad captures to write a 560 px thumbnail and a full-size copy with a 1500 px long edge into `images/screens/<language>/`, both as WebP. It validates and stages every source before replacing the old assets. `images/screens/manifest.json` records the source tag, presentation, capture locale, capture times, and hashes. The committed images are build products, never edited by hand.

   WebP rather than PNG keeps board labels and interface text clear at a smaller download size. Every browser that can run these pages has read WebP since 2020, and GitHub Pages picks the media type from the file name, so there is no fallback copy and no `<picture>` element to keep in step.

   Five bare iPhone captures make the grid, two across on a phone and three from 40rem. They follow the reviewed App Store order: Result, Mate, Readout, Home, and Settings. Two bare iPad captures follow in their own "iPad" section to show the result and forced-mate layouts. Neither set has App Store captions or device framing. Retired Check and editor slides are omitted. Every language uses its matching localized images and full-size links. Generated screenshot URLs include a content hash so a new capture cannot reuse old cached image bytes.

   The iPhone and iPad captures have no marketing captions. Their `alt` text describes the visible app screen. Keep these descriptions aligned when the screenshots change.
   To refresh only the iPhone Home image, run the app’s validated Home-only StoreScreens capture for every app locale and then run `python3 scripts/import_screenshots.py CAPTURE_DIRECTORY --home-only --source-tag vVERSION`. Each refreshed image records its own source tag and checksum.

   For a release that adds or updates specific languages, give both screenshot importers
   `--locales` with the App Store locale codes. For example, use `--locales pl nl-NL` to
   refresh Polish and Dutch while preserving the other captures and their provenance.
   Use `--locales fil` for the separate Filipino capture. For a build tag, keep the
   matching `src-pinned` export in the capture directory until the import finishes.
   Each importer updates the shared source in its manifest once all locales match the
   same published build. For a mixed set, check the source on each image.

   Clicking a picture opens the full-size copy. That is a plain link, not a script, so it works with JavaScript turned off.
4. When the app icon changes, export it from Icon Composer at 1024 px, replace `images/app-icon-1024.png` with that export, and run `python3 scripts/import_assets.py <path to the app's source checkout>`. It needs fontTools with brotli and Pillow (`python3 -m pip install fonttools brotli pillow`). The export is a source file: the app icon is an Icon Composer document holding two flat SVG layers, and the glass highlight, the drop shadow, the edge lighting and the rounded mask are Icon Composer's work, not the layers', so nothing here can regenerate it. The script creates small and large app-icon exports and the Apple touch icon from it, and copies the app’s outlined wordmark plus the Noto Sans Symbols 2 and Oleo Script license texts, which `source.html` links.

5. When a localized App Store title or wordmark changes, run `python3 scripts/import_wordmarks.py APP_INFO_JSON HEADER_DIRECTORY [HEADER_DIRECTORY ...] --release VERSION`. Use the App Store Connect app-info localization response and each directory containing the corresponding locale-specific header artwork. The importer validates the titles, records the dimensions and checksums, and copies the reviewed outlines. Rebuild the website after importing.

   GFS Didot is the site's own face, not the app's, and is rebuilt only when a second argument names a folder holding `GFSDidot-Regular.ttf` and its `OFL.txt`; the released files are published at `ofl/gfsdidot/` in the `google/fonts` repository. The script then checks table by table and glyph by glyph that the WOFF2 file holds the same font data as the TrueType file, because "GFS Didot" is a Reserved Font Name and the font must not be subset or renamed.
5. The favicon is a separate drawing, not a resized app icon: at 16 px a resized app icon loses its arrowhead and its board. Change the constants at the top of `scripts/draw_favicon.py` and run it. It writes `images/favicon.svg` and the PNG fallbacks beside it, and it needs only Pillow. Render the result at 16 px and look at the pixels before committing; the script's comments say which parts of the drawing exist for that size.
6. Preview locally with `python3 -m http.server 8000` from the repository folder and open http://localhost:8000/.
7. Commit and push. GitHub Pages publishes the `main` branch.

Keep these rules when editing text:

- Use direct instructions and everyday words. Explain setup in the order someone would do it;
  the Watch setup answer uses a numbered HTML list, followed by separate retry and settings
  notes. Match button names to the app's localized interface. Keep version requirements,
  purchase rules, privacy statements, and license terms precise when shortening copy.
- The app is presented as a tool for analyzing positions, reviewing games and puzzles, never as help in a game being played. Keep the Fair Play guidance on the support page.
- Never name or show another chess site, its logo, board or piece art. Diagrams are drawn with the Noto Sans Symbols 2 pieces, never taken from screenshots.
- Follow the app's copy rules for positioning: never "your game", "in your chess app", "from a chess app", "without switching apps" or "the best move on your board". Say what to screenshot, not where the user is playing.
- Pricing and purchase guidance list Free, Pro Weekly, Pro Yearly, and Pro Lifetime. The table shows the number of analyses and payment type. Keep the analysis-count cells concise: “3” for Free and “Unlimited” for Pro; the column heading already names analyses. Do not promote individual-analysis packs; Privacy retains generic disclosures of stored purchase data.
- Do not hard-code prices. The App Store shows them in each user's currency.
- Every statement in `privacy.html` describes verified app behavior. When the app changes how it handles data (for example new stored values, network use or a price experiment that stores something), update the policy and its "Last updated" date. Update the effective date in `terms.html` when the terms change.

To test new localizations before the matching source archive is published, pass
`--preview-source PATH` to the phone/tablet and Watch importers with the clean, tagged
source candidate checked out at that path. Use `python3 scripts/localization/check.py --preview`
for a local preview. The ordinary check rejects unpublished sources. Before deployment,
publish the source archive and rerun the same imports without `--preview-source`.

## Apple Watch

The home page, Support, Privacy Policy and Source Code pages describe the Watch companion
included from version 1.0.25. They cover the paired iPhone and watchOS 26 requirements,
Full Access to Photos, the fixed three-second phone search,
existing Pro/analysis access, launch-only complications and local cropped-result transfer.
The Watch requests work from iPhone; it does not continuously monitor screenshots. The version
1.0.27 instructions remove the image-age cutoff, explain latest-image retries and document the
locally synchronized Move Format preference. Earlier Watch builds used a 30-second image window.
Starting with version 1.0.51, the Watch button reads **Analyze Latest** in English. The home and
Support instructions use each Watch language's button label.

Use `python3 scripts/import_watch_screenshots.py CAPTURE_FOLDER --source-tag vVERSION`
to import all website locales from verified native 416 × 496 Watch captures. It requires passed
app-readiness UI test evidence and validates the input checksums. Koubou composes each unchanged
native screen inside its Apple Watch case, using the source-controlled
`scripts/koubou-watch.yml` layout and a verified installed frame asset. The source-controlled
`scripts/watch-case-mask.svg` removes the band, then the importer crops the extra vertical space.
The 560 × 600 WebP derivatives preserve transparency around the case; the central display pixels
and opacity are checked before encoding. The source tag, app source, capture time, frame identity and image hashes
are recorded in `images/watch/manifest.json`, along with the mask hash and crop bounds.
Install Koubou, its frames, and CairoSVG with its Cairo shared library before importing.
Install the Python dependency with `python3 -m pip install CairoSVG`.
English source images can declare `data-localized-src="images/watch/{locale}.webp"`;
the page generator chooses the matching language and removes that build-only attribute.
Edit Watch copy in the English templates and reviewed translation records, then regenerate.

## Automatic screenshot analysis

The privacy policy describes the device-only, 500-position History and Watch playback data
with a version 1.0.26 qualifier. History stores results and image fingerprints, never original
screenshots, and is excluded from device backups. Keep this qualifier until the release ships.

The privacy policy and Support describe the automatic screenshot option introduced in 1.0.15,
including its default, Photos access, local recognition, duplicate tracking, and the explicit
Analyze tap for finite credits. The version qualifier keeps these instructions clear while
App Review is pending. Earlier versions continue using the manual screenshot button.

## Purchase measurement

From version 1.0.46, App Store installs of the app send Motomatic LLC's own analytics server
(Cloudflare Workers with a D1 database) a random identifier kept in the Keychain, Apple's signed
app transaction and in-app purchase records, and Apple Ads attribution. TestFlight, App Review,
simulator and Xcode builds send nothing. The privacy policy describes this in its Purchase
Measurement section (`privacy.html#measurement`), including what the server keeps, the
24-month retention and the up to 30 days deleted records can remain in the database provider's
recovery history, the IP address used only for rate limiting, Apple's server notifications
(which also cover purchases made in earlier versions), and how to ask for records to be found or
deleted with an order ID or transaction ID. Home, Support, Terms section 15 and the 404 page
summarize it with the same version qualifier. The policy's "Last updated" date and the terms'
effective date are November 21, 2026.

Keep these pages matched to the app's privacy manifest and App Store privacy answers: User ID,
Purchase History and Advertising Data, linked to the user, not used for tracking, used for
analytics only. If the backend starts storing another field, or the retention period changes,
update the policy in the same change. Screenshots, positions and analysis results still never
leave the device; keep saying so.

## Current release and content

The website has 52 languages and regional variants. The App Store has separate
listings for 50 of them. Version 1.0.68 adds Bengali, Gujarati, Kannada,
Malayalam, Marathi, Odia, Punjabi, Tamil, Telugu and Urdu. The corresponding
site paths are `/bn/`, `/gu/`, `/kn/`, `/ml/`, `/mr/`, `/or/`, `/pa/`, `/ta/`,
`/te/` and `/ur/`. Kazakh uses `/kk/` and Filipino uses `/fil/`. Both have
their own app translations and captures. The Kazakh home page identifies the
upcoming translation as a preview and links to a silent overview and narrated
iPhone and iPad videos. Run `python3 scripts/import_preview.py BATCH kk` with the
verified native recordings, Watch results, source revision and three validated
movies. The importer verifies their hashes, builds web copies, and records their
capture revision separately from the public release tags. For the ten new App Store locales, run
`python3 scripts/import_preview.py BATCH LOCALE` once per locale with the
App Store code, such as `bn-BD`. This imports seven native screenshots and
one Watch image. Only app-only previews need local movie files. Keep the
release source archive checks in the regular publishing workflow. Regenerate the pages
with `python3 scripts/localization/website.py build` and validate with
`python3 scripts/localization/check.py`.

The eight sites added for
version 1.0.64 use the matching native iPhone, iPad and Watch captures from
`v1.0.64`. Australian and Canadian English use `/en-AU/` and `/en-CA/`.
European Portuguese uses `/pt-PT/` and Traditional Chinese uses `/zh-Hant/`.
Catalan, Croatian, Hungarian and Slovenian use `/ca/`, `/hr/`, `/hu/` and
`/sl/`. The last path corresponds to the App Store locale `sl-SI`.
The generator adapts spelling for each English region and reads the other
translations from `localization/reviewed/`. Each language has its own home,
support, privacy, terms, source, samples and error pages.

British English uses the native iPhone, iPad and Watch captures from version 1.0.63 at
`/en-GB/`. The website generator applies `scripts/localization/regional_english.py` to
the English source across all seven pages. US English remains at the root.
The remaining 32 website locales use screenshots from version 1.0.62 build 2
(`v1.0.62-build.2`). The 31 App Store locales use their release captures. Filipino
uses a separate native capture from the same build. Canadian French has its own
`/fr-CA/` pages and language flag, separate from France at `/fr/`.

Each gallery has five bare iPhone screenshots, two bare iPad screenshots, and a native Apple Watch
result in a Koubou case without a band. The Watch result shows the chessboard and piece symbol
beside the move. Home shows a saved analysis. In portrait on iPad the move appears
below the larger board. Re-import the reviewed sets when the interface changes, then rebuild the
localized pages so the image URLs carry the new hashes. Keep image descriptions aligned with
the visible interface. The importers verify the exact corresponding-source tag and the local
checker verifies image dimensions, locale, hashes, and consistent app sources.

Spain Spanish uses `/es/`. Latin American Spanish uses `/es-MX/` with the svg-flags
`circle/languages/es-mx.svg` icon and regional app captures. Hindi uses `/hi/`, Polish uses
`/pl/`, Dutch uses `/nl/`, Swedish uses `/sv/`, and Modern Greek uses `/el/`. Arabic uses
`/ar/` with right-to-left layout. Hebrew uses `/he/` with the same direction, Romanian uses
`/ro/`, and Filipino uses `/fil/`. Danish uses `/da/` and Indonesian uses `/id/`. Each
of the three new site paths, `/nb/`, `/fi/`, and `/sk/`, uses the matching App Store title.
The Ukrainian, Czech, and Vietnamese sites use `/uk/`, `/cs/`, and `/vi/` and match their App Store titles.
Every language has localized support, privacy, terms, source, and sample pages. Keep the website
mapping, language picker, badges, and screenshot sources aligned when an App Store locale
is added.

The app is available on the App Store. The October offer ended for new users on October 13, 2026. Version 1.0.17 preserves earned free unlimited access and paid purchases; new users receive three free analyses before optional purchases. Existing stored grants remain valid, and verified production downloads before 2026-10-13T17:43:38Z can recover access on another device. Keep Home, Support and Terms aligned with the app’s signed-download-date rule. The three-second delay belongs only to the Control Center shortcut copy. Siri, the Action button and Back Tap use the shortcut without Wait. Widgets analyze an already-saved screenshot.

## Source downloads

The source page links directly to immutable iOS and Android ZIP files stored as assets of
this website’s `source-downloads` release. GitHub’s automatic site archives contain only
the website. Keep application ZIPs outside the Pages checkout.

After uploading the release ZIPs, run these commands. The input directory contains the
ZIPs and their matching `archives.json`. The importer checks each file, its embedded
version, build and Stockfish patch before extending the manifest and SHA-256 list.

```sh
python3 scripts/source_downloads.py import ARCHIVE_DIRECTORY
python3 scripts/source_downloads.py verify
python3 scripts/localization/website.py build
python3 scripts/localization/check.py
```

The build uses the local manifest to produce ordinary download links for every locale.
Keep the existing anchors and files accessible. A replacement build gets a new archive.
The screenshot importers resolve release identifiers from the same manifest.
For older archives, local builds that do not go to the App Store can use the
`CHESS_BEST_MOVE_SOURCE_TAG_CHECK=0` build setting if a legacy link check fails.

The app’s two bundled font credits are Noto Sans Symbols 2 and Oleo Script Bold; the website uses outlined App Store wordmarks and GFS Didot for headings. All three license texts are in `fonts/`.

## Domain and hosting

GitHub Pages publishes `main` from the repository root at `chessbestnextmove.com`.
Namecheap BasicDNS holds four apex A records:

- `185.199.108.153`
- `185.199.109.153`
- `185.199.110.153`
- `185.199.111.153`

The `www` CNAME points to `ciscoriordan.github.io`. Use `python3 scripts/connect_domain.py` to
preview the DNS change and add `--apply` only after the new hostname is assigned in GitHub Pages.
The script preserves mail settings and unrelated records. GitHub Pages manages TLS and the
new `www` redirect. Verify the certificate and enable Enforce HTTPS.

Keep `chessbestmove.app` attached to the existing HTTPS GitHub Pages site so links in installed
apps continue to work. After verifying the new site, run
`python3 scripts/localization/legacy_redirect.py LEGACY_CHECKOUT` to generate its page redirects.
They preserve the language, path, query, and fragment in a browser. A meta refresh and a plain
link provide fallback navigation. The legacy site keeps its existing DNS and email settings.

The localization builder reads the hostname from `CNAME` and generates canonical URLs, language
alternates, social-sharing URLs, `sitemap.xml`, and `robots.txt`. Relative page and asset links
also work in a local preview. `404.html` uses absolute local links so missing URLs at any depth keep working.

Before pushing, check every internal link and fragment, image dimensions and alt text, and the narrow-screen menu. Open Home and Support at phone and desktop widths. After publishing, verify the main pages over HTTPS and that old support/privacy/terms URLs redirect successfully, since installed app versions still use them.

## Localization and circular flags

English remains at the root. Spanish, Brazilian Portuguese, French, German, Italian, and Turkish
have matching pages under `es/`, `pt-BR/`, `fr/`, `de/`, `it/`, and `tr/`. The language picker keeps
the current page and shows each language's own name. It is a native disclosure, works without
JavaScript, uses 44 px minimum targets, and treats flag images as decorative. English uses the
same U.S.-first English flag as Tonos; Brazilian Portuguese uses Brazil.

Run `python3 -m pip install -r scripts/localization/requirements.txt` before using the generator.
Every translated entry must have a reviewed source record. The builder rejects stale or missing
reviews and any changed HTML tags, identifiers, or link destinations. `--draft` is for local
previews only. The stored DeepL drafts are retained unchanged. Kazakh uses a mix of editorial
translations and Google Translate drafts, with the origin recorded for each entry.
Extracting and building never make translation API requests.

After building, run `python3 scripts/localization/check.py` to check all 294 pages, internal links
and fragments, language navigation, image alternatives, the sitemap, and flag asset hashes.

Circular flags are unmodified svg-flags assets under its MIT license. Regenerate them with
`python3 scripts/import_flags.py <svg-flags-checkout>`. `images/flags/manifest.json` records source
paths, revision, and hashes, and `images/flags/LICENSE.txt` retains the license. The importer rejects
scripts and external resources. The existing GFS Didot font includes all characters needed by
these six translations, including Turkish dotted and dotless I.

The app icon and wordmark share the top title row. Screenshot artwork, alternative text, and
full-size image links all follow the selected language.
