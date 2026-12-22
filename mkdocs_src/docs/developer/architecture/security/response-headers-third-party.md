# 🌍 Third-Party Files: API Docs and PDF Fonts {: #third-party-files }

Two features need files from a third party, jsDelivr, and neither lets the browser fetch them freely: the
[enforced Content-Security-Policy](response-headers.md#managed-headers) keeps `connect-src` at the instance's own
sources.

- **The API's documentation pages** load Swagger UI and ReDoc from jsDelivr, each file pinned by version and by its
  Subresource Integrity hash.
- **The PDF viewer's CJK fonts** are fetched by the server, checked against a list of hashes, and served from the
  instance.

---

## 📚 The API's Documentation Pages {: #api-docs-pages }

Swagger UI and ReDoc (`backend/app/api/api_docs.py`) are off everywhere except where `config.api_docs_enabled()`
holds: `LIBREFOLIO_API_DOCS` (which `./dev.py server --debug` sets) or test mode. Anywhere else the routes are not
registered and answer `404`, `openapi.json` included, so an instance in use publishes no map of its API.

FastAPI's own pages are never used (`main.py` passes `docs_url=None` and `redoc_url=None`): they load
`swagger-ui-dist@5` and `redoc@2` from jsDelivr at a moving version, with no integrity, and start them with an inline
script. LibreFolio's pages:

- **A fixed HTML string**, with no Google Fonts, no third-party favicon, no validator badge.
- **Libraries at an exact version** from `https://cdn.jsdelivr.net`, each `<script>` and `<link>` with its Subresource
  Integrity hash (`integrity="sha384-…"`) and `crossorigin="anonymous"`: the browser refuses a file whose bytes
  changed.
- **No inline script, no inline handler.** The start script is a separate response of the instance
  (`/api/v1/docs/swagger-init.js`, `/api/v1/redoc/redoc-init.js`), reading the schema's address from a
  `data-openapi-url` attribute.
- **The policy**, `api_docs_policy()`: `script-src 'self' https://cdn.jsdelivr.net` (the origin, not the hashes: the
  browser checks the integrity of each tag), `worker-src 'self' blob:` (ReDoc's search worker) and
  `connect-src 'self'` (the schema), with the trio and, with frame protection on, `frame-ancestors 'self'`
  ([The Policy of Each Response](response-headers.md#csp-per-response)). No `'unsafe-inline'`, no `'unsafe-eval'`.
- **Outside the [instance-block](instance-block.md) guard**: they carry the schema and no data.

### 📌 The Pinned Libraries of the API Docs {: #api-docs-libraries }

`api_docs.LIBRARIES` holds the three files the pages load: `SWAGGER_JS` and `SWAGGER_CSS` (`swagger-ui-dist@5.33.1`)
and `REDOC_JS` (`redoc@2.5.4`, the standalone bundle). Each is a `Library(url, integrity)`; the pages are built from
the same constants, and `LIBRARY_ORIGIN` (`https://cdn.jsdelivr.net`) is the only host the policy names. To bump a
version:

1. Change the version in the `url`: an exact one, never a range or a tag such as `@5`.
2. Compute the hash of the file jsDelivr **publishes** at that URL, never of a copy or of the previous version's (in a
   host terminal):

    ```bash
    curl -s https://cdn.jsdelivr.net/npm/swagger-ui-dist@<version>/swagger-ui-bundle.js | openssl dgst -sha384 -binary | base64
    ```

3. Write it as `sha384-<that output>` in the `integrity` of the same `Library`.
4. Check both pages on a `./dev.py server --debug` server, then run `./dev.py test api api-docs`
   (`backend/test_scripts/test_api/test_api_docs.py`).

The test pins the contract of the pages: an exact version, an integrity and `crossorigin` on every external tag, the
only external host, no inline script, the routes out of the schema and `404` when off. A wrong hash is not silent: the
browser refuses the file, the page does not load that library, and the console names the integrity failure.

---

## 🔤 The PDF Viewer's CJK Fonts {: #pdf-fonts }

The PDF preview asks nothing of a third party, and `connect-src` stays `'self'`. The viewer's engine is always the
instance's own copy: when it does not answer, `pdfViewerAssets()` (`frontend/src/lib/features/files/pdfViewerAssets.ts`)
throws, and the preview shows the browser's own PDF viewer (`file-preview-pdf-fallback`) instead of a CDN copy.

The Chinese, Japanese and Korean fallback fonts (`@embedpdf/fonts-jp`, `-kr`, `-sc`, `-tc`) are tens of megabytes
each, too heavy for the image. So the viewer asks the instance for one only when a PDF needs it, and the **server**
fetches it.

```mermaid
flowchart LR
    V[PDF viewer] -->|"GET /files/pdf-fonts/..."| R[Route]
    R --> C{In cache, right size?}
    C -- yes --> F[Serve file]
    C -- no --> J[Fetch from jsDelivr]
    J --> H{sha256 matches?}
    H -- yes --> W[Write, then serve]
    H -- no --> E[502, nothing written]
```

| Part | What it does |
|------|--------------|
| **The route** | `GET /api/v1/files/pdf-fonts/{package}/{file}` (`backend/app/api/v1/pdf_fonts.py`), out of the OpenAPI schema: the viewer's worker reads it, never the generated client |
| **Who may call it** | Signed-in users only (`get_current_user`, `401` without a session): an anonymous caller must not make the instance fetch tens of megabytes |
| **The answer** | `200` is the file as `font/otf`, `Cache-Control: private, max-age=31536000, immutable`. A name not exactly an entry of the list is a `404`. The blocking work runs through `asyncio.to_thread` |
| **The list** | `backend/app/services/files/pdf_font_hashes.json`: the version of the packages and, for each of the 26 files, its package, name, size and sha256 |
| **The source** | One fixed host, `PDF_FONT_SOURCE` (`https://cdn.jsdelivr.net/npm/@embedpdf`, at `<package>@<version>`). Only the listed files are fetched: no name from a request reaches the network |

**The fetch** is `cached_font()` in `backend/app/services/files/pdf_fonts.py`:

- The file is `<cache>/pdf-fonts/<package>/<file>` when it exists with the entry's size: the instance's
  [cache folder](../database/data_directory.md#pdf-font-cache), outside the data directory (`cache_dir()`, through
  `ensure_cache_subdir()`, which checks the folder's owner and permissions).
- Otherwise `fetch_font_bytes()`, the one network call (httpx, no redirects, at most the entry's size), gets it. The
  sha256 is checked **before** anything is written; the file is written under a temporary name in the same folder,
  then renamed.
- One fetch at a time per file: two concurrent requests fetch once.
- The cache folder is not in the backup and LibreFolio never empties it; deleting it only means the fonts are fetched
  again. At every start `remove_legacy_cache()` removes `cache/pdf-fonts/` from the data directory when it finds one,
  and `cache/` when left empty; `cache/` stays a managed path of `validate_test_data_dir()`.

**The failures:**

| Case | Error | Answer |
|------|-------|--------|
| The source cannot be reached, answers other than `200`, or sends more than the entry's size | `PdfFontUnavailable` | `503`, `detail.code` `pdf_font_unavailable`; the PDF shows without those glyphs |
| A file whose hash or size is not the entry's | `PdfFontMismatch` | `502`, `pdf_font_mismatch`; never written, one warning naming package and file |

**Regenerating the list.** It is not written by hand: it is read from the copies the lock installed in
`frontend/node_modules/@embedpdf/fonts-{jp,kr,sc,tc}` (the same files, byte for byte). After updating those packages,
run `node frontend/scripts/pdf-font-hashes.mjs`; with `--check`, `node frontend/scripts/pdf-font-hashes.mjs --check`
exits `1` when the file differs from what it would write, without writing.

The Vitest guard `frontend/src/lib/utils/files/pdfFontHashes.test.ts` does the same in the unit run: the list equals
the script's output for the installed packages, holds the 26 files of the four packages and no other, and carries
their `package.json` version. A package updated without regenerating the list turns it red, instead of production
refusing every font with a hash mismatch.

Tests: `./dev.py test services pdf-fonts` (`backend/test_scripts/test_services/test_pdf_fonts.py`: the list, the
cache, a wrong hash thrown away and logged, the source unreachable, one fetch per file under concurrency, the route's
session, type, cache header and absence from the schema); in the browser `frontend/e2e/files.spec.ts` and
`frontend/e2e/files-pdf-offline.spec.ts` (no request to `cdn.jsdelivr.net`).
