# 🧰 Runner, Caches and Setup

The first part of the job: the runner and its toolchains, the three caches, the dependency install and the first
frontend build. All but the last are a local action, shared with [the public demo's job](public-demo.md).

```mermaid
flowchart TD
    C["Checkout, Python 3.13, Pipenv, Node.js 24"] --> D["Expose the runner image: ImageOS to RUNNER_IMAGE_OS"]
    D --> E["Restore caches: Pipenv venv, npm, Playwright browsers"]
    E --> F["pipenv install --dev, write VERSION, export LF_APP_VERSION"]
    F --> G["dev.py install"]
    G --> G1{{"[CHECK] Checkout"}}
    G1 --> H["dev.py front build"]
    H --> H1{{"[CHECK] Checkout"}}
```

Hexagons are the warning-only [checkout checks](version-stamps.md#checkout-checks).

---

## 🖥️ Runner and toolchains

The job runs on `ubuntu-latest`, deliberately left unpinned. It checks out the full history (`fetch-depth: 0`),
because the version stamp needs the tags. The shared action then sets up Python 3.13, Pipenv and Node.js 24.

### ♻️ The shared action {: #shared-setup }

`.github/actions/setup` holds every step from Python to `dev.py install`. `release-pipeline` and `public-demo` each use it
once, after their own checkout.

- **A step added there runs in both jobs.** Each of its scripts needs `shell: bash`, and none can have a
  `timeout-minutes`: the step that uses the action has one.
- **Its `version` output** is the frozen version, the one the demo is published as.

---

## 🗄️ Caches

Three caches are restored before anything is installed:

| Cache | Path | Key, after the `<runner.os>-<RUNNER_IMAGE_OS>-` prefix |
|-------|------|--------------------------------------------------------|
| Pipenv virtualenv | `~/.local/share/virtualenvs` | `py<Python version>-pipenv-` and the hash of `Pipfile.lock`; the restore key falls back to the newest entry of the same Python version |
| npm | `~/.npm` | `node-` and the hash of the `package-lock.json` files; the restore key falls back to the newest `node-` entry |
| Playwright browsers | `~/.cache/ms-playwright` | `playwright-` and the `@playwright/test` version of `frontend/package.json`; exact match only |

The Pipenv key, for example:

```yaml
key: ${{ runner.os }}-${{ env.RUNNER_IMAGE_OS }}-py${{ steps.setup-python.outputs.python-version }}-pipenv-${{ hashFiles('**/Pipfile.lock') }}
```

- **The exact Python version is in the Pipenv key** because the virtualenv links to the runner's Python: a patch bump
  would break a restored one.
- **Every key includes `RUNNER_IMAGE_OS`** because `ubuntu-latest` moves between Ubuntu releases (24.04 → 26.04, see
  `actions/runner-images#14748`), while `runner.os` is `Linux` on both. Keyed on it alone, a virtualenv or a browser
  build made on one image would be restored on the other.
- **The step «Expose the runner image for cache keys»** exports the runner's `ImageOS` variable (for example
  `ubuntu24`) as `RUNNER_IMAGE_OS` through `$GITHUB_ENV`, with `unknown` as fallback. `ImageOS` is an environment
  variable of the runner, not part of the expression `env` context.

---

## 📦 Install and first build

The shared action runs the installation, then the job runs the first build:

```bash
pipenv install --dev
# «Generate VERSION file for Docker», «Freeze the app version for the frontend builds»
pipenv run ./dev.py install        # pipenv install --dev again, npm ci at the root and in frontend/, Playwright Chromium
# «[CHECK] Checkout after dev.py install» (warning only); the shared action ends here
pipenv run ./dev.py front build
# «[CHECK] Checkout after the frontend build» (warning only)
```

- **The version is frozen first.** The two steps after `pipenv install --dev` freeze it before any step that could
  write tracked files: the backend's in `VERSION`, the app's in `LF_APP_VERSION`
  ([Version Stamps and a Clean Checkout](version-stamps.md#version-stamps)).
- **The `[CHECK]` steps never fail.** They name a step that changed the checkout
  ([Checkout checks](version-stamps.md#checkout-checks)).
- **`dev.py install` uses `npm ci`** for the root project's tools, like the frontend's dependencies. `npm ci` installs
  `package-lock.json` exactly as committed, never rewrites it, and fails when it does not match `package.json`. Commit
  a change to the root `package.json` with its updated `package-lock.json`, as in `frontend/`.

---

## 🔗 Related

- 🚀 **[Release & CI/CD Pipeline](index.md)** — triggers and flow
- 🧪 **[Documentation Checks and Gallery](docs-and-gallery.md)** — the next steps of the job
