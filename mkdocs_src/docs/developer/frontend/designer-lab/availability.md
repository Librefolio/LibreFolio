# 🚦 Availability: Debug Builds Only

The Lab ships only in debug builds, stays idle in every browser context that never opened it, and a release build
fails if any of its code slips in.

---

## 🔀 The Build Switch

`__LF_DESIGNER_LAB__` is a constant replaced at build time (`define` in `frontend/vite.config.ts`, declared in
`src/app.d.ts`). Its value comes from `designerLabEnabled()` in `frontend/scripts/designer-lab/vite-plugin.mjs`:

| Build | `__LF_DESIGNER_LAB__` |
|:--|:--|
| `VITE_DEBUG=true`: `npm run build:debug`, `./dev.py front build --debug` | `true` |
| `vite build --mode development` | `true` |
| `vite dev` (`npm run dev`) | `true` |
| `npm run build`, `./dev.py front build` (release) | `false` |
| `LF_DESIGNER_LAB=1` or `LF_DESIGNER_LAB=0` in the environment | forced on or off, whatever the build |

`LF_DESIGNER_LAB=0` gives a debug build without the Lab, to compare two gallery captures with and without it.

The value is a literal, so a release build turns every `if (__LF_DESIGNER_LAB__)` into `if (false)`: Rollup drops the
branch **and the dynamic `import()` inside it**, and no Lab chunk is emitted. Three places import the Lab inside such
a branch:

| File | What the branch does |
|:--|:--|
| `src/routes/+layout.svelte` (`onMount`) | Imports and starts the Lab client, on every page |
| `src/routes/designer-lab/+page.ts` | `load()` answers `error(404)` when the switch is off |
| `src/routes/designer-lab/+page.svelte` | Imports `DesignerLab.svelte` in `onMount` |

```ts
// src/routes/+layout.svelte — onMount
if (__LF_DESIGNER_LAB__) import('$lib/dev/designer-lab/client').then((lab) => lab.start()).catch(() => {});
```

A fourth branch, in `src/lib/theme/chartCategories.ts`, imports nothing: it asks the published hook for an edited
category colour, and a release build drops it too ([Chart Categories](chart-categories.md#chart-categories)).

---

## 🧪 Test Server, E2E and Gallery {: #neutrality }

`./dev.py server --test` always builds and serves the **debug** bundle (`--test` forces debug mode;
`frontend/build/.build-debug` records the mode of the last build). So every E2E run and every gallery capture loads the
Lab client, and must stay identical as long as nobody uses the Lab. They do, because where the Lab was never opened
(every gallery context, every E2E context but the Lab's own specs) the client stays idle:

- it publishes its [debug hook](engines.md#debug-hook) and adds one `storage` listener, and nothing else: no engine,
  no picker, no stylesheet, variable or chart touched. The hook's `categoryColor` answers nothing, so the charts keep
  their tables' colours;
- the Alt+Shift+D shortcut adds a `keydown` listener only in a browser where the Lab has been opened
  (`lf-designer-lab/seen`, written by the Lab page);
- the engines and the picker are dynamic imports, separate chunks loaded the first time a state with an effect, or a
  pick request, appears.

The client chunk is a few KB; the picker (with the test-id index) and the engines are reached only through dynamic
imports.

---

## 🛡️ Release Builds {: #release-builds }

- `/designer-lab` keeps only a stub. The backend's SPA fallback answers the URL with `200.html` (HTTP 200), then
  `+page.ts` throws the 404 and the client renders `+error.svelte`.
- The Vite plugin guards a build without the Lab:
    - `generateBundle` **fails the build** when an emitted file contains the marker `lf-designer-lab`, and names the
      files. The Lab's code carries the marker in its storage keys, the ids of the styles it injects, its cascade layer
      and its dev-server event;
    - `load` fails the build if anything imports `virtual:lf-color-catalog` or `virtual:lf-testid-index`.
- The static side of the guard is the gate `designerLabImports.gate.test.ts` ([Tests and Gates](developer-notes.md#tests-and-gates)).

!!! warning "Import the Lab only inside a branch"

    Every import of `$lib/dev/designer-lab` must be a dynamic `import()` inside an `if (__LF_DESIGNER_LAB__)` branch.
    A static import would carry Lab code into the release bundle; the marker guard stops `./dev.py front build` when
    that code holds the marker, as the client's store, the engines and the page do.

---

## 🔓 No Login

The route sits outside the `(app)` group: no login and no app shell. The Lab calls no API: it reads the catalogue
bundled with the build and the state saved in the browser. The app in the other tabs asks for its login as usual.

---

## 🎨 Opening It for a Designer

`scripts/visual_review/designer_live.sh` starts a test server for a designer's review on its own lane: port **6160**,
data in `/tmp/librefolio-color-review`, copied from the latest gallery run. It listens on `0.0.0.0`, so a designer on
the same network can reach it. Run it from the repository root on the host:

```bash
# In a linked worktree, reuse the main venv: the script refuses to start without it
export PIPENV_CUSTOM_VENV_NAME=<main venv name>
scripts/visual_review/designer_live.sh
```

- The Lab: `http://<this-machine>:6160/designer-lab`.
- The app, in other tabs: `http://<this-machine>:6160`, logged in with the E2E admin user the script prints.
- Options: `--refresh` (copy the data again), `--port`, `--data-dir`, `--from` (source lane) and `--from-port`. There
  is no `--debug`: `--test` already serves the debug build.

`./dev.py server` lists `http://localhost:<port>/designer-lab` among its «Available endpoints» whenever the build it
serves holds the Lab's [marker](#release-builds) (a `--test` or `--debug` build). `./dev.py front dev` (port 5173)
prints it too, unless `LF_DESIGNER_LAB=0`.

!!! tip "One address for every tab"

    The state and the picker's messages live in `localStorage` and travel through the `storage` event, both scoped
    to one origin. `http://localhost:6160` and `http://192.168.1.20:6160` are two origins that share nothing: open the
    Lab and the app with the same host name.

---

## 🔁 Rebuilds

The switch, the catalogue and the test-id index are fixed when the bundle is built. `dev.py` decides whether to
rebuild from the timestamps of `frontend/src` and a few config files: it sees neither `frontend/scripts/` nor an
environment variable. After changing the scanner, the plugin or `LF_DESIGNER_LAB`, force a rebuild
(`./dev.py server --test --rebuild`, or `./dev.py front build --debug`).
