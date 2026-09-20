# chessbestmove.app

Static website for Chess Best Move, the iOS and iPadOS app by Motomatic LLC that reads a chess position from a screenshot and shows Stockfish 19's best move. GitHub Pages serves it from this repository (`ciscoriordan/chessbestmove.app`) at https://ciscoriordan.github.io/chessbestmove.app/.

The site is plain HTML, one stylesheet and one small script. It has no build step, no cookies, no analytics, and it requests nothing from other servers. The script, `menu.js`, only collapses the header links behind a Menu button on a narrow screen; every page works without it.

## Layout

```
.
├── index.html            # landing page, with the example diagram
├── support.html          # questions and answers, fair-play note, contact
├── privacy.html          # privacy policy
├── terms.html            # Terms of Use (End User License Agreement), GPLv3-compatible
├── source.html           # GPLv3 notice, source repository, Stockfish, network and font credits
├── samples.html          # sample screenshots to try the app on
├── 404.html              # served by GitHub Pages for any missing address
├── site.css              # the only stylesheet (fonts, color tokens, layout)
├── menu.js               # the header menu on screens under 560 px wide, and nothing else
├── _config.yml           # keeps README.md and scripts/ out of the published site
├── fonts/
│   ├── BricolageGrotesque-Variable-Latin.woff2   # subset to the Latin characters the site uses
│   ├── IBMPlexMono-{Regular,Medium,SemiBold}.woff2   # compressed only, otherwise unchanged
│   ├── NotoSansSymbols2-Chess.woff2              # subset to the chess pieces U+2654 to U+265F
│   └── *-OFL.txt                                 # SIL Open Font License texts, linked from source.html
├── samples/              # the screenshots samples.html offers
├── images/
│   ├── app-icon-1024.png         # the app icon exported from Icon Composer: a source file, not built here
│   ├── icon-96.png               # the mark in the site header, cut from that export
│   ├── apple-touch-icon-180.png  # what iOS and iPadOS use for a web clip, cut from that export
│   ├── favicon.svg               # the favicon, drawn for small sizes rather than resized
│   └── favicon-{16,32,48}.png    # the same drawing, for browsers that do not take an SVG favicon
└── scripts/
    ├── import_assets.py  # cuts the header mark and the Apple touch icon, and imports the app's font
    ├── draw_favicon.py   # draws images/favicon.svg and its PNG fallbacks
    └── draw_diagram.py   # draws the chess diagram in index.html as inline SVG
```

The design follows the app's design document ("blue pencil on a scoresheet"): warm paper and ink colors with a light and a dark palette chosen by `prefers-color-scheme`, hairline rules instead of cards, Bricolage Grotesque for text, IBM Plex Mono for notation and data, and cobalt used only for the best-move arrow, the first move of the engine line and keyboard focus. The color tokens at the top of `site.css` are the app's tokens, including its Increase Contrast variants, which apply when the browser reports `prefers-contrast: more`.

Headings on this site are in title case: capitalize the principal words, and leave articles, coordinating conjunctions and prepositions lowercase unless one of them is the first or the last word of the heading ("Which Devices Does the App Run On?", "Choose from Photos, Paste and Drag and Drop"). Questions follow the same rule as any other heading. Three things stay as they are. The app’s own wording is the app’s and not ours, whether the heading quotes it ("The App Says “No board found”") or the heading is the name of a control the section describes ("Use latest screenshot", which is what that button reads); title-casing either one would make the page disagree with the app and with its own running text. Names that carry their own capitalization, such as VoiceOver, iCloud Keychain, App Store, Ask to Buy, Stockfish and the purchase names, keep it. A reference to a numbered section of GPLv3 keeps the lowercase "section" that the pages use everywhere else ("Additional Term under GPLv3 section 7"). Running text, page introductions and the small uppercase labels stay in sentence case. Where a link names a heading or a page, the two are written the same way: the header and footer lists say Privacy Policy, Terms of Use and Source Code, and each table of contents repeats its headings word for word.

Links between pages are relative, so the site works unchanged under the github.io project path or on a custom domain. The only absolute URLs are the `<link rel="canonical">` tags and links to other sites.

## Updating

1. Edit the HTML directly. The header and footer are repeated in every page, so change all six of `index.html`, `support.html`, `privacy.html`, `terms.html`, `source.html` and `samples.html` when you change them, and `404.html` too. Mark the current page in the header with `aria-current="page"`. The icon links in `<head>`, and the `<script src="menu.js">` tag beside them, are repeated the same way, and `404.html` writes its copy of them from JavaScript rather than in the markup, so a change there has to be made in seven places, the seventh being a set of quoted strings.
2. The header menu. Below 560 px the four header links collapse behind a Menu button. The links themselves are ordinary markup: `menu.js` puts the class `js-menu` on `<html>` as its first statement, and only then does `site.css` hide the row of links and show the button, so with JavaScript turned off, or if the file never arrives, the header keeps the four links it has always had. Keep it that way, and load `menu.js` from `<head>` without `defer` so the class is set before the first paint. The button carries `aria-expanded` and `aria-controls="site-menu"`, which is the `<ul>` of links, so a new header link is only a new `<li>` in that list.
3. To change the example position or its arrow, edit the constants at the top of `scripts/draw_diagram.py` and run it. It rewrites the SVG between `<!-- diagram:start -->` and `<!-- diagram:end -->` in `index.html`. Check a new position with Stockfish first; the readout text under the diagram (move, spoken move, evaluation and line) is plain HTML next to the markers and must be updated to match. The notation there is hidden from screen readers (`aria-hidden`), and the evaluation and the line each carry a spoken form in a `visually-hidden` span, so update those too and keep the move read only once, from the spoken move line.
4. When the app icon changes, export it from Icon Composer at 1024 px, replace `images/app-icon-1024.png` with that export, and run `python3 scripts/import_assets.py <path to the app's source checkout>`. It needs fontTools with brotli and Pillow (`python3 -m pip install fonttools brotli pillow`). The export is a source file: the app icon is an Icon Composer document holding two flat SVG layers, and the glass highlight, the drop shadow, the edge lighting and the rounded mask are Icon Composer's work, not the layers', so nothing here can regenerate it. The script cuts the header mark and the Apple touch icon from it, and imports Noto Sans Symbols 2 from the app. Bricolage Grotesque and IBM Plex Mono are the site's own faces, not the app's, and are rebuilt only when a second argument names a folder holding their released TrueType files; the script then checks that the IBM Plex Mono WOFF2 files contain the same font data as those files, because "Plex" is a Reserved Font Name and those fonts must not be subset or renamed.
5. The favicon is a separate drawing, not a resized app icon: at 16 px a resized app icon loses its arrowhead and its board. Change the constants at the top of `scripts/draw_favicon.py` and run it. It writes `images/favicon.svg` and the PNG fallbacks beside it, and it needs only Pillow. Render the result at 16 px and look at the pixels before committing; the script's comments say which parts of the drawing exist for that size.
6. Preview locally with `python3 -m http.server 8000` from the repository folder and open http://localhost:8000/.
7. Commit and push. GitHub Pages publishes the `main` branch.

Keep these rules when editing text:

- The app is presented as a tool for analyzing positions, reviewing games and puzzles, never as help in a game being played, and the fair-play note ("Most chess sites do not allow engine help in games you are playing.") stays on the home page and the support page.
- Never name or show another chess site, its logo, board or piece art. Diagrams are drawn with the Noto Sans Symbols 2 pieces, never taken from screenshots.
- Follow the app's copy rules for positioning: never "your game", "in your chess app", "from a chess app", "without switching apps", "in seconds" or "the best move on your board". Say what to screenshot, not where the user is playing.
- Use the App Store display names of the purchases: Pro Weekly, Pro Yearly, Pro Lifetime and 15 Analyses. 15 Analyses is offered only when the purchase screen is closed after the free analyses run out, so do not present it as an ordinary option.
- Do not hard-code prices. The App Store shows them in each user's currency.
- Every statement in `privacy.html` describes verified app behavior. When the app changes how it handles data (for example new stored values, network use or a price experiment that stores something), update the policy and its "Last updated" date. Update the effective date in `terms.html` when the terms change.

## Pending before release

- **Developer name, address and telephone number.** Apple's minimum terms for a custom license agreement require all three plus an email address. Section 17 of `terms.html` now carries the full set: Motomatic LLC, 701 Tillery St Ste 12 B109, Austin, TX 78702, United States, +1 650-353-8618, support@motomatic.com. No placeholder remains.
- **Source repository.** `https://github.com/ciscoriordan/chess-best-move` is linked from `terms.html` and `source.html` but does not exist yet. `source.html` promises:
  - One tag per App Store version, named `v` followed by the version number (`CFBundleShortVersionString`, without the build number), for example `v1.0`. Tag every App Store build with that name. Never delete or move a release tag: GPLv3 section 6(d) requires the source to stay available for as long as needed.
  - A documented Stockfish modification.
  - The contents listed under "What the repository contains": the app's Swift code, the Swift packages, `project.yml`, the build scripts, the Core ML model package (`PieceClassifier.mlpackage`) and the compiled model, and the Stockfish network file, but not the program and images used to train the recognition model. If the legal review below says the training program is required, publish the training scripts without the third-party images and update that section of `source.html`.
  - The additional term in section 4 of the terms (no trademark rights to the name or the icon, GPLv3 section 7(e)) should also be stated in that repository, because GPLv3 section 7 asks for a notice in the source files or a pointer to where the additional terms are.
- **App Store description.** GPLv3 section 6(d) needs directions to the source next to the download. Add this line to the App Store description of every version, and keep it in every later version: "Chess Best Move is free software under the GNU General Public License version 3. Source code: https://ciscoriordan.github.io/chessbestmove.app/source.html". `source.html` says that the App Store description links to it.
- **App links and notices.** These are changes to the app, not to this site:
  - The app still points its privacy policy link at a placeholder and its Terms of use link at Apple's standard license agreement, which conflicts with GPLv3. Point them at `https://ciscoriordan.github.io/chessbestmove.app/privacy.html` and `https://ciscoriordan.github.io/chessbestmove.app/terms.html` (or the custom domain), and set the same two URLs, plus the custom license agreement text, in App Store Connect. The app's release placeholder check flags the privacy policy placeholder but not Apple's standard license agreement address, so check the Terms of use link by hand.
  - Point the app's "Source code of the version in this app" link (Settings > About > Chess engine) at the tag of the running version, built from the version number, for example `https://github.com/ciscoriordan/chess-best-move/tree/v<CFBundleShortVersionString>`. It is still a placeholder, and `source.html` says the app links to the source of its own version.
  - The app's Licenses screen (or Chess engine screen) should also show "Chess Best Move, Copyright (C) 2026 Motomatic LLC. Chess Best Move is free software under the GNU General Public License version 3 and comes without any warranty", with a link to the full license text it already bundles (GPLv3 section 5(d), "Appropriate Legal Notices"). Today the app presents GPLv3 only as Stockfish's license, while the site says the whole app is under GPLv3.
- **Support email handling.** `privacy.html` ("This website and email") says support emails are used only to answer the sender, are not shared with anyone apart from the email service that hosts the mailbox, and are deleted on request. Confirm that this matches how the support mailbox is handled, or change the text.
- **Legal review.** The terms reconcile Apple's minimum terms with GPLv3 as described, but they have not been reviewed by a lawyer. The terms name no governing law. Ask specifically:
  - Whether the two-grant structure in section 5 of the terms (the App Store license granted "in addition to" GPLv3) satisfies Apple's wording that the license "must be limited to" a non-transferable license.
  - Whether publishing the piece recognition model as its Core ML model package, without the training program and images, meets GPLv3's definition of source code ("the preferred form of the work for making modifications to it"). Stockfish itself publishes its network as a binary file and only credits the training data. `terms.html` promises the Corresponding Source "as section 1 of GPLv3 defines it" and `source.html` says the source is public "as GPLv3 requires", so the repository has to match the answer.
- **Hosting plan.** Serving GitHub Pages from a private repository needs a paid GitHub plan.

## Adding a custom domain later

1. Create a file named `CNAME` in the repository root containing only the domain, for example `chessbestmove.app`.
2. At the DNS provider, point the domain at GitHub Pages: for an apex domain, `A` records to `185.199.108.153`, `185.199.109.153`, `185.199.110.153` and `185.199.111.153`; for `www`, a `CNAME` record to `ciscoriordan.github.io`. Check GitHub's "Managing a custom domain for your GitHub Pages site" page for the current addresses, including the `AAAA` records.
3. In the repository's Settings > Pages, enter the domain, wait for the certificate, and turn on Enforce HTTPS.
4. Update the canonical URLs, the only absolute URLs to this site in the pages:
   `sed -i '' 's#https://ciscoriordan.github.io/chessbestmove.app/#https://chessbestmove.app/#g' *.html`
5. Update the privacy policy and terms of use URLs in the app and in App Store Connect, and the source code URL in the App Store description. GitHub redirects the old github.io addresses to the custom domain, but the app should use the final ones.

Nothing else needs to change: the relative links work at the new root, and the script in `404.html` uses the first path segment as the site root only on `github.io` addresses and `/` everywhere else.
