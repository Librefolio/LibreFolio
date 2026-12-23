# 🏷️ Response Headers {: #response-headers }

`SecurityHeadersMiddleware` (`backend/app/services/platform/security_headers.py`), the `security_headers` entry of
`MIDDLEWARE_STACK` (see [Steps and Middleware: the Contract](../overview/startup.md#lifecycle-contract)), adds the security
headers to every HTTP response of the app: API answers, the web app, the documentation and the files, compressed or
not, errors included. The module's docstring is the reference.

| Header | Value | Added to | Why |
|--------|-------|----------|-----|
| `X-Content-Type-Options` | `nosniff` | Every response (`ALWAYS_HEADERS`) | The browser uses the type the server sends and never guesses another: no file, an upload included, is sniffed into a script or a page |
| `Referrer-Policy` | `strict-origin-when-cross-origin` | Every response (`ALWAYS_HEADERS`) | Another site learns at most the origin of a page, never its path or query |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=(), payment=(), usb=()` | Every response (`ALWAYS_HEADERS`) | No page, nor a frame in it, can use the camera, microphone, location, payment or USB. A file input, such as a photo upload from a phone, does not depend on it; fullscreen and copying are not restricted |
| `Content-Security-Policy` | Depends on the response | Every document, every script of the build, every response with frame protection on (the default) | Blocks scripts the app did not send, plugin content, a foreign `<base>` or form target: [The Content-Security-Policy](#managed-headers) |
| `X-Frame-Options` | `SAMEORIGIN` | Every response, with `LIBREFOLIO_FRAME_PROTECTION` on and no `LIBREFOLIO_FRAME_ANCESTORS` | Only the app's own pages may frame it |
| `Content-Security-Policy-Report-Only` | `CSP_REPORT_ONLY_POLICY` | The web app's pages, with `LIBREFOLIO_CSP_REPORT_ONLY` on | Lists in the console what the full policy would block: [The Report-Only Policy](#csp-report-only-policy) |
| `X-Request-Id` | The request's id | Every response, by `RequestIdMiddleware` | Not a security header: ties a response to its log lines ([Request Logs](logs-and-output.md#request-logs)) |

---

## 🧩 How the Headers Are Added {: #headers-added }

- **A header the route set is kept.** The middleware adds a header only when the response has none of that name, in
  any case. A route's `Referrer-Policy: no-referrer` stays. The `nosniff` that the upload routes
  (`backend/app/api/v1/uploads.py`: the text preview and `serve_file()`) and the broker report download
  (`backend/app/api/v1/brokers/files.py`) set themselves is not repeated.
- **Names are compared whole, never by prefix.** `content-security-policy` is a prefix of
  `content-security-policy-report-only`: a prefix check would let a route's report-only policy suppress the enforced
  one, or the reverse. A route that sets its own `X-Frame-Options`, `Content-Security-Policy` or
  `Content-Security-Policy-Report-Only` keeps it alone; the middleware still adds the others.
- **Other scopes pass untouched**: WebSocket and lifespan.
- **`X-Request-Id`**: `RequestIdMiddleware`, the `request_id` entry right outside this one, adds it, so the 500 this
  middleware sends carries it too. An `X-Request-Id` the app set itself is kept, never repeated.

### 💥 The 500 of an Unhandled Exception {: #headers-on-500 }

Starlette answers an unhandled exception from `ServerErrorMiddleware`, which sits outside every middleware of the
stack, so its 500 would go out without the headers. So, when a request raises before its response has started:

1. The middleware sends the 500 itself, with the headers of every response, as JSON:
   `{"detail": "Internal Server Error", "request_id": …, "error_type": …}`
   ([Error Answers](error-answers.md#error-answers)).
2. The exception reaches the request's log once: as *Unhandled error*, unless that log has it already, or as a short
   line when another request's log has it.
3. The middleware re-raises it. `ServerErrorMiddleware` finds the response started and sends nothing, and uvicorn's
   own line for the exception is dropped ([Request Logs](logs-and-output.md#request-logs)).

---

## 📄 A Type for Every File Served {: #served-types }

With `nosniff`, a script or a style sheet sent with a type that is not its own is refused, so every file the app
serves must carry its right type.

- `FileResponse` (the `/_app` mount, the SPA catch-all, `/mkdocs`) and the plugin-asset route (`/uploads/plugin/…`)
  take the type from `mimetypes`, with `application/octet-stream` for a name it does not know.
- `mimetypes` reads Python's own table, which has no type for the fonts or `.map`, then the system's `mime.types`
  files, which a slim image such as the runtime `python:3.13-slim` does not have.
- `register_served_types()`, which `install_static_site()` calls, adds `SERVED_TYPES` (JavaScript, CSS, JSON and source
  maps, the web manifest, WebAssembly, SVG, the fonts) to `mimetypes` for the whole process. These extensions get the
  same type on every machine.

---

## 🛡️ The Content-Security-Policy and Frame Protection {: #managed-headers }

The Content-Security-Policy is **always enforced**, in every profile, with no switch: each directive is opened only
where it is truly needed. Two `bool` switches of `Settings` add to it (see [Settings System](../settings/index.md)):
`LIBREFOLIO_FRAME_PROTECTION`, `True` in the code, and `LIBREFOLIO_CSP_REPORT_ONLY`, `False` in the code and `True` in
`PROFILE_DEFAULTS["managed"]`.

| Switch | Adds | Managed profile check when off |
|--------|------|--------------------------------|
| `LIBREFOLIO_FRAME_PROTECTION` | `frame-ancestors 'self'` and `X-Frame-Options: SAMEORIGIN` on every response; with `LIBREFOLIO_FRAME_ANCESTORS`, `'self'` and the listed origins and no `X-Frame-Options` | `platform.frame_protection`, a `warning` |
| `LIBREFOLIO_CSP_REPORT_ONLY` | [The report-only policy](#csp-report-only-policy) on the web app's pages | `platform.csp_report_only`, an `info` |

Each switch can be set on its own, in either profile; a value set in the environment or in `.env` wins over the
profile. The checks are [configuration checks](configuration-checks.md#configuration-checks); the enforced policy has
none, since it cannot be off. For administrators: «The Content-Security-Policy» in
[Configuration](../../../admin/configuration_security/csp.md#csp).

### 🗂️ The Policy of Each Response {: #csp-per-response }

One `Content-Security-Policy` field per response, never two. The middleware picks it at `http.response.start`, from
the status, the path and the type:

```mermaid
flowchart TD
    R[Response] --> S{304?}
    S -- yes --> N[No policy]
    S -- no --> P{"text/html, outside /mkdocs and /api"}
    P -- yes --> W[Web app page policy]
    P -- no --> J{"JavaScript under /_app/"}
    J -- yes --> K["worker_policy()"]
    J -- no --> D{"/api/v1/docs or /redoc, text/html"}
    D -- yes --> A["api_docs_policy()"]
    D -- no --> X{Document type?}
    X -- yes --> T[The trio]
    X -- no --> F[frame-ancestors only, if protected]
```

| Response | Enforced directives | Constant |
|----------|---------------------|----------|
| A document (`_is_document()`), not a PDF | `object-src 'none'; base-uri 'self'; form-action 'self'` (the trio) | `DOCUMENT_DIRECTIVES` |
| An SVG icon of `GET /api/v1/icons/{token}` | The route's own, `default-src 'none'; style-src 'unsafe-inline'; sandbox`, in place of the middleware's: no `frame-ancestors` in it (`X-Frame-Options` is added as on any response) | `SVG_POLICY` (`backend/app/api/v1/icons.py`) |
| A page of the web app (`_is_web_app_page()`) | The trio, plus `script-src 'self' 'wasm-unsafe-eval' 'report-sample'` with the build's hashes; `worker-src 'self' blob:`; `connect-src` (below) | `WEB_APP_SCRIPT_SRC`, `WEB_APP_WORKER_SRC`, `web_app_policy()`, `connect_sources()` |
| A script of the build (`_is_app_script()`) | `script-src 'self'`; `connect-src` as the pages; `worker-src 'self' blob:; object-src 'none'; base-uri 'self'` ([below](#csp-worker-scripts)) | `SCRIPT_MEDIA_TYPES`, `APP_ASSETS_PREFIX`, `worker_policy()` |
| [Swagger UI and ReDoc](response-headers-third-party.md#api-docs-pages), where they are on | The trio, plus `script-src 'self' https://cdn.jsdelivr.net`; `worker-src 'self' blob:`; `connect-src 'self'` | `API_DOCS_PAGES`, `api_docs_policy()`, `WEB_APP_WORKER_SRC` |
| Every response, with `LIBREFOLIO_FRAME_PROTECTION` on | `frame-ancestors 'self'` first, then the listed origins; with no list, the `X-Frame-Options: SAMEORIGIN` header too | `FRAME_ANCESTORS`, `Settings.frame_ancestor_origins` |
| A non-document, frame protection off | No policy | |

How the type is read:

- `_media_type()` takes the first `content-type`, the part before `;`, stripped and lower case (`""` when there is
  none).
- `_is_document()` holds when that type is in `DOCUMENT_MEDIA_TYPES` (`text/html`, `application/xhtml+xml`,
  `image/svg+xml`, `application/xml`, `text/xml`) or ends with `+xml`.
- `_is_web_app_page()` wants exactly `text/html` and a path outside `/mkdocs` (bare or `/mkdocs/…`) and `/api` (bare
  or `/api/…`). The middleware is outside GZip, so a compressed page still says `text/html`.
- `_is_app_script()` wants `text/javascript` or `application/javascript` and a path under `/_app/`.
- The API docs check is by path (`API_DOCS_PAGES`: `/api/v1/docs` and `/api/v1/redoc`, whole) and by type
  (`text/html` exactly), after the web-app and `/_app/` checks.

What gets only the trio (and `frame-ancestors`), with no `script-src`: the documentation (`/mkdocs`), a separate site
this policy does not describe; the HTML 404 for an unknown API path; any non-HTML document. The start scripts of the
API docs (`text/javascript`, outside `/_app/`) and `openapi.json` keep the plain headers, with no policy.

The API's documentation pages and the PDF viewer's fonts, which need files from jsDelivr, are in
[Third-Party Files](response-headers-third-party.md).

**Never in the middleware's enforced header**: `default-src`, `style-src`, `img-src`, `font-src`, `frame-src`. Styles,
images, fonts and frames stay free: an icon the instance has no copy of is a redirect to its own site, and the preview
of an address being typed loads it directly. Whether another page may frame the app (a Home
Assistant web page) is frame protection and its list of origins alone.

### 🎯 What Each Directive Is For {: #csp-directives }

- **The trio on every document**: no plugin content (`<object>`, `<embed>`), no injected `<base>` sending relative URLs
  elsewhere, no form sending its data to another site. LibreFolio uses none of them.
- **Not a PDF.** Chromium shows an inline PDF with a viewer it treats as a plugin, which `object-src 'none'` on the
  PDF's own answer could stop. A user's SVG or XML never comes inline as a document (an upload of a type outside
  `INLINE_SAFE_MEDIA_TYPES` is an attachment, its text preview is `text/plain`): the document types are defence in
  depth.
- **`script-src`** is the core: only the app's own scripts, and an inline script only by its hash.
  `'wasm-unsafe-eval'` lets WebAssembly compile, for the PDF viewer (EmbedPDF's PDFium).
- **`'report-sample'`** puts the first 40 characters of a blocked script or `eval` in the page's own
  `securitypolicyviolation` event. There is no report endpoint, so they never leave the browser; if one is ever
  added, they would.
- **`worker-src 'self' blob:`**: without it workers follow `script-src`, which has no `blob:`, and the PDF viewer's
  workers are blocked.
- **`connect-src`**: the app's origin, and the canonical origin of `LIBREFOLIO_PUBLIC_URL` (`canonical_origin()`,
  `backend/app/utils/runtime/origins.py`: `scheme://host[:port]`, lower case, no default port, the same form as the
  hosting panel's audience).
- **No third party**: no profile names GitHub. The update check is made by the server
  ([Asking GitHub](deployment.md#github-probe)).
- **An unusable `LIBREFOLIO_PUBLIC_URL`** (`env_url()` raises) adds nothing to `connect-src`, logs one warning when the
  middleware is built, and the server keeps serving.
- **Frame protection** (`LIBREFOLIO_FRAME_PROTECTION`, on by default): `frame-ancestors 'self'` in the policy of every
  response, and `X-Frame-Options: SAMEORIGIN` on every response (a `304` included). A page of another origin, such as
  a hosting panel or a dashboard, is refused by the browser unless `LIBREFOLIO_FRAME_ANCESTORS` lists it.
- **The list** (`LIBREFOLIO_FRAME_ANCESTORS`): origins `http(s)://name[:port]`, validated and normalised by
  `Settings`, follow `'self'` in every `frame-ancestors`, the report-only policy's included. `X-Frame-Options` is then
  left out, since it cannot express a list. With the protection off the list has no effect. A frame also needs the
  session cookie, which is `SameSite=Lax`: the parent page must be of the same site.
- **No policy on a `304`.** `self.not_modified_headers` has no `content-security-policy`. A browser freshens the
  response it cached with the header fields of a `304` (RFC 9111 §4.3.4), and Starlette's `NotModifiedResponse`
  (`StaticFiles`, the `/_app` mount) has no `Content-Type`: a policy on it would replace the cached document's
  (checked in Chromium 149).
- **The `304` keeps the rest**: `X-Frame-Options`, `nosniff`, `Referrer-Policy` and `Permissions-Policy`.
  `FileResponse` (the pages, the documentation) never answers `304`, so the guard is latent there.

### 👷 The Policy of a Worker Script {: #csp-worker-scripts }

A browser applies the `Content-Security-Policy` of a *script response* only to a worker it starts from that URL, and
ignores it on any other script. So every JavaScript file of the build (`/_app/…`) carries `worker_policy()`:

| Directive | Why |
|-----------|-----|
| `script-src 'self'` | The worker loads the build's own modules and nothing else |
| `connect-src` | The same sources as the pages |
| `worker-src 'self' blob:` | A worker may start workers from the build or a blob |
| `object-src 'none'`, `base-uri 'self'` | As on every document |
| `frame-ancestors` | First, when frame protection is on: `'self'` and the listed origins |

- **Left out**: `default-src`, `'unsafe-inline'`, `'unsafe-eval'` and `'wasm-unsafe-eval'`. The only worker started
  from a URL, `priceProcessing.worker`, compiles no WebAssembly.
- **The PDF engine's worker** starts from a `blob:` URL and keeps the policy of the page that started it.
- **Not on** a `304`, nor on JavaScript outside `/_app/` (plugin assets, `/mkdocs`). A header the route set is kept.

### 🔄 The Hashes Follow the Build {: #csp-build-hashes }

`spa_inline_script_hashes(build_dir)` (`backend/app/services/platform/static_site.py`) reads every top-level `*.html`
of `frontend/build/` (`index.html`, `200.html`, `offline.html`; never a hidden one). It gives the source expression
`'sha256-<base64>'` of every `<script>` without `src`, whatever its `type`: its text with the line ends the HTML parser
leaves (CR LF and a lone CR become LF), UTF-8, each once, sorted.

SvelteKit has no `csp` option here and adds no nonce, and its start script names the build's own chunks, so its hash
changes with every build. `_BuildScriptHashes`, a cache of the middleware, keeps the hashes of the build as it is:

- **The signature** of the build is `(name, st_mtime_ns, st_size)` of every `*.html` directly in
  `static_site.FRONTEND_BUILD_DIR` whose name does not start with `.`, sorted. One `stat` per page, paid by web-app
  HTML responses only (never an asset, an API answer or `/mkdocs`).
- **The same signature** as last time: no page is read again. `static_site.spa_inline_script_hashes` is looked up as a
  module attribute at each miss, so a test can count its calls.
- **A changed signature**: the hashes are recomputed and used from that response on, in the enforced header and in the
  report-only one.
- **A page of the last good signature missing** (the build being written): the last good hashes stay, and the next
  web-app response checks again. No build, ever: no hash, just `'self'`.
- **Off the event loop.** The build is read through `asyncio.to_thread`, one read at a time. When it cannot be hashed,
  the page gets no hash (its inline scripts are blocked, never allowed) and one warning is logged.

So a new frontend build needs **no restart**. What is read once, when the middleware is built, are the settings: frame
protection, report-only, the profile and `LIBREFOLIO_PUBLIC_URL`. Starlette builds the stack lazily at the app's first
ASGI call; a change of any of them takes a restart.

### 🕵️ A Script Nobody Sent {: #csp-injected-script }

A proxy that injects a script (Cloudflare's Rocket Loader or automatic Web Analytics, an Nginx `sub_filter`), a CDN or
a browser extension is blocked: a `script-src-elem` violation. It is made visible where an administrator looks, and
nowhere else (`frontend/src/lib/features/security/cspNotice.ts`):

1. **Collected early.** `frontend/src/app.html` has, after the anti-FOUC script, a second block in its own `try`. It
   fills `window.__lfCspViolations` from `securitypolicyviolation` events with `disposition === 'enforce'`, before any
   bundle loads.
2. **Drained.** `startCspNotice()` drains it, listens for the next ones and, where the browser has one, a
   `ReportingObserver` with `{types: ['csp-violation'], buffered: true}`.
3. **Filtered.** `KNOWN_CSP_VIOLATIONS` are never reported: cheetah-grid's probe of the global object, `script-src`,
   `eval`, sample `(function anonymous(\n) {\nreturn this\n})` (the same entry as
   [the E2E baseline](../../test-walkthrough/e2e.md#csp-baseline)'s `cheetah-grid-global-probe`).
4. **Logged.** Anything else enforced gives one `console.error` per page load, `LibreFolio blocked a script it did not
   send (<origin, inline or eval>): a proxy, a CDN or a browser extension adds it. Guide:
   <origin>/mkdocs/admin/configuration_security/#csp`.
5. **Stored.** Its source is added once to `sessionStorage['librefolio-csp-blocked']`, a JSON array of distinct
   strings; storage failures are swallowed.
6. **Shown.** The Security tab's browser check `platform.blockedScript` (`securityFindings.ts`, guide entry in
   `checkGuides.json`) is a warning while that array holds a source.

No request of any kind, no report endpoint. The report-only policy's violations (the managed profile's wider policy)
are not its business.

### 📋 The Report-Only Policy {: #csp-report-only-policy }

`LIBREFOLIO_CSP_REPORT_ONLY` adds, on the web app's pages only, `Content-Security-Policy-Report-Only:
CSP_REPORT_ONLY_POLICY`: the whole policy the app aims at. It blocks nothing: the browser lists each violation in its
console. There is no `report-uri`, `report-to`, `Report-To` or `Reporting-Endpoints`.

| Directive | Sources | Why |
|-----------|---------|-----|
| `default-src` | `'self'` | Every fetch directive the policy does not name falls back to the app's own origin |
| `script-src` | As enforced | Script files from the app's origin, an inline script only by its hash |
| `style-src` | `'self' 'unsafe-inline'` | The app's inline styles are allowed |
| `img-src` | `'self' data: blob: https:` | Images from any HTTPS address: an icon without a copy on the instance redirects to its site, and a typed address is previewed from it |
| `font-src` | `'self' data:` | Fonts from the app's origin, or inlined as `data:` URLs |
| `connect-src` | As enforced | `fetch`, XHR and WebSockets |
| `worker-src` | `'self' blob:` | Workers, the service worker included |
| `frame-src` | `'self' blob:` | The app's frames show its own pages or a `blob:` URL |
| `object-src`, `base-uri`, `form-action` | The trio | As enforced |
| `frame-ancestors` | `'self'` and the listed origins | As frame protection |

- **Same hashes and sources.** `report_only_policy()` adds the enforced `script-src` hashes and `connect-src`
  sources.
- **Left out on purpose**: the documentation, Swagger UI and ReDoc, the 404 of an unknown API path, every other
  document, and every response that is not a document.

The inline scripts of the build's pages are all covered by their hashes:

- the script of `frontend/src/app.html`: theme before the first paint, the PWA install prompt, the service worker;
- the start script SvelteKit writes into `index.html` and `200.html`, a different one in each;
- the script of `frontend/static/offline.html`, whose retry button listens through `addEventListener`, not an inline
  `onclick`: an inline handler falls under `script-src-attr`, which no hash covers.

The [E2E baseline](../../test-walkthrough/e2e.md#csp-baseline) holds only cheetah-grid's `eval`: the address check
is an image ([below](#csp-address-probe)) and needs no `fetch`.

---

## 📷 The Address Check Is an Image {: #csp-address-probe }

Under an enforced `connect-src`, a `fetch` of the [address check](address-probe.md#address-probe) to the address the
administrator typed would be blocked for any other origin. So the check loads an image: `img-src` is not enforced,
and a page reads an image's size from any origin without CORS.

- **The route**: `GET /api/v1/auth/address-probe.png?nonce=…` (`answer_address_probe_image`,
  `backend/app/api/v1/address_probe_image.py`, a router of its own, out of `auth.py`). Public, `Cache-Control:
  no-store`.
- **The answer**: `200` `image/png` either way, **1×1** when `verify_probe_nonce()` holds and **2×1** otherwise.
- **Out of the OpenAPI schema** (`include_in_schema=False`): an `<img>` reads it, never the generated client. The JSON
  route stays, for `curl`.
- **On a blocked instance**: neither route is in `ALLOWED_WHEN_BLOCKED`. The image gets the guard's `401`, which the
  page reads as *unverifiable*.

---

## 🧪 Tests {: #response-headers-tests }

| Command | What it checks |
|---------|----------------|
| `./dev.py test services managed-headers` | `backend/test_scripts/test_services/test_managed_headers.py` (list below) |
| `./dev.py test services security-headers` | `nosniff`, `Referrer-Policy` and `Permissions-Policy` once on every response, a route's own header kept, the 500 of an exception |
| `./dev.py test api address-probe-image` | `backend/test_scripts/test_api/test_address_probe_image.py` |
| `./dev.py test utils nosniff-content-types` | The type of every extension of `frontend/build/` and `mkdocs_src/site/` |
| `./dev.py test front-utility csp-collector` | `frontend/e2e/layout/csp-collector.spec.ts`: the real app under the enforced policy |
| `./dev.py test front-utility page-policy` | `frontend/e2e/layout/page-policy.spec.ts`: the app and the documentation need nothing the trio forbids |

`test_managed_headers.py` covers:

- the enforced header per response type and profile, each directive once, never `default-src`, `style-src`,
  `img-src`, `font-src` or `frame-src`;
- `connect-src` with the public origin and GitHub per profile; an invalid public URL adding nothing;
- the report-only policy on the web app's HTML only; a `304` without a policy; a route's own header kept;
- the hashes per signature: a build changed or being written after the middleware was built, no page read again with
  the same signature, no build, only web-app HTML looking at the build;
- the settings read when the middleware is built, never per request.

The **CSP collector** spec runs whichever profile the test server has, self-hosted or managed. It checks a web-app page's header against the
table above, computed from the spec's own reading of the build; a `/mkdocs` page getting the trio only; and an inline
script injected by `page.route` blocked (not run, an enforced `script-src-elem` violation, and the console line of the
notice). See [CSP Collector](../../test-walkthrough/front-utility.md#csp-collector).

The **page-policy** spec runs controls first, each refused: an injected `<object>` typed `application/pdf` (an untyped
image `<object>` is fetched with no `object-src` check in Chromium 149), a `<base>` aimed at another origin, and a form
posted to another origin.
