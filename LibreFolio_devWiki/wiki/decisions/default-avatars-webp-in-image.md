---
title: "The default avatars ship as WebP in the Docker image; the repository keeps the PNGs"
category: decision
status: resolved
date: 2026-11-24
tags: [docker, images, webp, avatars, uploads, release-1.4, project-84]
related:
  - decisions/gallery-webp-with-png-fallback
  - decisions/docs-site-html-one-menu-per-language
  - decisions/single-docker-image
  - sources/project88-docs-style-site-weight-2026-12
---

# Decision: default avatars as WebP, in the image only

## Context

The gallery was already WebP since 1.3 ([[decisions/gallery-webp-with-png-fallback]]). On 24/11/2026 the developer
asked what else in the image could become WebP, and whether images could be resized with a rule: «the largest box
where it appears, in physical pixels on an 8K screen, ×2 of margin».

The inventory: after the gallery, the **30 default avatars** were the biggest group, 24.7 MB of PNG (688×688
illustrations), 90 % of the images in the light image. They also cost a second time: at first start
`seed_default_avatars()` copies them into each instance's `custom-uploads/`.

## Options considered

- **Resize by the «8K ×2» rule, group by group.** It fires only for the app logos (−0.5 MB) and, for avatars, only in
  boxes the server already serves resized (`?img_preview=WxH`); the full-screen preview forbids shrinking them.
  Resizing avatars on top of WebP would save at most ~1 MB. Dropped: the saving is in the format.
- **Convert icons, logos and broker-guide screenshots.** ~5 MB in all, but their names are read by the manifest,
  `app.html`, the README, emails and 130 Markdown references in four languages. Risk above gain; never convert the
  favicon, apple-touch and manifest icons (platforms want PNG).
- **Convert at first start.** The image would weigh the same.
- **Convert on the host before `docker build`.** CI does not go through `dev.py docker build`, and the PNGs would stay
  in the image unless a stage removed them.

## Decision

**Two Docker stages** (lot 84-A):

- `avatars-webp` copies the avatar folder and converts it with `scripts/docker/png_to_webp.py`, which reuses the
  gallery's converter (`scripts/gallery_webp.py`, temporary name then rename) at the avatars' own quality, 85, and the
  runtime's Pillow; it
  fails loudly when the folder is missing, holds no PNG, or a file cannot be converted.
- `backend-src` is `backend/` with the avatar PNGs deleted. The final stage copies both.

Why two stages: `.dockerignore` applies to the whole build context (the converting stage could not read excluded
PNGs), and a `RUN rm` after a `COPY` in the final stage leaves the bytes in the earlier layer.

**The seed reads `*.webp` as well as `*.png`**; a name with both is seeded once, as WebP, with its MIME type and
`original_name` from the extension (`men_01.webp`: a file that says what it holds). In the repository nothing changes:
tests, E2E specs and the development server keep reading the PNGs.

## Consequences

- −22 MB per image (24.7 → ~2.6 MB of avatars, PSNR ~38 dB, indistinguishable by eye), and −22 MB in every **new**
  data volume. Instances already started keep their PNGs (the `.avatars_seeded` marker stops a second seed): no
  migration.
- Backups archive `custom-uploads/` as a whole, so seeded WebP files are uploads like any other.
- A release-image contract test pins that no avatar PNG reaches the image.

**Found along the way, fixed (84-F, `475f7236a`)**: `_resize_image` read `img.format` **after** `img.resize()`, which
returns a new image whose `format` is `None`; every `?img_preview` came out as PNG labelled with the original's type.
The format is now read before the resize, and Pillow writes the file's own format when it can.

## Links

- Commits: `11f633046` (avatars as WebP), `475f7236a` (preview format).
- Analysis: `analisi-WEBP.md` (measurements per group, q75–q90, lossless).

## Source files

| Role | Path |
|------|------|
| The two stages | `Dockerfile` |
| Conversion script | `scripts/docker/png_to_webp.py` |
| Shared converter | `scripts/gallery_webp.py` |
| Seed reading WebP or PNG | `backend/app/services/files/static_uploads.py` |
| Preview format | `backend/app/api/v1/uploads.py` |
| Tests | `backend/test_scripts/test_utilities/test_png_to_webp.py`, `backend/test_scripts/test_services/test_static_uploads.py`, `backend/test_scripts/test_utilities/test_release_image_contract.py` |
| Developer page | `mkdocs_src/docs/developer/architecture/overview/docker.md` |
| Analysis | `LibreFolio_developer_journal/librefolio/Release_2/Phase_1.4/84_dockerWebp/analisi-WEBP.md` |
