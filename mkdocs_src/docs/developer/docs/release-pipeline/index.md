# 🚀 Release & CI/CD Pipeline

The release pipeline is the GitHub Actions workflow `.github/workflows/release.yml`, with three jobs:

| Job | Runs | Page |
|-----|------|------|
| `release-pipeline` | On every trigger: the images, the documentation, the release notes | This page and the ones below |
| `public-demo` | On every trigger, beside it: records the public demo | [The Public Demo](public-demo.md) |
| `publish-demo` | After both, on a stable release only: publishes the demo | [The Public Demo](public-demo.md) |

In these pages, «the job» is `release-pipeline`.

---

## 🧭 What the job does

- builds the SvelteKit frontend;
- checks and builds the documentation, including the gallery screenshots that Playwright captures in a real browser;
- builds the two Docker image variants, light first and then full, and pushes them to the GitHub Container Registry
  (GHCR);
- deploys the documentation site to GitHub Pages, on a stable release or a manual run from `main`;
- appends the Docker pull commands to the release notes, on releases.

The workflow runs no test suite. Apart from the builds themselves, its gates are the
[release tag guard](release-tags.md#tag-guard), the documentation checks and the gallery. The tests have their own
manual workflow, `.github/workflows/manual-test-run.yml`.

`public-demo` only reads the repository (`contents: read`). `publish-demo` has `contents: write`, for the `gh-pages`
push. `release-pipeline` has:

| Permission | Used for |
|------------|----------|
| `contents: write` | The `gh-pages` push and the release-notes edit |
| `packages: write` | The GHCR push |
| `id-token: write`, `attestations: write` | The signed build attestation of the images ([Docker Images and Tags](docker-images.md#docker-images-and-tags)) |

---

## 🛠️ Triggers

| Trigger | What runs | Run name |
|---------|-----------|----------|
| **`push` to `dev`** | The nightly build: the `nightly` and `nightly-light` images. The documentation checks and the gallery are tolerant ([Release gate and nightly tolerance](docs-and-gallery.md#release-gate-and-nightly-tolerance)); the site is not deployed | `Nightly (dev)` |
| **`workflow_dispatch`** | A manual run from the Actions tab, without inputs. On `dev` it behaves like a push to `dev`; on any other branch it has the hard gates of a release | `Manual run (<branch>)` |
| **`release` (`published`)** | The official release path: hard gates, images, documentation deploy, release-notes update | `Release vX.Y.Z` |

- **A manual run from `main`**, which has no push trigger, pushes only the light `latest` image and deploys the
  documentation site. A manual run from any other branch pushes no image
  ([Docker Images and Tags](docker-images.md#docker-images-and-tags)).
- **A stable release** must be tagged with a plain `vX.Y.Z`. It publishes `X.Y.Z-light`, `latest` and `X.Y.Z`.
- **A prerelease** must be tagged `vX.Y.Z-rc.N`. GitHub fires `published` for it too: it runs the same path, but
  publishes only its own version tags, without moving `latest` or deploying the site.

The job's first step enforces both tag forms ([The tag guard](release-tags.md#tag-guard)).

---

## 🔄 Execution flow

One box per stage of `release-pipeline`; each sub-page draws its own steps in detail.

```mermaid
flowchart TD
    A([Trigger]) --> B{Release event?}
    B -->|yes| G{"Tag matches its kind?"}
    G -->|no| F["Run fails, ::error annotation"]
    G -->|yes| S
    B -->|"push to dev, manual run"| S
    S["Setup: checkout, toolchains, caches, install, first front build"] --> D
    D["Docs checks, docs build, gallery, rebuilds"] --> R{"Ref is dev?"}
    R -->|yes| N["Report soft-failed steps"]
    R -->|no| I
    N --> I["Docker images: light, then full, attest, check manifests"]
    I --> P{"main, or a stable release?"}
    P -->|yes| DP["Deploy the site to gh-pages"]
    P -->|no| AR
    DP --> AR["Upload the gallery artifacts"]
    AR --> RN{"Release event?"}
    RN -->|yes| RNN["Append Docker pull commands to the release notes"]
    RN -->|no| E([End])
    RNN --> E
```

| Stage | Page |
|-------|------|
| Tag guard, update prompt | [Release Tags and Publishing](release-tags.md) |
| Runner, caches, install | [Runner, Caches and Setup](setup.md) |
| Docs checks, gallery, rebuilds, release gate | [Documentation Checks and Gallery](docs-and-gallery.md) |
| Frozen version, checkout checks, generated icons | [Version Stamps and a Clean Checkout](version-stamps.md) |
| Image variants, tags, attestation | [Docker Images and Tags](docker-images.md) |
| Site deploy, artifacts, release notes | [Deploy, Artifacts and Release Notes](publish.md) |
| The two jobs of the public demo | [The Public Demo](public-demo.md) |

---

## 🧷 What the contract test pins

`./dev.py test utils release-image-contract` (`backend/test_scripts/test_utilities/test_release_image_contract.py`)
reads the workflow and fails when one of these rules breaks:

| Rule | Page |
|------|------|
| The `RUNNER_IMAGE_OS` cache keys | [Setup](setup.md) |
| One shared setup action for the two jobs that build, in the form GitHub accepts | [Setup](setup.md#shared-setup) |
| The demo recorded in a job of its own that only reads, within that job's six hours; published after the images, on a stable release, by a job that installs no package (its script runs in bash with a stand-in `python3`) | [The Public Demo](public-demo.md) |
| One program writes `gh-pages`: no workflow step pushes by itself, and `dev.py mkdocs deploy` and `demo-publish` go through `scripts/pages_site.py` (its own tests: `./dev.py test utils pages-site`) | [The Public Demo](public-demo.md#one-branch) |
| `npm ci` at the root in `dev.py install` | [Setup](setup.md) |
| A production frontend build and a docs build between the gallery and both image builds | [Documentation Checks and Gallery](docs-and-gallery.md) |
| The gallery's release gate and its failure-report upload | [Documentation Checks and Gallery](docs-and-gallery.md#release-gate-and-nightly-tolerance), [Artifacts](publish.md#artifacts) |
| A nightly report that reads every soft-gated step | [Documentation Checks and Gallery](docs-and-gallery.md#release-gate-and-nightly-tolerance) |
| The `LF_APP_VERSION` export right after `VERSION` and before every frontend build; `vite.config.ts` preferring it to `git describe` (run in node with a stand-in `git`) | [Version Stamps](version-stamps.md#version-stamps) |
| The four checkout checks and the outputs of their script | [Checkout checks](version-stamps.md#checkout-checks) |
| The icon record: a set is redrawn only when its source's hash or recipe changes, never because of the PNG bytes; the committed record matches the committed logos | [Generated icons](version-stamps.md#generated-icons) |
| A `Dockerfile` that takes `frontend/build/` only through the checked stage | [Docker Images and Tags](docker-images.md) |
| The release, nightly and manual-from-`main` tags; the image-build guards; the light-before-full order | [Docker Images and Tags](docker-images.md#docker-images-and-tags) |
| The prerelease rule: no `latest`, no deploy, no `:latest` line | [Docker Images and Tags](docker-images.md#docker-images-and-tags), [Release notes](publish.md#release-notes) |
| The release tag guard: `-rc.N` for prereleases, plain `vX.Y.Z` for stable releases | [Release Tags](release-tags.md#tag-guard) |
| The tags the release notes pull, checked by running the step's script in bash with a stand-in `gh` | [Release notes](publish.md#release-notes) |

---

## 🔗 Related

- 🌐 **[Translation Pipeline](../translation-pipeline/index.md)** — the translation checks the job runs
- 🛠️ **[Development Workflow](../../dev_workflow.md#docker-build-steps)** — what `./dev.py docker build` does locally
