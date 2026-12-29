# 🧪 Documentation Checks and Gallery

After the first frontend build, the job checks the documentation, builds the site, captures the gallery screenshots,
then rebuilds the frontend and the site for the images. The documentation checks, the docs builds and the gallery
are tolerant on `dev` and hard gates on every other run.

---

## 🔢 Order of the steps

```bash
pipenv run ./dev.py mkdocs translate-diff --issues-only
pipenv run ./dev.py mkdocs translate-validate --hide-localized
# dev only: «CHANGELOG translations ready for the release (preview)», always soft
pipenv run ./dev.py mkdocs translate-validate --file CHANGELOG.md --hide-localized   # with GITHUB_REF=refs/tags/v<newest chapter>
pipenv run ./dev.py mkdocs check-links
pipenv run ./dev.py mkdocs build                # mkdocs build --strict
# «[CHECK] Checkout after the docs build» (warning only)
pipenv run ./dev.py mkdocs gallery --workers 4 --no-demo
# «[CHECK] Checkout after the gallery» (warning only)
pipenv run ./dev.py front build                 # production rebuild, for the images
pipenv run ./dev.py mkdocs build                # rebuild, with the screenshots
```

```mermaid
flowchart TD
    I1["translate-diff --issues-only"] --> I2["translate-validate --hide-localized"]
    I2 --> I2C["dev only: CHANGELOG translations preview"]
    I2C --> I3["check-links"]
    I3 --> I4["mkdocs build"]
    I4 --> I4C{{"[CHECK] Checkout"}}
    I4C --> I5["mkdocs gallery --workers 4 --no-demo"]
    I5 --> I5C{{"[CHECK] Checkout"}}
    I5C --> J["front build: production rebuild"]
    J --> K["mkdocs build: rebuild with the screenshots"]
    K --> L{"Ref is dev?"}
    L -->|yes| M["Report soft-failed steps in the job summary"]
    L -->|no| N["Generate requirements.txt"]
    M --> N

    classDef soft stroke-dasharray: 5 5
    class I1,I2,I2C,I3,I4,I5,K soft
```

Dashed boxes are `continue-on-error` on `dev` only; hexagons are the warning-only
[checkout checks](version-stamps.md#checkout-checks).

**The site is built before the gallery.** The gallery's test server serves `/mkdocs`. The gallery's build step builds
the site only when its last build did not finish or a page is newer: built just before, the site is up to date
there, and the gallery spends no time on it.

---

## 📸 The gallery

The gallery always runs: there is no screenshot cache, and no input to skip or force the step. Every run regenerates
the screenshots. The step's timeout is 270 minutes, about a third of it margin.

`dev.py mkdocs gallery`:

1. Populates the test database.
2. Prepares the test server with its build step, `dev.py server --test --build-only`, in the foreground and with the
   environment it then gives Playwright. A failed build stops the gallery there.
3. Runs `frontend/e2e/gallery.spec.ts` for the `desktop` and `mobile` Playwright projects. The webServer's
   `dev.py server --test` finds its builds up to date and starts in seconds.
4. Writes the PNGs under `mkdocs_src/docs/gallery/`, where they are gitignored.
5. When the run ends, failed or not, converts the PNGs to WebP at quality 75, beside them (`scripts/gallery_webp.py`,
   Pillow, in parallel on the CPUs).

- **Only what needs work is converted**: a PNG with no WebP, or newer than it. A partial run (`-f`) converts its own
  shots, and a second run does nothing. A PNG that cannot be converted is listed and fails the command, after the
  others were converted.
- **A change of quality does not redo existing WebP**: they stay newer than their PNG. To convert everything again,
  delete the `.webp` files first. CI starts with none.
- **Why PNG first.** The WebP weighs about a quarter of the PNG, but Playwright cannot write it, and `scripts/visual_review/`
  reads the PNGs.
- **`--no-demo`** leaves out the public demo, which `mkdocs gallery` otherwise records first: it has
  [jobs of its own](public-demo.md).
- **`--workers 4`** matches the 4 vCPUs of the `ubuntu-latest` runners for public repositories. More workers
  oversubscribe them, and the CPU contention makes a different test time out on each run.

---

## 🔁 Rebuilds for the images

**The frontend is rebuilt for production.** The gallery's build step rebuilds `frontend/build/` in debug mode (no
minification, sourcemaps), the kind `dev.py server --test` serves. The images copy `frontend/build/`, so
`dev.py front build` runs again.

- The `Dockerfile`'s `frontend` stage refuses anything else: `scripts/docker/check_frontend_build.sh` fails the image
  build on a debug build, a coverage-instrumented build or any sourcemap.
- Like the first build, both rebuilds take the app's version from `LF_APP_VERSION`
  ([Version Stamps and a Clean Checkout](version-stamps.md#version-stamps)).

**The site is rebuilt with the screenshots**, which the first build did not have. It publishes them as WebP alone:
`exclude_docs` in `mkdocs.yml` leaves the gallery's PNGs out, except the four `README.md` shows from GitHub Pages.

- The pages ask only for the WebP (`javascripts/gallery-img-loader.js`): in the chosen language, then in English, here
  and then on GitHub Pages. A local gallery shows once it is converted.
- A new gallery image in `README.md` needs its line in `exclude_docs`: `./dev.py test utils gallery-webp` fails without
  it.
- The PNGs stay in `mkdocs_src/docs/gallery/` and in the `playwright-screenshots` artefact.
- A guide that lacks a picture is [not published](publish.md#documentation-deployment).
- The full image's docs stage deletes those four PNGs too.
- The light image's docs stage deletes every image and video file under the site's `gallery/` folder.

---

## 🏗️ What every docs build does

### 🗜️ The pages are minified

After every `mkdocs build` (not `serve`), the hook `mkdocs_src/hooks/minify_html.py` removes the
indentation and blank lines Material's templates write: a run of whitespace that holds a newline becomes one newline.
That is a third of every page (387 MB of HTML become about 242 MB, the same DOM).

- It never touches `pre`, `code`, `kbd`, `textarea`, `script`, `style` or the inside of a tag.
- The published site and the Docker image both come from that build.
- Test: `./dev.py test utils docs-minify-html`.

### 🧭 The menu is written once per language

Material writes the whole navigation tree into every page (217 KB of a 258 KB page). After the build, the hook
`mkdocs_src/hooks/shared_nav.py` rewrites it:

1. Each page keeps what Material draws for a *pruned* menu: the groups of the branch the page is in; every other group
   is one link to its first page.
2. The whole menu of the language is written once to `javascripts/nav/nav.<language>.<hash>.js`.
3. `javascripts/nav-enhance.js` reads that file while the page is parsed, before Material's bundle, and puts the groups
   back: Material finds the menu it always found.

- **Caching.** The file's name carries the hash of the whole file (menu and code). The backend sends it with
  `Cache-Control: public, max-age=31536000, immutable` (`is_content_hashed_doc_file` in
  `backend/app/services/platform/static_site.py`): a visitor downloads it once per release.
- **Without JavaScript** the page keeps a menu of real links. `404.html` and `mkdocs serve` are not touched.
- **Size.** Measured on the 1566 pages: 242 MB (minified) → 55 MB, together with the English-only developer manual.

Hook order of `on_post_build`, by `event_priority`: search split (−100), the developer manual in English only (−150),
the shared menu (−170), the logos (−180), the minifier (−200).

Tests: `./dev.py test utils docs-shared-nav` (the hook) and, in the browser on a built site,
`./dev.py test front-utility docs-shared-nav` (menu put back, a group's toggle, developer links in English with a
read-only selector, redirects; desktop and phone).

### 🏦 The logos come from the guide

The pages show the logos of banks, brokers and price services. A page writes the real address of each logo, and the
guide holds its own copy in `mkdocs_src/docs/static/logos/`, committed, so that opening a page does not contact that
site.

- **Before the build**, `scripts/guide_logos.py` downloads the logos that have no copy yet. It never fails the build.
- **After the build**, `mkdocs_src/hooks/guide_logos.py` points each `<img>` at the copy in the site. The public
  guide's copy and then the real address are the fallbacks, tried by `javascripts/logo-fallback.js`.
- **A site that does not give its logo** (an error, not an image, an SVG with a `DOCTYPE` or a script) is listed
  under `refused` in `logos.json` and is not asked again.

`./dev.py mkdocs logos` downloads what is missing, `--update` everything again, and `--check` lists what is missing or
unused without the network. Test: `./dev.py test utils docs-guide-logos`.

### 🔍 Each build checks its own output

Once `mkdocs build --strict` succeeds, `dev.py` resolves every relative file URL of the built site (images, video and
audio, links to files) from its page's folder, as a browser does. It exits 1 on a broken one, which fails the step.

!!! example "A path one `../` short"

    An English page built as `site/user/guide/index.html` holds the raw HTML image `../../static/a.png`. A translation
    copies the path unchanged, but the Italian page is built one folder deeper, as `site/it/user/guide/index.html`: the
    path is one `../` short, and the build fails. `translate-validate` reports such a copy earlier, as
    `html-asset-depth` ([Validation Checks](../translation-pipeline/validation.md#validation-checks)).

---

## 🚦 Release gate and nightly tolerance {: #release-gate-and-nightly-tolerance }

Six steps carry `continue-on-error: ${{ github.ref_name == 'dev' }}`. A seventh, the CHANGELOG preview, carries
`continue-on-error: true` and runs on `dev` only:

| Step | Command (`pipenv run ./dev.py …`) |
|------|-----------------------------------|
| Check MkDocs translation structure consistency | `mkdocs translate-diff --issues-only` |
| Validate broken MkDocs translation links | `mkdocs translate-validate --hide-localized` |
| CHANGELOG translations ready for the release (preview), `dev` only | `mkdocs translate-validate --file CHANGELOG.md --hide-localized`, run as if the newest numbered chapter of `CHANGELOG.md` were tagged (`GITHUB_REF=refs/tags/v<version>`), to show on a nightly what would stop the release |
| Validate cross-boundary links | `mkdocs check-links` |
| Build MkDocs Documentation | `mkdocs build` |
| Generate Screenshots with Playwright | `mkdocs gallery --workers 4 --no-demo` |
| Rebuild MkDocs Documentation (with the gallery screenshots) | `mkdocs build` |

**On `dev`, the nightly continues past a failure.**

- The step «Report soft-failed steps (nightly)», which runs on `dev` only and with `always()`, lists the failed steps
  in a «⚠️ Soft-failed steps» section of the job summary and raises a warning annotation.
- After a failed gallery, the nightly ships the screenshots that succeeded. The documentation loads the missing ones
  from the public site (`mkdocs_src/docs/javascripts/gallery-img-loader.js`).

**On any other run, a published release included, a failure stops the pipeline.**

- No image is pushed, the site is not deployed, and the release notes are not updated; only the
  [artifact steps](publish.md#artifacts) still run.
- On a release, `github.ref_name` is the tag (for example `v1.2.0`), so the expression is false.
- The reason: the full image bundles the gallery and a release deploys the site, so a release must not ship missing or
  broken screenshots.
- The GitHub release itself is already published, but the in-app update prompt stays silent: the image tag never
  reaches GHCR ([The in-app update prompt](release-tags.md#release-tag-convention)).

---

## 🔗 Related

- 🌐 **[Translation Pipeline](../translation-pipeline/index.md)** — what the translation checks report
- 🗂️ **[Artifacts](publish.md#artifacts)** — the screenshots and the Playwright report of a run
