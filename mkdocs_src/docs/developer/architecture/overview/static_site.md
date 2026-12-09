# 🌐 Static Site and Browser Caching

The backend serves the web app's build and the documentation itself, from `install_static_site(app)` in
`backend/app/services/platform/static_site.py`, the last call of [Building the App](startup.md#server-startup). Part of
the [System Architecture Overview](index.md).

---

## 🗂️ The Routes {: #static-routes }

`install_static_site()` registers, in this order:

1. the documentation, `/mkdocs`;
2. `/`;
3. the `/_app` chunks, when the frontend build has them;
4. last, the SPA catch-all `GET /{path:path}`.

!!! warning "A GET route added after the catch-all is never reached"

    The catch-all answers every GET path. Register any new GET route before `install_static_site()`.

It first calls `register_served_types()`, so every file goes out with its right MIME type, which `nosniff` requires.
All these responses also carry the [security headers](../security/response-headers.md#response-headers).

---

## 🚧 Paths It Refuses {: #static-confinement }

The catch-all serves the file of `frontend/build/` that the path names, once its `..` segments are resolved
(`/assets/../favicon.png` is served). It answers with the SPA fallback instead — `200.html`, else `index.html` — when:

- the path would leave the build (`confined_path()`);
- the resolved location inside the build has a name starting with `.` (`_hidden_in_build()`): the build's markers
  `.build-debug`, `.build-version` and `.tool-contract-inputs`, the emoji font's `.cache_manifest.json`.

The `/_app` mount and `/mkdocs/{path}` refuse a path with a name starting with `.` too, each with its own 404:

| Route | Check | Answer |
|---|---|---|
| `/_app` mount | The names of the path Starlette hands it, once Starlette has resolved the `..` segments (`/_app/immutable/../.DS_Store` names the build's `_app/.DS_Store`) | 404 as for a missing file |
| `/mkdocs/{path}` | `_hidden_below()`, which `_hidden_in_build()` also uses | The documentation's 404, as for a path leaving `mkdocs_src/site/` |

Tests: `./dev.py test utils static-route-confinement`.

---

## 🗄️ Browser Caching {: #browser-caching }

Each kind of file gets its own `Cache-Control` (`static_site.py`; tests: `./dev.py test services static-cache-policy`).

| Kind | `Cache-Control` | Files |
|---|---|---|
| **Revalidated** | `no-cache, must-revalidate` (`REVALIDATE_HTML`) | Every HTML document — of the web app's build (`index.html`, the SPA fallback `200.html`, `offline.html`) or of `/mkdocs` — and every file of `/_app` outside `/_app/immutable/` (today `env.js` and `version.json`), whose name does not change with its content |
| **Kept for a year** | `public, max-age=31536000, immutable` (`IMMUTABLE_CACHE_CONTROL`) | The chunks under `/_app/immutable/`, whose names change with their content |
| **None** | — | Any other file of the build or of the documentation (icons, fonts, the manifest, style sheets, scripts, images); the browser may keep it by heuristic freshness, from its `Last-Modified` |
| **Private** (outside the static site) | `private, max-age=3600` | Image previews of uploads (`GET /api/v1/uploads/file/{id}?img_preview=WxH`): reused for an hour by the browser, never stored by a shared cache — see [Uploaded Files: Common and Personal](../security/requests-and-errors.md#upload-scope) |

A revalidated document makes the browser check with the server before it reuses its copy, so it picks up a new build
at its next load.

### 🔁 Who answers `304 Not Modified`

- Only the `/_app` mount (`ImmutableStaticFiles`, a `StaticFiles`) answers `304` when the browser's copy is current;
  its `304` keeps the file's `Cache-Control`.
- The other files come from a route's `FileResponse`, which answers no `304`: an HTML document is sent whole each
  time.
