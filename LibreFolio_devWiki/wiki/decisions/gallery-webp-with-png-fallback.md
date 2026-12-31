---
title: "Documentation screenshots served and published as WebP, the PNG kept out of the site"
category: decision
status: resolved
date: 2026-11-06
tags: [docs, gallery, mkdocs, docker, release, images, release-1.3]
related:
  - decisions/gallery-is-a-release-gate-with-real-data
  - concepts/ci-release-pipeline
  - problems/release-images-shipped-debug-frontend
---

# Decision: the gallery as WebP, PNG as the fallback

## Context

The full Docker image carries the documentation site with its gallery of screenshots, about 590 MB of PNG in the
documentation layer. The developer asked on 06/11/2026 to bring forward from 1.4 a lighter format. Measured on 40 random
shots: 518 MB of PNG became about 178 MB as WebP at quality 85 (0.19 s per shot), 281 MB lossless; by eye q85 cannot be
told from the PNG.

## Decision

1. **The gallery keeps writing PNG.** Playwright cannot write WebP, and `scripts/visual_review/*` read the PNGs.
2. **Conversion at the end of `dev.py mkdocs gallery`**, with Pillow, in parallel over the CPUs, at **quality 75** (85 until 26/12/2026, see below).
   Only a PNG without a WebP, or newer than its WebP, is converted, so a partial run (`-f`) is quick and the command can
   be run again for nothing. It runs even when the gallery fails, so the nightly goes on with the shots that succeeded.
   A WebP is written under a temporary name and renamed when complete; an unreadable PNG is reported and stops nothing.
3. **`gallery-img-loader.js` asks for `.webp` only** (since 26/12/2026): this site (requested language, then English),
   then the public site the same way. Until then each place also tried the `.png`.
4. **The public site publishes the WebP alone** (since 26/12/2026): `exclude_docs` in `mkdocs.yml` leaves the gallery's
   PNGs out, except the four the `README.md` shows; a test fails when a README image is missing from the exceptions.
   Until then the site kept both files. Accepted price: a light image of 1.2.1 or older reads `.png` from GitHub Pages,
   so its guide shows no screenshots until it is updated.
5. **The full image drops the PNGs** (`find /site/gallery -iname '*.png' -delete` in the `Dockerfile`, now only those
   four), as the light image already drops every image; a release-image contract test pins it.
6. `.gitignore` ignores the WebP copies; the `playwright-screenshots` artefact stays PNG.

## Update of 26/12/2026: quality 75

The developer asked for stronger WebP compression rather than fewer colours in the screenshots. Measured on 24 shots:
26.2 % of the PNG at quality 75, against 33.8 % at 85, so the gallery goes from about 247 MB to about 190 MB. By eye at
2× it looks like the PNG. Not 65: it smears the small flags.

The default avatars stay at 85, now in their own constant (`AVATAR_WEBP_QUALITY` in `scripts/docker/png_to_webp.py`).
A local WebP made at 85 is still newer than its PNG, so it is not redone: delete the `.webp` files for a full
reconversion. CI converts from none.

## Consequences

- The full image is lighter by about three quarters of the gallery's weight.
- The mkdocs instructions now give the gallery image path as `.webp`.
- 1.4 extended the format to the default avatars, converted only inside the Docker image:
  [[decisions/default-avatars-webp-in-image]]. The site's HTML, a larger weight than the gallery, was cut separately:
  [[decisions/docs-site-html-one-menu-per-language]].

## Links

- Sources: `kickoff-w8.md` (lot E8) — a coordinator file kept outside the repository. Summary:
  [[sources/wave8-9-release-1.3-closing-2026-11]]
- Commits: `44e971f45` (conversion), `fcb4c8293` (loader), `87bc0f7c0` (Dockerfile), `cd44580b5` (developer docs).

## Source files

| Role | Path |
|------|------|
| Conversion | `scripts/gallery_webp.py` |
| Gallery command | `dev.py` |
| Loader with fallback chain | `mkdocs_src/docs/javascripts/gallery-img-loader.js` |
| Site without the gallery's PNGs | `mkdocs_src/mkdocs.yml` |
| PNGs the public site still serves | `README.md` |
| Full image drops the PNGs | `Dockerfile` |
| Tests | `backend/test_scripts/test_utilities/test_gallery_webp.py`, `backend/test_scripts/test_utilities/test_release_image_contract.py` |
| Developer docs | `mkdocs_src/docs/developer/docs/release-pipeline/docs-and-gallery.md` |
| mkdocs rules | `.claude/rules/mkdocs.md` |
