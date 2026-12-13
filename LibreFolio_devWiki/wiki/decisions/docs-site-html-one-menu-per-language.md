---
title: "The documentation site's HTML from 387 MB to 55 MB: no indentation, the developer manual built once, the menu in one file per language"
category: decision
status: resolved
date: 2026-11-24
tags: [docs, mkdocs, material, hooks, docker, performance, i18n, navigation, release-1.4, project-84]
related:
  - decisions/gallery-webp-with-png-fallback
  - decisions/default-avatars-webp-in-image
  - problems/hreflang-alternates-left-the-site-folder
  - concepts/mkdocs-suffix-i18n
  - concepts/docs-page-split-keeps-addresses
  - sources/project88-docs-style-site-weight-2026-12
---

# Decision: the site's HTML, 387 MB → 55 MB

## Context

While measuring images for the Docker image (24/11/2026), the built MkDocs site turned out to hold **387 MB of HTML**
(1 566 pages in four languages), more than the whole WebP gallery. The developer asked whether that was libraries or
something that could be cut «without losing anything». The breakdown, measured with `lxml` on every page:

| Part of a page | Share |
|---|---:|
| The navigation menu (`md-sidebar--primary`) | **83 %** |
| The content (`<article>`) | 8.6 % |
| Header, head, table of contents, scripts | ~8 % |

The libraries (Mermaid, ELK, MathJax, Material's bundle) were 13.5 MB, outside the HTML. Three causes:

1. **Material writes the whole site's menu into every page** (217 KB of a 258 KB page, 393 links), and
   `navigation.expand` opens it all.
2. **`mkdocs-static-i18n` copies every untranslated page into it/fr/es.** The developer manual is English only by
   design: 141 of its 142 pages were identical copies in each language, about a third of the HTML.
3. **A third of every file was indentation** written by Material's Jinja templates.

Served pages were already gzip-compressed by the backend (about 24 KB per page on the wire): the cost was **on disk**,
in the Docker image, the GitHub Pages deploy and the build time.

## Options considered

| Option | Effect | Why not / why |
|---|---|---|
| `navigation.prune` alone | ~−58 % (estimate) | Changes the menu: a closed group becomes a link to its first page and no longer opens in place |
| `prune` + `navigation.instant` | same, menu unchanged | Every site script (gallery loader, language selector, Mermaid, zoom, moved anchors) must re-run on each page change |
| HTML stored only as `.gz` | −350 MB on disk | Needs a serving path in the backend; does nothing for GitHub Pages |
| A menu drawn from scratch by a script | −83 % | The script must rebuild Material's active state (open groups, current item, the TOC inside the menu) by hand: five template conditions to mirror, a drift risk at every Material upgrade |
| `fallback_to_default: false` | removes the copies | Global, not per section: it would also drop the untranslated user pages, and the strict build fails on nav entries without files |

## Decision

Three post-build hooks, in this order (`mkdocs_src/mkdocs.yml`, `hooks:`), all running for `build` and `gh-deploy`,
never for `serve`:

1. **`developer_english_only.py`** (84-E). For each of it/fr/es, a developer page that **no `<name>.<lang>.md`
   translates** is replaced by a ~0.5 KB redirect page (`meta refresh`, `location.replace` keeping query and `#anchor`,
   `noindex`, canonical to the English page). Links in the other pages are rewritten to `/developer/…` directly; the
   copies leave `sitemap.xml` (and `.gz`) and the `hreflang` alternates. The rule is «no translation source», testable,
   not «same text as English»: the day a page is translated it stays a real page. GitHub Pages cannot send a 301, so a
   meta refresh is the standard there. The language selector on an English-only page is disabled with a note in the
   visitor's language («The developer manual is English only») and leaves the stored language untouched.
2. **`shared_nav.py`** + `javascripts/nav-enhance.js` (84-D), a **hybrid**: each page keeps what Material itself draws
   for a **pruned** menu (tabs, the groups of the active branch, every other group as one link), so the active state
   stays Material's, exact by construction. The full tree of each language goes once to
   `javascripts/nav/nav.<lang>.<hash>.js`; a small synchronous script, loaded before Material's bundle, puts back each
   pruned group. The groups put back are all **inactive**, so their markup does not depend on the page. Without
   JavaScript the page still has a menu of real links, which is what a crawler reads.
3. **`minify_html.py`** (84-C): every run of whitespace containing a newline becomes one newline; `<pre>`, `<code>`,
   `<kbd>`, `<textarea>`, `<script>`, `<style>` and the inside of tags are never touched. A stdlib tokenizer, no new
   dependency, idempotent; a test compares the DOM of every built page.

The menu file is named after its content hash, so the backend sends it with
`Cache-Control: public, max-age=31536000, immutable` (`static_site.py`, DW-3): a visitor downloads it once per release.
Every other file under `/mkdocs/` stays `no-cache, must-revalidate`.

## Consequences

| Step | HTML |
|---|---:|
| Material as is | 387 MB |
| after minify | 242 MB |
| after the English-only developer manual | ~171 MB |
| after the shared menu | **~55 MB** (−86 %) |

- An average English page went from 154 KB to 56 KB; the sitemap from 1 564 to 1 138 addresses.
- Proof of the shared menu: a full round trip (prune, then restore with the same algorithm) on 1 138 pages in four
  languages gave 0 differences; a browser fingerprint of the menu and of the page layout was identical on sample pages;
  an E2E spec (desktop and mobile) checks the served page, the `immutable` menu file, the active item and the open branch.
- The hreflang defect was found here and fixed separately: [[problems/hreflang-alternates-left-the-site-folder]].
- **Trap**: the docs tests that read the built site (`docs-absolute-hreflang`, the shared-menu E2E) need a site built
  **after** the hooks; an old `site/` gives a false red.
- Not covered by tests: keyboard navigation of the menu and a real touch drawer.

## Links

- Commits: `d6696c91e` (minify), `32e138330` (English-only developer manual), `b42bc50c1` (shared menu), `d8c842368`
  (one-year cache of the menu file), `b28622149` (hreflang).
- Summary: [[sources/project88-docs-style-site-weight-2026-12]]

## Source files

| Role | Path |
|------|------|
| Hook order | `mkdocs_src/mkdocs.yml` |
| Developer manual once, redirects | `mkdocs_src/hooks/developer_english_only.py` |
| Menu once per language | `mkdocs_src/hooks/shared_nav.py` |
| Script that puts the groups back | `mkdocs_src/docs/javascripts/nav-enhance.js` |
| Indentation removed | `mkdocs_src/hooks/minify_html.py` |
| Language selector note | `mkdocs_src/docs/javascripts/site-lang-selector.js` |
| Cache rule for the menu file | `backend/app/services/platform/static_site.py` |
| Tests | `backend/test_scripts/test_utilities/test_docs_shared_nav.py`, `backend/test_scripts/test_utilities/test_docs_developer_english_only.py`, `backend/test_scripts/test_utilities/test_docs_minify_html.py` |
| E2E | `frontend/e2e/docs/shared-nav.spec.ts` |
| Developer page | `mkdocs_src/docs/developer/docs/translation-pipeline/developer-english-only.md` |
| Analyses | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/84_dockerWebp/analisi-HTML-sito.md`, `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/84_dockerWebp/analisi-menu-condiviso-e-developer.md` |
