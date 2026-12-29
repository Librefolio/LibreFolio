# 🌍 Deploy, Artifacts and Release Notes

The last steps of the job: the documentation site goes to GitHub Pages, the gallery's output is archived, and a release
gets the Docker pull commands in its notes.

```mermaid
flowchart TD
    S{"main, or a stable release?"} -->|yes| T["dev.py mkdocs deploy to gh-pages"]
    S -->|no| U[Skip deploy]
    T & U --> V["Upload the playwright-screenshots artifact, 7 days"]
    V --> V1{"Gallery failed?"}
    V1 -->|yes| V2["Upload the playwright-gallery-report artifact, 3 days"]
    V1 -->|no| W
    V2 --> W{"Release event?"}
    W -->|yes| X["Append Docker pull commands to the release notes"]
    W -->|no| Y([End])
    X --> Y

    classDef always stroke-width:3px
    class V,V2 always
```

Thick boxes run under `!cancelled()`, so after a failed step too.

---

## 📤 Documentation deployment {: #documentation-deployment }

```yaml
if: github.ref_name == 'main' || (github.event_name == 'release' && !github.event.release.prerelease)
run: pipenv run ./dev.py mkdocs deploy
```

`dev.py mkdocs deploy` builds the site again, then `scripts/pages_site.py` publishes it at the root of the `gh-pages`
branch, as `github-actions[bot]` (configured by the «Setup Git User» step). The [public demo](public-demo.md#one-branch)
online, in `demo/`, stays.

The program **refuses to publish**, and nothing online changes, when:

- a picture that a page of the guide or `README.md` shows is missing: every screenshot counts in each language and
  theme, so make the gallery first;
- a page of the guide is named `demo`;
- guide and demo together would weigh more than 1,000 MB.

**The branch holds only the latest site.** The screenshots make each deploy heavy, and the past versions would weigh on
every clone of the repository. [A release's site](#a-releases-site) is still within reach.

- The step comes after the image builds.
- The published site holds the screenshots as WebP, plus the four PNGs `README.md` shows
  ([which files the site holds](docs-and-gallery.md#rebuilds-for-the-images)).
- Its condition keeps both `dev` changes and GitHub prereleases off the public site: only a stable release or a manual
  run from `main` deploys it.
- A manual run from `main` reaches the step after pushing only the light `latest` image, the full build being skipped.

### 🕰️ A release's site {: #a-releases-site }

The full image of a release carries its site, in `/app/mkdocs_src/site`. To copy it out, on a computer with Docker:

```bash
docker create --name lf-site ghcr.io/librefolio/librefolio:1.2.0   # the full variant, without -light
docker cp lf-site:/app/mkdocs_src/site ./site-1.2.0
docker rm lf-site
```

Or rebuild it from the tag. Use a separate worktree, so the old screenshots do not overwrite yours, and install that
tag's dependencies there first:

```bash
git worktree add ../site-1.2.0 v1.2.0
cd ../site-1.2.0
./dev.py install
./dev.py mkdocs gallery   # the screenshots, as that release takes them
./dev.py mkdocs build     # the site, in mkdocs_src/site/
```

!!! warning "`mkdocs deploy` from a tag before 1.5 also erases the public demo"

    From an old tag, it puts that release's guide online. From a tag before 1.5, it replaces the whole branch, demo included.

---

## 🗂️ Artifacts {: #artifacts }

Two steps archive the gallery's output:

| Artifact | Content | Kept | Uploaded |
|----------|---------|------|----------|
| `playwright-screenshots` | The gallery PNGs, `mkdocs_src/docs/gallery/**/*.png` (not the WebP copies, nor the gallery's Markdown pages) | 7 days | On every run that is not cancelled, a failed one included |
| `playwright-gallery-report` | `frontend/playwright-report/` (the HTML report) and `frontend/test-results/` | 3 days | Only when the gallery step failed, on `dev` too, where that failure is soft |

- **Both run under `!cancelled()`**, so a failed step earlier in the job does not skip them. The gallery fails a
  release, and a failed run is when the screenshots and the report are most useful.
- **Both set `if-no-files-found: ignore`.**
- **The report step adds `steps.gallery.outcome == 'failure'`**, which also holds on `dev`, where `continue-on-error`
  keeps the job going.
- **On CI, Playwright retries a failed test twice** and records a trace and a video on the first retry, plus a
  screenshot on failure (`frontend/playwright.config.ts`): the report carries them.
- **No later run restores either artifact**: they are for inspection.

The demo's artifacts are its own job's ([The Public Demo](public-demo.md)).

---

## 📝 Release notes {: #release-notes }

On a release (`github.event.release.tag_name` is set), the last step appends a «📦 Docker Installation» section to the
release notes. `gh release edit` has no option to append, so the step reads the current notes and writes them back with
the section added:

```bash
TAG_NAME="${{ github.event.release.tag_name }}"
IMAGE_TAG="${TAG_NAME#v}"   # image tags have no leading "v"
# DOCKER_CMD: the "📦 Docker Installation" section, built with printf from IMAGE_TAG;
# the :latest line only when PRERELEASE (github.event.release.prerelease) is not "true"
CURRENT_NOTES=$(gh release view "$TAG_NAME" --json body -q .body)
gh release edit "$TAG_NAME" --notes "${CURRENT_NOTES}${DOCKER_CMD}"
```

For the stable release `v1.2.0`, the appended commands are:

```bash
# Latest release, light variant (documentation screenshots load from the online docs site)
docker pull ghcr.io/librefolio/librefolio:latest

# This release, full variant (documentation fully offline)
docker pull ghcr.io/librefolio/librefolio:1.2.0

# This release, light variant
docker pull ghcr.io/librefolio/librefolio:1.2.0-light
```

A prerelease's section has only the last two commands, with its own version: a prerelease does not move `latest`, so
its notes have no `:latest` line.

---

## 🔗 Related

- 🐳 **[Docker Images and Tags](docker-images.md#docker-images-and-tags)** — the tags the notes pull
- 🧪 **[Documentation Checks and Gallery](docs-and-gallery.md)** — where the screenshots come from
