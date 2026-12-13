---
title: "Splitting a guide page without breaking its addresses"
category: concept
date: 2026-12-10
tags: [docs, mkdocs, anchors, links, i18n, split, release-1.4, project-88]
related:
  - decisions/docs-style-photo-of-today-short-pages
  - decisions/docs-anchors-from-the-render
  - concepts/mkdocs-suffix-i18n
  - sources/project88-docs-style-site-weight-2026-12
---

# Concept: a split keeps every address

## Definition

When a guide page is split into sub-pages, every address that pointed into it keeps working: the page's URL, its
anchors, the links of the app and of other pages, bookmarks outside the site. MkDocs has no redirect for an anchor, so
each kind of address has its own mechanism.

## The mechanisms

| Address | How it survives |
|---|---|
| The page itself | `foo.md` becomes `foo/index.md` (`git mv`): MkDocs gives both the same URL, `…/foo/`. No redirect is needed |
| An anchor that moved to a sub-page | A **two-line stub section** stays in the index with the same anchor and links the sub-page (`#holdings`, `#relink-events`, `#bulk-workspace`, `#importing-a-distribution-csv`…) |
| An anchor of an admin page split in 1.3 | `MOVED_ANCHORS` in `mkdocs_src/docs/javascripts/moved-anchors.js`: on load, an old `page#anchor` goes to the page that holds it now; `test_docs_admin_references.py` checks that every old anchor is still on its page or listed |
| Links inside the guide | Rewritten in the same lot, in all four languages, often by a relink script; then `mkdocs build --strict` and `check-links` |
| A copy of the developer manual in it/fr/es | A redirect page per old address, written by a build hook (see [[decisions/docs-site-html-one-menu-per-language]]) |

Before moving a page or an anchor, find who cites it: other guide pages, `.claude/` and `.github/` (skills cite
developer pages), the frontend and backend (help links), and the devWiki. An anchor cited by code or by `.claude/` is
kept identical whenever possible.

## The trap: an English-only page read in another language

A page that exists only in English is served in IT, FR and ES as a fallback copy. If it links an anchor of a page that
**is** translated, and that anchor is an auto-slug of a heading, the slug differs per language: in the Spanish build the
English fallback links `#routing`, but the Spanish heading «Rutas» slugs to `#rutas`. The strict build fails only in
the translated build.

Met on 09/12/2026: the English-only Rebalancer page linked five auto-slug anchors of the newly split PAC sub-pages. The
fix is an **explicit anchor** on the heading, the same in the four languages (`{: #routing }`, `{: #review }`…). The
older rule of [[decisions/docs-anchors-from-the-render]] (English-only pages link translated pages without anchors) is
the other way out.

## Where it applies

- The user and admin splits of 1.4 (PAC allocator, positions, asset create/edit, transactions, Danske Bank, Crédit
  Agricole): `git mv` to a folder `index`, stubs for moved anchors, links rewritten in four languages, nav and
  `nav_translations` in `mkdocs_src/mkdocs.yml`.
- The developer manual rewrite: `foo.md` → `foo/index.md` everywhere, so the ~400 devWiki references to page paths
  still resolve to the same URL (the file path changes, the URL does not).

## Source files

| Role | Path |
|------|------|
| The split rule (rule 3) | `.claude/skills/docs-style/SKILL.md` |
| Moved-anchor redirects (admin) | `mkdocs_src/docs/javascripts/moved-anchors.js` |
| Its check | `backend/test_scripts/test_utilities/test_docs_admin_references.py` |
| Menu and its translations | `mkdocs_src/mkdocs.yml` |
| Split notes | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/88_docsStyle/pagine-da-rivedere-20261209.md` |
