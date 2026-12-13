# 🛡️ Browser protections and API documentation {: #protections-and-api-docs }

## `LIBREFOLIO_FRAME_PROTECTION` {: #librefolio-frame-protection }

Leave it unset on an install of your own. `true` lets only LibreFolio's own pages show it in a frame. See [Frame Protection](../configuration_security/frame_protection.md#frame-protection).

**Default**: `false`.

**`LIBREFOLIO_FRAME_PROTECTION`** not set: dashboards at another address, such as Home Assistant panels, can show LibreFolio in a frame. `true` adds `X-Frame-Options: SAMEORIGIN` and `Content-Security-Policy: frame-ancestors 'self'` to every response.

The three rules `object-src 'none'; base-uri 'self'; form-action 'self'` do not depend on this option: LibreFolio's pages always carry them ([The Content-Security-Policy](../configuration_security/csp.md#csp)).

Valid values: `true` or `false`; `1`/`0`, `yes`/`no` and `on`/`off` too, in any case; any other value stops the server at startup.

## `LIBREFOLIO_CSP_REPORT_ONLY` {: #librefolio-csp-report-only }

Leave it unset on an install of your own. `true` adds a second, wider Content-Security-Policy to the pages of the web app, in report-only mode. See [The Report-Only Policy](../configuration_security/report_only.md#csp-report-only).

**Default**: `false`.

Only the pages of the web app, not the documentation or the API. It blocks nothing: the browser lists in its developer console what that policy would block, without sending a report anywhere. The enforced [Content-Security-Policy](../configuration_security/csp.md#csp) always stays on. Same values as `LIBREFOLIO_FRAME_PROTECTION`.

## `LIBREFOLIO_API_DOCS` {: #librefolio-api-docs }

Leave it unset. `true` serves the API's documentation pages: Swagger UI at `/api/v1/docs`, ReDoc at `/api/v1/redoc`, schema at `/api/v1/openapi.json`.

**Default**: `false`.

**`LIBREFOLIO_API_DOCS`** off: the pages answer `404`, in every profile and with Docker too (an instance in use does not publish the map of its own API).

- **A browser** that opens one of these addresses, another address under `/api/` or a documentation page that does not exist under `/mkdocs/` is taken to the app (`/`).
- **A program** still gets `404` with `{"detail": "Not Found"}`.
- **In the web app**, a page that does not exist takes you back to the page you came from, or to the Dashboard.

`./dev.py server --debug` turns it on; LibreFolio's test runs keep it on. Valid values: `true` or `false`; `1` and `0` too. The pages' own policy: [The Content-Security-Policy](../configuration_security/csp.md#csp).
