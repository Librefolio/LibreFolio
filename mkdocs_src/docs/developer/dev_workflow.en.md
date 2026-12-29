# 🔄 Developer Workflow & Tools

The daily workflow of a LibreFolio developer, and every `dev.py` command grouped by area. `dev.py` is the single
entry point for all development tasks: `./dev.py --help` prints the full command tree.

!!! note "Prerequisite: Host Installation"

    Before using these tools, set up your local Python, Node.js and Pipenv environment: see the
    [Host Installation Guide](../admin/host_installation.md).

---

## 🖥️ Run the frontend with hot reload

1. In one terminal, start the backend: `./dev.py server`.
2. In a second terminal, start the Vite dev server:

    ```bash
    ./dev.py front dev
    ```

3. Open **`http://localhost:5173`**. Vite proxies every `/api` call to the FastAPI backend.

The frontend depends on the data the backend returns: keep `./dev.py server` running beside it.

---

## ⏹️ Stop the server

`./dev.py server` runs uvicorn as its child process and waits for it (`run_server_live()` in `scripts/cli_base.py`).
It lets the server finish its own shutdown, bounded by the shutdown budget, `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS`
(8 s by default; see *Stopping the Server* in [Configuration](../admin/configuration/index.md)).

| What you send | What `dev.py` does |
|---|---|
| **Ctrl+C** | The terminal sends SIGINT to the whole foreground process group, so the server already has it. `dev.py` sends nothing more (a second SIGINT would make uvicorn force its exit), prints `Interrupted: waiting for the server to stop …` and waits. |
| **SIGTERM to `dev.py`** (a supervisor that signals only the main process) | Forwards it to the server, prints `SIGTERM: waiting for the server to stop …` and waits the same way. |
| **A second Ctrl+C or SIGTERM**, or the end of the wait | Kills the server (SIGKILL). |

- **The wait** (`_server_stop_grace()` in `dev.py`) is the budget plus 2 s: 10 s by default, 7 s with
  `LIBREFOLIO_SHUTDOWN_TIMEOUT_SECONDS=5`, 10 s with a value that cannot be used, no limit with `0`.
- **Exit code**: `130` after a Ctrl+C, `143` after a SIGTERM.
- **Signalled twice**: a server that gets the SIGTERM from its process group as well (the test runner signals the
  whole group, `scripts/test_runner/_server.py`) gets it twice and stops once.

??? info "With `--coverage`, and the other commands"

    With `--coverage` no `dev.py` is left to wait: it replaces itself with `coverage run`, and the signals reach the
    server directly (see [Frontend Coverage Architecture](test-walkthrough/coverage-model/python-processes.md#frontend-coverage-architecture)).
    The other `dev.py` commands run through `run_command_live()`, whose `subprocess.run` kills the child 0.25 s after a
    Ctrl+C.

---

## 🖥️ Frontend commands

| Command | What it does |
|---------|--------------|
| `./dev.py front dev` | Vite dev server with HMR, at `http://localhost:5173` |
| `./dev.py front build` | Production static build, into `frontend/build/` |
| `./dev.py front build --debug` | Build with source maps, for debugging frontend issues |
| `./dev.py front check` | `svelte-check`: Svelte components and TypeScript types |
| `./dev.py front preview` | Vite preview server on the compiled production build |

### 🧠 Memory of the build and the type check

svelte-check and the Vite build, a debug one above all (`front build --debug`, `server --rebuild --debug`), outgrow
Node's default heap of about 4 GB and die with *JavaScript heap out of memory*. `front build` and `front check` start
them with `--max-old-space-size` raised to `NODE_HEAP_MB` (8192 MB, `node_heap_env()` in `scripts/cli_base.py`). The
test runner gives its coverage build and Playwright workers the same limit. A limit already in your `NODE_OPTIONS` is
kept.

### 🔍 What the build's type check reads

`build_typecheck_tsconfig()` in `dev.py` chooses the tsconfig of the build's svelte-check:

| Build | tsconfig | Tests checked |
|---|---|---|
| `front build` (plain, local) | `frontend/tsconfig.app.json` | No |
| `front build --debug` (so also the test runner's and the gallery's builds), any build with `CI` or `GITHUB_ACTIONS` set, `front check` | `frontend/tsconfig.json` | Yes |

`tsconfig.app.json` is `tsconfig.json` less the test files under `src/` (`*.test.ts`, `__tests__/`, `__fixtures__/`,
`*.fixture.ts`) and their one list. The tests are about a quarter of the check's peak (5.2 GB with them, 4.0 GB
without).

A new kind of test-only file under `src/` goes into the `exclude` of `tsconfig.app.json`;
`./dev.py test utils dev-cli-build-typecheck` checks that it stays `tsconfig.json` less the test files.

---

## 🔗 API client

LibreFolio keeps the Python and TypeScript types in step with an OpenAPI-first workflow
([API & Frontend Communication](api/overview.md)):

| Command | What it does |
|---------|--------------|
| `./dev.py api schema` | Exports the OpenAPI schema of the FastAPI app to `frontend/src/lib/api/openapi.json` |
| `./dev.py api client` | Generates the TypeScript client from the exported schema |
| `./dev.py api sync` | Both in one step: run it after every change of a model or a route |

---

## 🌍 Translations (i18n)

The catalogue the frontend loads, `frontend/src/lib/i18n/<lang>.json`, is **generated and ignored by git**: never
edit it, the build stops on a hand edit. Its sources are `frontend/src/lib/i18n/base/`, one folder per subsystem with
its `prefixes.txt`, and each plugin's `i18n/` fragment (see [Internationalization](frontend/i18n/index.md) and
[A Plugin's Translations](architecture/patterns/registry_pattern.md#plugin-translations)). Every command works on the
sources; the ones that change keys regenerate the catalogue.

| Command | What it does |
|---------|--------------|
| `./dev.py i18n audit` | Missing or extra keys across the four languages, after a strict check of the sources |
| `./dev.py i18n audit --duplicates` | Also reports duplicate translation values |
| `./dev.py i18n add KEY --en "…" --it "…" --fr "…" --es "…" [--into SOURCE]` | Adds a key in the four languages, in the source that owns it; `--into` names the source: `base`, a subsystem, or a plugin as `<family>/<plugin>` |
| `./dev.py i18n update KEY [--en "…"] [--it "…"] [--fr "…"] [--es "…"]` | Changes a key's translations, in the source that holds it |
| `./dev.py i18n remove KEY` | Removes a key from every source and language |
| `./dev.py i18n where KEY` | The source file that holds a key, or the one `add` would write it to |
| `./dev.py i18n search QUERY` | Searches key names or values; shows the source of each key |
| `./dev.py i18n tree [PREFIX]` | Prints the key tree, from an optional prefix |
| `./dev.py i18n build [--strict] [--force]` | Regenerates the catalogue: a missing translation falls back to English with a warning (an error with `--strict`); `--force` overwrites a hand-edited generated file |
| `./dev.py i18n check [--lenient] [--against REV]` | Validates the sources strictly, every language complete (`--lenient` accepts a missing translation, as the build does); `--against` also proves the catalogue identical to the one at a git revision, key by key and language by language |
| `./dev.py i18n move PREFIX --into SOURCE` | Moves every key under a prefix, in every language, to another source |
| `./dev.py i18n split` | Puts every key of `base` and of the subsystems in the folder its declared prefix names (re-runnable) |
| `./dev.py i18n absorb --base REV --theirs REV [--prefer {ours,theirs}]` | Replays the key changes a branch made on the single-file layout, as a three-way merge per key and language; conflicts are listed and nothing is written unless `--prefer` settles them |

**Who regenerates the catalogue:**

- `./dev.py front build`;
- the npm pre-hooks of `dev`, `build`, `build:debug`, `check` and `check:watch` (so also `./dev.py front dev` and
  `./dev.py front check`); by hand, `npm run i18n:build`;
- every Vitest run, and `./dev.py lint --dead-code` before knip;
- the `i18n` commands above that change keys.

The development server generates it once, when it starts, and does not watch its sources: a source you edit by hand
reaches the running server only after `./dev.py i18n build`.

---

## 🗃️ Database migrations (Alembic)

| Command | What it does |
|---------|--------------|
| `./dev.py db upgrade` | Applies every pending migration |
| `./dev.py db migrate "MESSAGE"` | Auto-generates an Alembic migration from the SQLAlchemy models |
| `./dev.py db downgrade` | Rolls the schema back by one migration |
| `./dev.py db create-clean` | Recreates a fresh database and applies every migration |
| `./dev.py db current` | Shows the current migration revision |

- Each release has **one** migration file, `00N_release_<x_y_z>_schema.py`: a schema change edits it
  ([Database Migrations](architecture/patterns/alembic.md)).
- `db migrate`, `db upgrade`, `db downgrade` and `db create-clean` refuse to run while a server listens on the port
  that serves the target database (`PORT` for the production one, `TEST_PORT` for the test one): stop that server
  first.
- The server applies pending migrations itself at startup (`ensure_database_exists()` in
  `backend/app/services/platform/database_bootstrap.py`, the `database` step of the
  [lifespan](architecture/overview/startup.md#server-startup)).

---

## 🧪 Tests

| Command | What it does |
|---------|--------------|
| `./dev.py test all` | Every test category, in the optimal order (`all-backend`, `all-frontend`: one side) |
| `./dev.py test <category> all` | One category (e.g. `api`, `e2e`, `front-fx`) |
| `./dev.py test <category> --help` | The units (actions) of a category, each with its description |
| `./dev.py test <category> <action> --list` | The tests of one unit, without running them; `all` lists the whole category |

The categories, the lanes and the options: [Test Walkthrough](test-walkthrough/index.md).

---

## 🧰 Lint, format and documentation

| Command | What it does |
|---------|--------------|
| `./dev.py format` | Formats the backend Python code with `black` |
| `./dev.py lint` | Lints the backend with `ruff` (report only; `--fix` applies the safe fixes) |
| `./dev.py mkdocs serve` | Local MkDocs development server (port 6042) |
| `./dev.py mkdocs build` | Builds the documentation site into static HTML |
| `./dev.py shell` | Opens a subshell in the `pipenv` virtual environment |

The gates and their options: [Lint Gates & Code Policy](lint_gates.md).

---

## 🐳 Docker Integration {: #docker-integration }

Build and run production-tagged containers locally:

| Command | What it does |
|---------|--------------|
| `./dev.py docker build` | Builds the production image (prepares frontend and docs first) |
| `./dev.py docker up` | Starts the containerized stack, detached |
| `./dev.py docker down` | Stops and removes the containers |
| `./dev.py docker rebuild` | Builds, then restarts the containers on the new image |
| `./dev.py docker exec <cmd>` | Runs a `dev.py` command inside the running container, as the server's user (through `gosu`), not root |

Local Docker workflows, container settings and how the host `.env` feeds `docker-compose.yml`:
[Advanced Docker Guide](../admin/docker_advanced/index.md). How the image is built and started:
[Architecture overview → Docker image](architecture/overview/docker.md#docker-image).

---

## 🏗️ What `./dev.py docker build` Does {: #docker-build-steps }

`cmd_docker_build()` checks that `.env` exists, then `_docker_ensure_assets_built()` prepares what the image copies
from the host, then `docker build` runs:

```mermaid
flowchart LR
    V[1. Freeze version] --> C[2. Resource cache]
    C --> F[3. Frontend]
    F --> D[4. Docs]
    D --> R[5. requirements.txt]
    R --> W[6. VERSION file]
    W --> B[docker build]
```

1. **Version**: `get_git_version()`, asked once before any other step, so that a step writing a tracked file cannot
   turn it into `-dirty`. It is `LF_APP_VERSION` when set, `git describe` otherwise. The `VERSION` file of an earlier
   build is deleted first, so a checkout where git cannot answer gets `unknown`, not the old value.
2. **Resource cache**: `scripts/update_js_cache.py`, strict (see [The resource cache](#resource-cache) below).
3. **Frontend**: rebuilt in production mode when needed (see [When the frontend is rebuilt](#frontend-rebuild)).
4. **Documentation**: `mkdocs build` when its last build did not finish (stopped, killed or failed), or when a `.md`
   under `mkdocs_src/docs/` is newer than it. `dev.py` writes `mkdocs_src/.site-whole` only after a build that ended
   with 0; `dev.py server` reads the same file.
5. **`requirements.txt`**: regenerated with `pipenv requirements` when missing or older than `Pipfile.lock`.
6. **`VERSION`**: the frozen version, written into a file, since the image has no `.git/`.

The frontend bundle and `VERSION` carry the same frozen version (see
[Version Stamps → Local image builds](docs/release-pipeline/version-stamps.md#local-image-builds)): the sidebar (the bundle's
version) and Settings → About (`GET /api/v1/system/info`, the backend's) show the same one in the image.

**The `docker build` call:**

```bash
docker build -t librefolio:<version> -t librefolio:latest --build-arg UID=<uid> --build-arg GID=<gid> .
```

- `<version>` comes from `_get_docker_tag()`, which reads the `VERSION` file the steps above wrote; only when it is
  missing or empty does it compute the version afresh with `get_git_version()`.
- UID and GID are those of the user running the command (`os.getuid()`, `os.getgid()`); only `docker compose build`
  reads `UID`/`GID` from `.env`.
- `--light` adds `-light` to both tags and `--build-arg DOCS_VARIANT=light`; `--no-cache` is passed through.
- `./dev.py docker rebuild` runs the same build, then `docker compose down` and `docker compose up -d`; a failed
  build leaves the running containers alone.

### 🔄 When the frontend is rebuilt {: #frontend-rebuild }

`_docker_ensure_frontend_built()` rebuilds the frontend in production mode, with `LF_APP_VERSION` set to the frozen
version for that build only, when `_docker_frontend_stale_reason()` gives a reason (shown in the log):

| Reason | When |
|---|---|
| *missing or outdated* | `check_frontend_needs_build()` finds sources newer than `frontend/build/index.html` (files of `frontend/static/` included), or a Tool codegen input, a frontend source or a static file added, removed or renamed since that build ([what it watches](test-walkthrough/front-overview.md#automated-setup)) |
| *not a production build* | `.build-debug` says `1` (a debug build, e.g. from `./dev.py server --test`) or is missing (mode unknown) |
| *built for another version* | `frontend/build/.build-version` does not hold the frozen version |

After its build it writes the version into `.build-version`. Every frontend build empties `frontend/build/`, so the
file exists only when the last build was made for an image:

- a build from `./dev.py front build`, a server or the test runner is rebuilt once;
- a new commit changes the version, so it rebuilds the bundle even when it touched no frontend file.

The `Dockerfile`'s `frontend` stage checks the result again (`scripts/docker/check_frontend_build.sh`).

---

## 📦 The resource cache {: #resource-cache }

`scripts/update_js_cache.py` caches third-party files so that the app and the guide ask no third party at run time:

| Resource | Where it lands | Used by |
|---|---|---|
| Noto Color Emoji, flags subset only | `frontend/static/fonts/noto-color-emoji/` | The `'LF Flags'` face of `frontend/static/lf-flags.css`, on every non-Apple device (Windows has no flag emoji of its own) |
| Noto COLRv1 without flags, cut to the emoji the app and the guide write | `frontend/static/fonts/lf-emoji/lf-emoji.woff` | The `'LF Emoji'` face of `frontend/static/lf-flags.css` |
| MathJax | `mkdocs_src/docs/javascripts/vendor/` | The guide's formulas |
| Mermaid (`mermaid.min.js`) | `mkdocs_src/docs/javascripts/vendor/` | The guide's diagrams |
| Mermaid's ELK layout (`mermaid-layout-elk`) | `mkdocs_src/docs/javascripts/vendor/` | Diagrams with `layout: elk` in their frontmatter |

- **Pinned**: in `scripts/update_js_cache.py`, Mermaid is an exact version with the SHA-256 of its file, the ELK
  layout an exact npm version checked against its integrity hash, and the `lf-emoji` source font a SHA-256. A download
  that does not match fails and writes nothing, so a cached copy is never replaced by an unreviewed one.
- **Missing**: a resource that cannot be downloaded and has no cached copy fails the build
  (`❌ Resource cache incomplete`). `./dev.py front build` fails only for the resources the frontend ships
  (`--required-for frontend`); `./dev.py server` only warns and falls back to the CDN.
- **By hand**: `./dev.py cache js` refreshes the cache (`--force` to download again, `--only NAME` for one resource).

??? info "How the guide draws a diagram from the cache"

    `mkdocs_src/overrides/main.html` writes the cached Mermaid before Material's bundle, on the pages that have a
    diagram. `javascripts/mermaid-early.js` reads the same pinned file from the CDN when the cache is empty, and
    registers the ELK layout from the site's own copy, then the pinned CDN file; it draws with the default layout
    only if both fail.

    The same lines load the full-screen view of a diagram (`javascripts/diagram-zoom.js`,
    `stylesheets/diagram-zoom.css`):

    - a click, or Enter or Space on the focused diagram, opens it over the page;
    - the wheel or a pinch zooms around the pointer, a drag pans, a double click or `0` fits it, `+` and `-` zoom;
    - Esc or a click outside closes it and gives the focus back to the diagram;
    - its texts follow the page's language (en, it, fr, es).

    Material draws each diagram into a closed shadow root of `div.mermaid`, which no other script can reach, so
    `diagram-zoom.js` replaces `Element.prototype.attachShadow` to open those roots: it must run before Material's
    bundle draws.

!!! warning "A script that must see a diagram's SVG"

    It goes in the template's head, as a classic script before the bundle and only on pages that have a diagram.
    Never in `extra_javascript`: those load after the bundle, when the shadow root is already closed.

---

## 🧪 Test Mode in the Container {: #docker-test-mode }

The image cannot run test mode, and it exposes only the production port `6040`: neither Compose file publishes the
test port. Run test mode from a source checkout on the host instead:

```bash
./dev.py test db populate --force --with-static   # mock data in the test database
./dev.py server --test                            # test server on :6041
```

Then open `http://localhost:6041` and sign in as a test user, for example `e2e_test_user` / `E2eTestPass123!` or
`e2e_test_admin` / `E2eAdminPass123!`.

- The compose stack holds only the host's `PORT` (`${PORT:-6040}`), so the test server can run on the host while the
  stack is up.
- This flow runs on the host, so its test database is `backend/data/test/sqlite/app.db` in the source checkout (from
  `LIBREFOLIO_TEST_DATA_DIR`, default `./backend/data/test`). `./dev.py test db populate --force` deletes and
  recreates it.

??? info "Why the image cannot run test mode"

    - **`test` is not part of the image.** `dev.py` registers a command group only when the directories it needs
      exist (`_has()` in `dev.py`). Without `backend/test_scripts/`, which `.dockerignore` keeps out, `test` stays
      listed but answers *'test' is not available in this installation* and exits with `2`, so `test db populate`
      cannot seed the test database.
    - **The same for other groups**: `i18n` (needs `frontend/scripts/`) and `mkdocs translate` / `translate-validate`
      (need `mkdocs_src/aphra-pipeline/`). `./dev.py test utils dev-cli-image` pins this behaviour on a copy of the
      image's file set.
    - **`server --test` needs a debug frontend build**, while the image ships a production one.
      `auto_build_frontend()` sees the mismatch and rebuilds, and the rebuild stops at its first check: before any
      `npm` call, `cmd_fe_build()` looks in `frontend/node_modules/.bin` for the tools it runs.
    - **The image has no `node_modules` and no Node.js**: `dev.py` stops with *Cannot run the frontend build: the
      frontend dependencies are not installed*, names the missing tools (`openapi-zod-client`, `svelte-check`,
      `vite`) and the fix for a checkout, `cd frontend && npm ci`, which the image cannot run. The server does not
      start.

---

## 🔗 Related

- 📦 **[Host Installation](../admin/host_installation.md)**: Python, Node.js and Pipenv
- 🚦 **[Lint Gates & Code Policy](lint_gates.md)**: the ruff and frontend gates
- 🌐 **[API & Frontend Communication](api/overview.md)**: the OpenAPI client pipeline
- 🔍 **[Test Walkthrough](test-walkthrough/index.md)**: the test runner
