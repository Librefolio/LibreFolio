# 📜 Logs and Output

What LibreFolio writes out — HTML in the browser, spreadsheet files, server log lines, browser console lines — never
runs a user's text and never leaks a credential or a user's data.

## 🧼 Output Escaping {: #output-escaping }

User- and provider-supplied text — asset, broker, and file names, notes, currency codes, icon URLs — is rendered as
text in tables, chart tooltips, notifications, and validation messages. It never reaches `{@html}`, `innerHTML`, or a
hand-built HTML string unescaped.

Svelte already escapes a plain `{expression}`. The risk lies wherever the frontend renders a string as markup, and each
of those places has one rule:

| Where markup is rendered | Rule | Helper |
|--------------------------|------|--------|
| Hand-built HTML strings: `html` table cells (rendered by `DataTable` with `{@html}`), ECharts tooltip formatters, validation-message parameters | Escape every user or provider value where it is interpolated | `escapeHtml` (`frontend/src/lib/utils/core/escapeHtml.ts`) |
| `{@html}` sinks fed from many places: toasts (`ToastContainer.svelte`), `Tooltip.svelte`, the transaction modals and result banner | Sanitize the whole string at the sink (below) | `sanitizeHtml` (`frontend/src/lib/utils/core/sanitizeHtml.ts`) |
| PAC planner explanations shown as tooltip HTML | Escape the text first, then add only the line breaks and bullet lists the helper itself produces | `tipHtml` (`frontend/src/lib/features/tools/pac-allocator/planner/shared/tipHtml.ts`) |

- **`sanitizeHtml`** runs DOMPurify, which keeps the markup those strings are made of and drops event-handler
  attributes, `<script>`, and `javascript:` URLs.
- **`escapeHtml`** escapes `&`, `<`, `>`, `"`, and `'`, so its output is safe both as text and inside a single- or
  double-quoted attribute.
- **Not for attributes:** the `escapeHtml` exported by `$lib/utils/inlineMath` leaves the apostrophe alone on purpose,
  because its output feeds KaTeX, where `f'(x)` is prime notation.

!!! warning "A raw name in an `html` cell runs in every user's browser"

    The backend stores any string as an asset name, and assets are global. A name with markup interpolated raw into an
    `html` cell, which `DataTable` renders with `{@html}`, would run as script for every user who opens the asset
    list, the administrator included. Other `html` cells, chart tooltips, toasts and validation messages carry the
    same risk: hence the three rules above and the gates below.

### 🚧 The Gates {: #output-escaping-gates }

Three source gates keep the rules in force. The first two run in `./dev.py test front-utility core-unit`, the third in
`./dev.py test front-portfolio chart-safety-unit`.

| Gate | Fails when |
|------|------------|
| `frontend/src/htmlInterpolation.gate.test.ts` | A user or provider text field reaches an HTML template, in any non-test `.svelte` or `.ts` file under `frontend/src`, without passing through `escapeHtml(…)` |
| `frontend/src/htmlSink.gate.test.ts` | A `{@html X}` in a non-test `.svelte` file is neither a `sanitizeHtml(…)` call nor an entry of its reviewed list, which records a reason for each sink; or an entry matches no sink |
| `frontend/src/lib/utils/core/escapeHtml.single.test.ts` | A non-test `.svelte` or `.ts` file under `frontend/src` holds an HTML escaper of its own (`&` mapped to `&amp;`) outside `escapeHtml.ts` |

- **Local escapers are refused.** The first gate does not accept `esc(…)` and the like, because they leave `"`
  unescaped.
- **One exemption.** The third gate exempts `inlineMath.ts`, the KaTeX variant above, and fails when an exempt file holds
  no copy (see [Tooltip HTML](../../frontend/components/charts/text-and-tooltips.md#chart-tooltip-escaping)).
- **What no gate sees:** a raw `innerHTML` assignment that involves no template. Do not write one.
- **In a real browser.** `./dev.py test front-asset asset-name-xss` (`frontend/e2e/assets/asset-name-xss.spec.ts`)
  creates, through the API, an asset whose name and icon URL carry markup, and checks that the table and card views of
  `/assets` show it as text and run nothing.

### 📊 Spreadsheet Exports {: #csv-formula-escaping }

A file opened in a spreadsheet is an output too. The CSV series exports of `/api/v1/backup`
(`GET /backup/asset/{asset_id}/prices` and `…/events`, `GET /backup/fx/{base}/{quote}/rates`), written by
`series_export.stream_rows_as_csv`, guard against OWASP «CSV injection»:

- **The rule.** A text cell that starts, after any apostrophes, with `=`, `+`, `-`, `@`, a tab or a carriage return gets
  one more leading apostrophe (`'`). Excel, LibreOffice and Google Sheets then show it as text and never run it as a
  formula.
- **Left alone:** a plain number (`-1.5`, `+2`, `-1E+2`), and the JSON exports.
- **An exact round trip.** Since apostrophes already there are counted, the events import drops exactly one from
  `notes` (`unescapeFormulaText`, [Data Editor](../../frontend/components/core-ui/data-editor.md)).

!!! example "A note that looks like a formula"

    A note `=SUM(A1)` exports as `'=SUM(A1)` and imports back as `=SUM(A1)`. A note `'=X` exports as `''=X` and
    imports back as `'=X`.

Tests: `backend/test_scripts/test_services/test_series_export_csv.py`.

## 📜 Request Logs {: #request-logs }

uvicorn writes one line per request, with its path and query string: HTTP requests on the `uvicorn.access` logger,
WebSocket handshakes on `uvicorn.error`. A credential in a query string would reach that line in clear.

- **The filter.** `configure_logging()` (`backend/app/logging_config.py`) adds a filter to both loggers. It replaces
  with `***` the value of every credential-like query parameter, so the log stays on everywhere.
- **Which names.** One named exactly `code`, or whose name holds `token`, `ticket`, `secret`, `password`, `passwd`,
  `api_key`/`apikey`/`api-key` or `signature`, in any case, judged on the name percent-decoded as the app reads it.
- **The line keeps its shape.** The filter masks every string argument of the record where it stands.
- **A value is not decoded:** a URL encoded inside another parameter's value is not read.
- **One home.** `mask_query_credentials()` holds the rule.

The filter covers a token typed by hand into a query string. The links the app writes carry their tokens in the URL
fragment, which the browser never sends, and the app's redirects (`?redirect=`, `?returnTo=`) carry a path and query,
never a fragment.

??? info "uvicorn's trace mode is outside the filter"

    uvicorn's own `--log-level trace`, which LibreFolio never passes, logs every ASGI message on `uvicorn.asgi`,
    headers included. It is a debugging mode, not meant for a server with real users.

The lines LibreFolio writes itself are JSON, one object per line, with the message in `event`. Each one names its
request, and a failure is written once.

### 🆔 The Request Id {: #request-id }

`RequestIdMiddleware` (`backend/app/services/platform/request_id.py`), the `request_id` entry of `MIDDLEWARE_STACK`,
sits right inside `activity` and outside `security_headers`. It draws an id for every HTTP request:
`secrets.token_hex(8)`, 16 lowercase hexadecimal characters, nothing derived from the request.

- **Where it is kept.** In `scope["state"]`, where `request.state.request_id` and `request_id_of()` read it.
- **In every log line.** It is bound in structlog's context variables while the request runs. `merge_contextvars` is
  the first processor of `configure_logging()`, so every line LibreFolio's loggers write for the request carries
  `request_id`.
- **In every answer.** Every response gets it back in `X-Request-Id`, the `500` of an exception nobody handled
  included ([Response Headers](response-headers.md#response-headers)); every `5xx` also carries it in its body
  ([Error Answers](error-answers.md#error-answers)).
- **Always the server's.** An `X-Request-Id` sent by the client is ignored. The middleware writes no line itself.

### 1️⃣ A Failure Written Once {: #failure-logged-once }

- **`logger.exception()` writes one line.** structlog's wrapper is `LibreFolioBoundLogger`
  (`backend/app/logging_config.py`). Its `exception()` logs at `ERROR` with `exc_info`: the traceback is rendered once,
  inside the JSON line, under `exception`.
- **A logged exception is marked.** A warning or a higher line written with an exception, or while one is handled,
  marks that exception as reported, when its logger writes that level (`LibreFolioBoundLogger`, `mark_reported()` in
  `backend/app/utils/runtime/errors.py`).
- **Per request.** One exception object can reach several requests, such as the failure of a build they all waited on.
  The mark keeps the `request_id` of each request whose log has a line about it (`None` outside any request), and
  whether such a line carried its traceback.
- **Which request a line names:** the call's keyword, else the logger's bound context, else structlog's context
  variables, where `RequestIdMiddleware` binds it.
- **The whole chain.** A line with `exc_info`, `exception()` included, marks every exception its traceback shows:
  `__cause__`, else a `__context__` that is not suppressed (`mark_traceback_reported()`).

```mermaid
flowchart LR
    A[Line with exception] --> B[mark_reported]
    B --> C{"Safety net<br/>5xx or 500"}
    C -- this request logged it --> D[No line]
    C -- another request logged it --> E[Short line]
    B --> F["_ReportedExceptionFilter<br/>drops the uvicorn copy"]
```

**The safety net** — the `5xx` handler and the `500` of an exception nobody handled — reads the mark. It writes nothing
when the request's own log has the failure, and only the short *Request failed with an error already logged*, pointing
to the first request's line, when another request's log has it ([Error Answers](error-answers.md#error-answers)).
So every request id a client sees is in the log, and a traceback is written once.

**uvicorn's copy.** uvicorn logs an exception that leaves the app once more, as *Exception in ASGI application* on
`uvicorn.error`: a plain-text traceback without the request id. `configure_logging()` adds to that logger
`_ReportedExceptionFilter`, which drops such a record when its exception is marked, in any request, and lets every
other record through. `SecurityHeadersMiddleware` writes the line of the request it answers, unless that request's log
has it already, before it raises the exception again: uvicorn's record is always a second copy.

### 🧾 A Response That Breaks Its Model {: #response-validation-log }

When an endpoint returns what its `response_model` refuses, FastAPI raises `ResponseValidationError` and registers no
handler for it. Left to uvicorn, it would be logged on `uvicorn.error` with its traceback, whose message, `str(exc)`,
lists every error with its `input`: the response itself, the data of the user who asked.

`install_response_validation_handler(app)` (`backend/app/api/response_validation.py`) handles it for every route:

- **One ERROR line**, *A response does not match its model*, with the method, the route (its path template), the
  endpoint and, for each error, its `type` and `loc` only. Like every line of the request, it carries the `request_id`.
- **Never logged:** the `input`, the `msg` (a validator may build it from the value), the traceback (its message is
  `str(exc)`).
- **The answer** is the `500` of every platform failure, in JSON:
  `{"detail": "Internal Server Error", "request_id": …, "error_type": "ResponseValidationError"}`
  ([Error Answers](error-answers.md#error-answers)), with the [security headers](response-headers.md#response-headers)
  and `X-Request-Id`. It is the handler's own answer, which crosses the middleware stack like any other, and the
  exception stops there.

Tests: `./dev.py test services response-validation` (`backend/test_scripts/test_services/test_response_validation.py`)
and, for the answer's `request_id` behind the request-id middleware, `./dev.py test services server-errors`.

## 🖥️ The Browser Console {: #browser-console }

The web app writes one line to the browser console for each API call that fails unexpectedly, in a production build
too: `reportApiFailure()` (`frontend/src/lib/api/apiErrorConsole.ts`). The API client
(`frontend/src/lib/api/zodios-client.ts`) calls it from two places:

- **The error branch of the Axios response interceptor** reports an HTTP error, a network failure or a timeout. A `5xx`
  is reported once, here.
- **The `zod-validation` plugin of `zodiosApi`** reports a `ZodiosError`, an answer that breaks its schema, before
  throwing it again. It is Zodios's own response check, replaced under its name so that it keeps its place in the
  plugin chain, and validates the answer exactly as Zodios's own check does.

```text
[API] 503 POST /api/v1/ai-export/snapshot {code: 'snapshot_source_failure', component_id: '…', request_id: '3f2a9c0d41b7e865', error_type: 'ValueError'}
```

- **The line.** `console.error('[API]', '<status> <METHOD> <path>', fields)`.
- **No answer.** The status is `network` when nothing answered, with Axios's code in `network` (such as `ERR_NETWORK`
  or `ECONNABORTED`).
- **A broken schema.** The status is `schema`, with its issues in `schema_issues`: `<path>:<issue code>`, ten at most.
  A path segment that is neither an identifier nor an index prints as `*`.
- **An HTTP failure's fields** come from its answer: `code` (the `code`, else the `error_code`, of a `detail` that is
  an object, such as a coded refusal or an AI Export problem), `reason_code` and `component_id` from the same
  `detail`, `request_id` (the `X-Request-Id` header, else the body's) and `error_type`. A value is kept only when it
  has the shape of a code, an id or a class name.
- **How much.** At `error`: the server errors (`5xx`), the network failures and the schema mismatches. At `debug`: every
  `4xx` too. `client_log_level` decides (below).
- **Not a failure.** A request its `AbortController` canceled (`ERR_CANCELED`) is never printed.
  `reportApiFailure()` never throws: the line is a help, never a new failure.
- **The id for a message.** `requestIdOf(error)` gives the request id of a failed call, the `X-Request-Id` of its
  answer, else the `request_id` of its body, or `null`. A message shows it to the user through `withRequestId()`, for a
  server error only ([The Error Code in a Message](#error-code)).

### 🙈 What Is Never Printed {: #browser-console-never-printed }

The line says enough to find the request in the server log, and exposes nothing a user typed or the server sent:

- the request body; the request headers, so no token, cookie or password;
- the response headers but `X-Request-Id`;
- the query string, which can carry a token;
- a `detail` sentence, a `422` `input`, a value Zod received;
- `error.message`, since a `ZodiosError`'s message quotes the whole answer it refused.

The request interceptor's own line, written in a debug build only (`debug.log()`, `$lib/debug`), names the path
without its query string. No surface prints a raw error object.

### 🎚️ How Much the Console Gets {: #client-log-level }

`GET /system/instance` publishes `client_log_level`
([Public instance configuration](../settings/public_instance.md#public-instance-configuration)):

| Backend level | `client_log_level` |
|---------------|--------------------|
| `LOG_LEVEL`, or `LIBREFOLIO_LOG_LEVEL` which replaces it, is `DEBUG` or `TRACE`, in any case | `"debug"` |
| Anything else | `"error"` |

`client_log_level()` (`backend/app/logging_config.py`) holds the rule. Two states only: the level itself is not
published. `instanceConfig.load()` hands each answer's value to `setApiConsoleLevel()`
([Instance configuration](../../frontend/state/app-state/instance-config.md#instance-config)). The level is `error` until an answer
sets it, and a failed or superseded request changes nothing.

**Every test backend runs at `DEBUG`.** `dev.py server --test` always sets `LIBREFOLIO_LOG_LEVEL=DEBUG` (`cmd_server()` in
`dev.py`: test mode turns its debug mode on). Every test backend is started that way, the runner's shared one and
Playwright's own `webServer` alike, so it publishes `client_log_level: "debug"` and the E2E browser console gets a
line for every failed call, a `4xx` included.

**No spec fails on a console line.** `watchPageErrors()` in `frontend/e2e/fx/fx-detail.spec.ts`, the only spec helper
that collects them, writes them into a failed assertion's message as a diagnosis. The specs that fail on a page error
listen to `pageerror`, an uncaught exception, which a console line is not.

Tests: `./dev.py test front-utility core-unit` runs:

- `src/lib/api/apiErrorConsole.test.ts`: the level, the summary of each kind of failure, one line or none at each
  level, a canceled request, the request id, junk that must not make it throw;
- the same file's leak sweep: every value the console must never show carries a canary, looked for in every argument
  of every console call, through the real client too;
- `src/lib/features/instance/instanceConfig.test.ts`: the level a successful load sets, and that a failed or
  superseded one leaves alone.

`./dev.py test services server-errors` covers `client_log_level` on the backend side.

### 🔢 The Error Code in a Message {: #error-code }

A user who meets a generic failure can quote its code, and the administrator finds the request in the server log with
it. `withRequestId(t, message, error)` (`frontend/src/lib/api/requestIdMessage.ts`) is the one helper for every
surface.

- **The shape.** It keeps the surface's message whole and puts the code after it, in parentheses, on the same line,
  through the key `common.errorWithRequestId` (`REQUEST_ID_MESSAGE_KEY`, in `frontend/src/lib/i18n/base/`).
- **Per language:** «… (code: 0123456789abcdef)», in Italian «… (codice: …)», in French «… (code : …)», with the space
  the French catalogue puts before a colon, in Spanish «… (código: …)».
- **A server error only.** The code is the request id of the failed call, shown only for a `5xx` that carries a
  LibreFolio id: the failure whose id the server log always holds ([Error Answers](error-answers.md#error-answers)).
- **Otherwise the message stays as it is**, and `t` is not called. The platform writes no line for a `4xx`, so its id
  would lead nowhere; a network failure has no answer, so no id; a `5xx` from a proxy carries no LibreFolio id.
- **The answer behind a wrapper.** `serverErrorRequestId(error)` looks for the failed answer, the `response`, on
  `error`, then on what it wraps: `originalError` (the AI Export client errors), else `cause` (the standard `Error`
  cause). Eight links at most, never the same object twice.
- **Safe to call.** The id is `requestIdOf()`'s, above, kept only when it has the shape of an id. It never throws: an
  error it cannot read, `null` included, gives the message as it is.
- **Where to use it.** Where the interface shows a generic failure (the server failed, the answer was not the expected
  one), never instead of a message that tells the user what to do.
- **What to pass.** The caught error as it is: an Axios or Zodios error, or a wrapper that keeps it in `cause` or
  `originalError`. `RequestIdTranslate`, the type of `t`, accepts svelte-i18n's `$_` and `get(_)`, `AiExportTranslate`
  and the `Translate` aliases of `frontend/src/lib/api/` as they are.

Tests: `./dev.py test front-utility core-unit` runs `src/lib/api/requestIdMessage.test.ts`: a `5xx` with its id, from
the header before the body; a `4xx`, a network failure, a canceled request and a `5xx` without an id keep the message,
and `t` is never called; the answer up to eight links behind `cause` or `originalError`, and not further; cycles;
hostile objects that must not make it throw; the key in the four generated catalogues; the translators the surfaces
hold, taken with no cast.
