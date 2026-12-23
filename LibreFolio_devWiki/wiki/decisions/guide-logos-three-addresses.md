---
title: "The guide's logos have three addresses: our copy, the public guide's copy, the site"
category: decision
status: resolved
date: 2026-12-22
tags: [docs, mkdocs, privacy, logos, hooks, offline, release-1.5]
related:
  - decisions/icons-served-by-the-instance
  - decisions/gallery-webp-with-png-fallback
  - concepts/mkdocs-suffix-i18n
  - decisions/docs-stay-on-material-not-zensical
  - sources/release-1-5-privacy
---

# Decision: whoever reads the guide contacts nobody else for a logo

## Context

The guide's pages on brokers and data sources linked each logo at the site that owns it. Reading the guide, also the
copy inside one's own instance, told those sites about the reader; offline, the logos were missing.

## Decision

- `./dev.py mkdocs logos` downloads the logos the pages name into the repository, with an index, `logos.json`. A site
  that refuses the download is listed as refused and is **never worked around**.
- The Markdown stays as it is. A build hook changes the **built HTML**: each image gets three addresses in order, the
  local copy, the copy on the public guide, the real site. A small script moves to the next one when an image fails.
  Changing the sources instead would have marked every translated page as out of date.
- A copy no page uses any more is not deleted by the command: guides already published still ask for it.
- The same round removed the other outside requests: web fonts off, emoji written as characters instead of images from
  a CDN, one badge image downloaded when the site is built.

**Rejected:** copies outside Git, downloaded at each build (the first proposal: no other company's logo in the
repository, but a build without network loses them); no logos at all; the instance's own icon route (the public guide
has no instance behind it).

## Consequences

- The logos of other companies are in the repository here, while for the app's icons that was refused
  ([[decisions/icons-served-by-the-instance]]): the guide is a static site and has nobody to fetch them later.
- `./dev.py mkdocs logos --check` says when a page names a logo without a copy.

## Source files

| Role | Path |
|------|------|
| Command | `scripts/guide_logos.py` |
| Build hook | `mkdocs_src/hooks/guide_logos.py` |
| Next address when an image fails | `mkdocs_src/docs/javascripts/logo-fallback.js` |
| Copies and index | `mkdocs_src/docs/static/logos/logos.json` |
| What the project says about privacy | `mkdocs_src/docs/community/privacy.en.md` |
| Test | `backend/test_scripts/test_utilities/test_guide_logos.py` |
