---
title: "Emoji: one self-hosted Noto file with only the emoji the app and the guide write ('LF Emoji'), the guide on the app's faces"
category: decision
status: resolved
date: 2026-12-09
tags: [frontend, docs, mkdocs, emoji, fonts, windows, unicode-range, privacy, release-1.4, project-88]
related:
  - problems/flag-emoji-windows
  - problems/echarts-canvas-mismeasures-emoji-labels
  - decisions/docs-site-html-one-menu-per-language
  - sources/project88-docs-style-site-weight-2026-12
---

# Decision: 'LF Emoji', a subset of the emoji we use

## Context

Since 29/09/2026 the app draws flags with `'LF Flags'`, a face that only covers the regional indicators
([[problems/flag-emoji-windows]]). Two gaps remained on 09/12/2026:

- **The guide** loaded the whole Noto emoji stylesheet from Google Fonts and had no flags face: on Windows its flags
  printed two letters, and the guide asked a third party for a font.
- **Every other emoji** came from the system, in the app and the guide: Segoe UI Emoji on Windows, Noto on Linux and
  Android, Apple's on Apple devices. On a machine without an emoji font, the guide's heading emoji were empty boxes.

## Options considered

| Option | First-visit weight | Why not / why |
|---|---|---|
| A. Google's ten Noto subsets, range cleaned | 0–1.3 MB | See the trap below; ×2 copies in the image |
| **B. One Noto subset with only the emoji the sources write** | ~300 KB, one file | Chosen |
| C. Twemoji font | similar | CC-BY 4.0 attribution; mixes Twemoji with the Noto flags |
| D. Guide only: emoji turned into local SVGs at build | ~1–3 KB per emoji | App and guide would differ |
| E. Nothing | 0 | Windows keeps Segoe in both |

**The trap of Google's subsets, measured in Chromium.** `U+FE0F` (the variation selector after ⚠ ℹ ✔ ❤ ⚙) is in the
`unicode-range` of nine of the ten subsets, and the browser downloads every subset whose range matches: one `⚠️` cost
**eight files, ~1.3 MB**. Subset 2 also holds the digits, `#`, `*`, ©, ®, ™, and subset 9 the arrows: with the face at
the head of the stack, `Price 123 # *` took its digits from the emoji font and `A ↔ B` became an emoji.

## Decision

Option B, approved by the developer on 09/12/2026 («seguiamo la scelta b consigliata per le emoji»).

- **A second face, `'LF Emoji'`, right after `'LF Flags'`** in every stack of the app (`app.css`, `offline.html`) and of
  the guide. Sources: `local()` Apple and Noto first (Safari cannot read COLRv1, and Apple devices keep their own
  emoji), then the self-hosted file.
- **The `unicode-range` is the rule.** It leaves out everything that is text: digits, `#`, `*`, ©, ®, ™, ‼, ⁉, the
  arrows (U+2190–21FF, U+27A1, U+2934–2935, U+2B05–2B07), the geometric shapes (U+25A0–25FF) and the regional
  indicators (those are `'LF Flags'`). It keeps U+200D and U+FE0F, which sequences need. With one file there is no
  cascade.
- **The emoji list is generated, not a gate.** `scripts/update_js_cache.py` scans the frontend sources, `offline.html`,
  the backend (plugin texts), the guide's pages, menu and overrides, and the changelogs; it keeps the code points that
  fall inside the face's `unicode-range`, read from `lf-flags.css`, the one definition. The fingerprint is the source
  hash + the recipe + the set: unchanged means no network. A new emoji enters at the next server start, front build,
  Docker build or guide build.
- **Source pinned by sha256**: `Noto-COLRv1-noflags.ttf` of `googlefonts/noto-emoji` tag `v2.051` (OFL 1.1), cut with
  fontTools. **Output WOFF, not WOFF2**: writing WOFF2 needs the Python `brotli` module, not in the lock, and adding it
  meant relocking the Pipfile shared by every lane. Cost: ~308 KB instead of ~222 KB; switching later is the font's
  `flavor` and the extension.
- **The guide uses the app's faces.** `mkdocs_src/hooks/lf_flags_font.py` copies both fonts byte for byte into the docs
  tree and writes `stylesheets/lf-flags.css` from the app's file, changing only each `url()` to a relative one (the site
  is served under `/`, `/mkdocs/` and `/LibreFolio/`). `static/extra.css` puts both faces at the head of Material's text
  and code stacks. The Google Fonts `@import` is gone. A missing or broken font **stops the build**, even without
  `--strict`: a warning would ship a site whose flags are two letters on Windows.

## Consequences

- The built file: ~308 KB, 306 emoji at delivery. One download on the first page with an emoji, then the browser
  cache; +~308 KB in the app and in the guide inside the Docker image.
- An emoji inside the range but not in the file (one a user typed) falls through to the next font: the system's emoji.
- The only «text» emoji the sources wrote without FE0F, ✔, is now coloured everywhere.
- ECharts canvases keep `'LF Flags'` only: adding `'LF Emoji'` would load ~300 KB on every page with a chart.
- The CLAUDE.md rule «Flag and emoji fonts» now covers both faces: never name an emoji font in a `font-family`, never put
  a digit, `#`, `*`, ©®™ or an arrow in an emoji face's range.
- Still third-party in the guide (not touched): Twemoji shortcode images from jsDelivr. Material's Roboto from Google
  Fonts, on this list too, went away in 1.5 (`font: false`, `abc000bb6`).

## Links

- Commits: `64c8d4c1a` (guide flags on the app's face), `5aa856a33` (flag font fetched for builds, language flags),
  `5d1e3264d` (`'LF Emoji'` in the stacks), `c48efb3ce` (the emoji subset).

## Source files

| Role | Path |
|------|------|
| Both faces and their ranges | `frontend/static/lf-flags.css` |
| App stacks | `frontend/src/app.css` |
| Subset build, scan, pin | `scripts/update_js_cache.py` |
| Guide copies the faces | `mkdocs_src/hooks/lf_flags_font.py` |
| Guide stacks | `mkdocs_src/docs/static/extra.css` |
| Gate | `frontend/src/flagFont.gate.test.ts` |
| Tests | `backend/test_scripts/test_utilities/test_docs_flags_font.py`, `backend/test_scripts/test_utilities/test_update_js_cache.py` |
| CDP check | `frontend/e2e/fx/fx-flag-font.spec.ts` |
| Developer page | `mkdocs_src/docs/developer/frontend/styling.md` |
