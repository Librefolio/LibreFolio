# 🔢 Version Stamps and a Clean Checkout {: #version-stamps }

The backend and the app each compute their version with `git describe --tags --always --dirty`, which appends `-dirty`
as soon as a tracked file differs from the commit. The job freezes both right after `pipenv install --dev`, before any
step that could write tracked files, and every later step reads the frozen value. This page covers the frozen
versions, the same freeze in local image builds, and the checks that name a step changing the checkout.

!!! example "Why the version is frozen"

    The job checks out the tag `v2.0.0`, and `git describe` reads `v2.0.0`. A later step rewrites a tracked file:
    without the freeze, the next frontend build would read `v2.0.0-dirty` and show it in the sidebar of every
    screenshot. Frozen at the start, every build and server of the job reads `v2.0.0`.

---

## 🧊 The two frozen versions

| Version | Shown in | Frozen by |
|---------|----------|-----------|
| Backend | `GET /api/v1/system/info` (`app_version`, the one field it also answers without a session), Settings → About | «Generate VERSION file for Docker», which writes `VERSION` with `get_git_version()` (`backend/app/utils/runtime/version.py`); the next step exports it as `LF_APP_VERSION` |
| App | The sidebar, and the changelog modal it opens (`APP_VERSION`, `frontend/src/lib/version.ts`) | «Freeze the app version for the frontend builds», which runs `echo "LF_APP_VERSION=$(cat VERSION)" >> "$GITHUB_ENV"` |

**The backend reads**, through `get_git_version()`, once per process, the first source that gives a version:

1. `LF_APP_VERSION`, when it is set and not blank (`frozen_app_version()`, `backend/app/config/platform.py`). The
   job's servers read this one.
2. `git describe`, where the project root has `.git` (a folder, or a file in a worktree or a submodule).
3. A `VERSION` file that is not blank. The image has no `.git/` and does not set the variable, so the `Dockerfile`
   copies `VERSION`.
4. Otherwise `unknown`.

**The app reads**, through `getAppVersion()` in `frontend/vite.config.ts` at every frontend build, `LF_APP_VERSION`
when it is set and not blank, `git describe` otherwise.

- **Same version in the job.** Both read `LF_APP_VERSION` first, so the backend reports the same frozen version as the
  frontend builds.
- **Without the variable**, as in every local checkout and every install, `git describe` decides wherever there is
  `.git`: a `VERSION` file left over by an earlier `./dev.py docker build` cannot hide newer commits.
- **`.env.example`** lists `LF_APP_VERSION` commented out, under «App Version»: leave it unset.
- **Not the app's version**: the `version` of `pyproject.toml`, of `frontend/package.json` and of the two root entries
  of `frontend/package-lock.json`, `0.0.0` in all of them. Nothing reads it, so no release has to update it.

---

## 🔀 Where the frozen version reaches

`VERSION` alone freezes only the backend's version in the images. Vite compiles the app's version into the bundle, and
the job builds the frontend three times, each after steps that may write tracked files: the first `dev.py front build`,
the debug rebuild of the gallery's build step, and the production rebuild for the images. The gallery's server starts
its backend after such steps too.

Written to `$GITHUB_ENV`, `LF_APP_VERSION` reaches every later step of the job, the same job for nightlies, manual runs
and releases:

- **The gallery.** `dev.py mkdocs gallery` passes its environment to its build step,
  `dev.py server --test --build-only`, and to Playwright, which passes its own to its webServer,
  `dev.py server --test`. The build step's debug rebuild (the sidebar of every screenshot) and the webServer's backend
  (Settings → About) both carry the frozen version.
- **The images.** The `Dockerfile` builds no frontend: both variants copy the production `frontend/build/` that the job
  built with `LF_APP_VERSION` set, and `VERSION` for the backend.
- **The public demo.** Its job freezes the version in the same way, with the [shared action](setup.md#shared-setup), and
  the demo is published only if it was recorded by the version of the images.

---

## 🧪 Rehearse a release gallery locally

Locally `LF_APP_VERSION` is unset, and every build and server reads `git describe`. Set on a command, it gives the
frontend builds and the servers of that command a chosen version. In a host terminal, at the project root:

```bash
LF_APP_VERSION=v1.2.0 ./dev.py front build       # production build, as in the job
LF_APP_VERSION=v1.2.0 ./dev.py mkdocs gallery    # its build step rebuilds in debug mode, with the same version
```

- **It reaches only the builds and servers the command starts.** The gallery's build step rebuilds `frontend/build/`
  only when it is missing, older than its sources, or not a debug build, hence the production build first: a debug
  build already up to date would be reused, with the version it carries.
- **It changes the backend's version too.** `get_git_version()` reads it first, so the server the gallery starts shows
  it in Settings → About, like the sidebar.
- **It leaves no file behind**, only the version compiled into `frontend/build/` until its next build. A `VERSION`
  file would change neither version: in a checkout `get_git_version()` reads it only when `git describe` fails, and the
  app's version never reads it.

`./dev.py docker build` is different: it writes `get_git_version()`, and so the variable, into `VERSION`,
`frontend/build/.build-version` and the image tags (next section).

---

## 🐳 Local image builds {: #local-image-builds }

`./dev.py docker build` and `./dev.py docker rebuild` freeze the version of a local image too, without the job (all the
steps: [What `./dev.py docker build` Does](../../dev_workflow.md#docker-build-steps)). `_docker_ensure_assets_built()`
deletes the `VERSION` of an earlier build, asks `get_git_version()` once, before any step that could write a tracked
file, and gives the answer to both versions of the image:

- **The app.** `_docker_ensure_frontend_built()` rebuilds `frontend/build/` in production mode, with `LF_APP_VERSION`
  set to the frozen version for that build only. It writes `frontend/build/.build-version` after its build.
- **The backend.** `VERSION` receives the same version at the end, and the `Dockerfile` copies it.

The rebuild is skipped when `_docker_frontend_stale_reason()` finds that the bundle already fits:

1. the sources are not newer than the build;
2. `frontend/build/.build-debug` says it is a production build;
3. `frontend/build/.build-version` holds the frozen version.

Every frontend build empties `frontend/build/`, so `.build-version` exists only when the last build was made for an
image. Any other build is rebuilt once, and so is the bundle of an earlier image after a new commit, even one that
touched no frontend file.

The sidebar and `GET /api/v1/system/info` therefore report the same version in a locally built image. The image tags
are computed apart: `_get_docker_tag()` clears `get_git_version()`'s cache and asks again after the asset steps. A step
that changed a tracked file adds `-dirty` to the tags, not to the versions inside the image.

---

## 🔍 Checkout checks {: #checkout-checks }

Four warning-only steps each run `sh scripts/ci/warn_if_tree_changed.sh "<step>"` right after the step they name:

| Step | Runs after |
|------|------------|
| «[CHECK] Checkout after dev.py install» | `dev.py install` |
| «[CHECK] Checkout after the frontend build» | the first `dev.py front build` |
| «[CHECK] Checkout after the docs build» | the first `mkdocs build` |
| «[CHECK] Checkout after the gallery» | `mkdocs gallery` |

The script compares the checkout with its commit through `git status --porcelain`. Its log reads one of:

- **`Checkout unchanged after <step>.`** Nothing changed, and no annotation.
- **The `git status --porcelain` list, then a warning «Checkout changed after <step>»**, also shown as an annotation
  on the run's summary page. The warning counts tracked and untracked (`??`) paths apart. Tracked changes make
  `git describe --dirty` read `-dirty`; untracked paths are files a step wrote that Git does not ignore, and do not
  change the version.
- **A warning «Checkout check failed after <step>».** `git status` itself failed, and the message carries its error.

The script always exits 0: the checks diagnose, they do not gate, on nightlies and releases alike.

- **Each compares with the commit**, not with the previous check, so a change stays in every later warning. The first
  check that warns names the step that made it, and the lists of two consecutive checks show what the steps between
  them added.
- **`dev.py install` also prints** `git status --short` after its npm installs, in its own log.
- **Generated icons** are a known source of tracked changes; the next section keeps them unchanged.

---

## 🎨 Generated icons {: #generated-icons }

`dev.py` draws two icon sets with Pillow:

| Set | Function | Source | Outputs |
|-----|----------|--------|---------|
| `favicon` | `generate_favicon()` | `frontend/static/logo.png` | `frontend/static/favicon.png` |
| `pwa-icons` | `generate_pwa_icons()` | `frontend/static/logo_square.png` | the five PWA icons of `frontend/static/icons/` ([PWA → Icon Generation](../../frontend/pwa.md#icon-generation)) |

`dev.py front build` runs the first. Every docs build runs both through `copy_docs_assets()`, which then copies them
into `mkdocs_src/docs/static/`. All these PNGs are tracked, and Pillow does not guarantee the same bytes for the same
image on every platform: regenerated on the runner, unchanged icons would become modified files.

A set is therefore regenerated only when one of its outputs is missing, or when `frontend/generated-icons.json` does
not record its current source and recipe.

- **The record**, committed with the icons, holds one entry per set: the source's path and sha256 and the recipe
  number, `FAVICON_RECIPE` or `PWA_ICONS_RECIPE` in `dev.py`.
- **A regeneration** rewrites the set's entry. Otherwise the set is left untouched, and the log says so
  (`favicon.png is up to date (logo.png unchanged)`).
- **The decision reads the source's hash**, never the outputs' bytes, which can differ from one platform to another.

| To | Do |
|----|----|
| Change a logo | Replace `frontend/static/logo.png` or `logo_square.png` and run `./dev.py mkdocs build`, which regenerates the set, rewrites its entry and copies the icons into `mkdocs_src/docs/static/`. Commit the changed files under both `static/` folders with `frontend/generated-icons.json`: without the new entry, every other checkout, the runner's included, would regenerate the set again |
| Change what a function draws | Bump its recipe number, `FAVICON_RECIPE` or `PWA_ICONS_RECIPE`: without the bump the record still matches, and the change never reaches the icons |
| Force a regeneration | Delete the set's entry from `frontend/generated-icons.json` (or the whole file), or one of its outputs, then build again |

---

## 🔗 Related

- 🧰 **[Runner, Caches and Setup](setup.md)** — where the freeze steps run
- 🛠️ **[Development Workflow](../../dev_workflow.md#docker-build-steps)** — every step of `./dev.py docker build`
