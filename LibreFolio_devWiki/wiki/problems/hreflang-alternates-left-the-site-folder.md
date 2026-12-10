---
title: "The hreflang alternates of the docs pages pointed outside the site's folder"
category: problem
status: resolved
date: 2026-11-24
tags: [docs, mkdocs, seo, hreflang, i18n, hooks, release-1.4, project-84]
related:
  - decisions/docs-site-html-one-menu-per-language
  - concepts/mkdocs-suffix-i18n
---

# Problem: hreflang alternates lost `/LibreFolio/`

## Symptom

In the `<head>` of the published pages, the `<link rel="alternate" hreflang="…">` addresses of the other languages
lacked the site's folder: `https://librefolio.github.io/it/user/…` instead of
`https://librefolio.github.io/LibreFolio/it/user/…`. The English alternate of a page pointed to the home. Found on
24/11/2026 while building the English-only developer manual ([[decisions/docs-site-html-one-menu-per-language]]):
2 999 alternates of the built site were outside it.

## Root Cause

`hooks/absolute_hreflang.py` makes the alternates absolute, because search engines want absolute hreflang URLs. It
resolved each one with `urljoin(site_url, href)`. But the i18n plugin and MkDocs' `url` filter write those `href`
**relative to the page that holds them** (`../it/user/` on `user/`). Joined to the site's root instead of the page,
the `..` climbed out of `/LibreFolio/`.

## Solution

Resolve each relative alternate from the **page's own address**, `urljoin(site_url + page.url, href)`, so the site's
path is kept; absolute ones are left as they are. After the fix every alternate of the built site (4 158, the 404
page excluded) sits under `/LibreFolio/`. Commit `b28622149`.

## Prevention

`test_docs_absolute_hreflang.py` checks the rule on unit cases and on the built site. It must run on a site built
**after** the fix: a `site/` built before it is red by construction.

## Source files

| Role | Path |
|------|------|
| The hook | `mkdocs_src/hooks/absolute_hreflang.py` |
| Test | `backend/test_scripts/test_utilities/test_docs_absolute_hreflang.py` |
