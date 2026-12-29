# 🧯 Error Answers {: #error-answers }

A `5xx` tells the client how to find its failure in the log, never what the failure was. When something fails, the
useful information is printed in the server log and in the browser console
([The Browser Console](logs-and-output.md#browser-console)). Nothing printed exposes sensitive data: no message or
traceback in an answer, no query string, header or body in a line.

| Failure | Answer | Log |
|---------|--------|-----|
| An `HTTPException` below `500` | FastAPI's own, unchanged | Nothing from the platform |
| An `HTTPException` from `500` | FastAPI's `{"detail": …}` plus `request_id` and `error_type`, with the exception's headers | The failure once: see [The log gets the failure once](#error-log-once) |
| An exception nobody handled | `500`, `{"detail": "Internal Server Error", "request_id": …, "error_type": …}` | One `ERROR`, *Unhandled error*, unless already logged: see [An exception nobody handled](#unhandled-errors) |
| A response that breaks its model | `500`, `{"detail": "Internal Server Error", "request_id": …, "error_type": "ResponseValidationError"}` | Its own `ERROR`, without the response ([Request Logs](logs-and-output.md#request-logs)) |

## 📦 What an error answer holds {: #error-answer-body }

- **Where.** `install_server_error_handler(app)` (`backend/app/api/server_errors.py`), which `main.py` installs after
  the `422` handler and the response-validation one, answers every `HTTPException`. Below `500` it goes through
  FastAPI's own `http_exception_handler()`, same body and headers; from `500`, FastAPI's body plus the two keys.
- **One shape for every `5xx`.** The body (`error_body()`) and the log lines (`report_server_error()`,
  `report_unhandled_error()`) live in `backend/app/services/platform/failure_report.py`. They are shared with the `500`
  of `SecurityHeadersMiddleware` and the response-validation handler.
- **`request_id`** is the request's id, the one its `X-Request-Id` header carries
  ([Request Logs](logs-and-output.md#request-logs)). A user who reports an error quotes it; the administrator finds
  every line of the request with it. The key is absent only for a request the request-id middleware did not see, which
  the app's stack rules out.
- **`error_type`** is the class name of the root cause, the deepest exception a reader of the traceback reaches. From
  each exception it follows the `cause` attribute that the AI Export wrappers carry, else `__cause__`, else a
  `__context__` that is not suppressed (`visible_causes()` and `root_cause()`, `backend/app/utils/runtime/errors.py`).
- **When `error_type` is absent.** For an `HTTPException` without a visible cause: raised outside an `except`, or
  `from None`. For an exception nobody handled it is always there, the exception's own class when it has no cause.
- **Never the message, never the traceback.** A message can hold data (an SQL error quotes its statement), a traceback
  paths and values: both go to the log, and only there. `detail` stays what the route wrote.
- **What a line holds.** The method and the path, never the query string (it can carry a token), a header or the
  body. The failure's message reaches the log only inside the traceback.

## 📝 The log gets the failure once {: #error-log-once }

One exception object can reach several requests. The portfolio engine runs one build per key at a time, and when the
build fails, every request waiting on it gets the same exception
([one build per key](../../backend/financial_math/portfolio_engine.md#single-flight)); the risk engines
(`backend/app/services/risk/quant/engine.py`, `optimization_engine.py`) do the same.

So the "already logged" mark is **per request** ([Request Logs](logs-and-output.md#request-logs)). A mark on the
object alone would let the first request silence the others, whose ids would then appear in no line. The safety net
writes the traceback once, and a short line with its own `request_id` for each other request the failure reaches.

```mermaid
flowchart TD
    E[5xx HTTPException] --> Q1{Logged in this request?}
    Q1 -->|yes| N[No line]
    Q1 -->|no| Q2{Logged elsewhere?}
    Q2 -->|yes| W1[WARNING: already logged]
    Q2 -->|no| Q3{Visible cause?}
    Q3 -->|yes| ER[ERROR: Request failed]
    Q3 -->|no| W2[WARNING: answered a server error]
```

For a `5xx` `HTTPException`, `report_server_error()` writes exactly one of:

- **A visible cause nobody logged**: one `ERROR`, *Request failed*, with `request_id`, `status`, `method`, `path`,
  `error_type`, `error_chain` (the class names from the `HTTPException` down to the root cause) and the traceback, in
  `exception`.
- **No visible cause, nothing logged**: one `WARNING`, *Request answered a server error*, with `request_id`, `status`,
  `method` and `path`, so that every id a client sees is in the log.
- **Already logged in this request**: nothing (details below).
- **Logged only by another request, or outside any request** (`chain_reported()`): one `WARNING`, *Request failed
  with an error already logged* (`ALREADY_LOGGED`), with `request_id`, `status`, `method`, `path`, `error_type` when
  known, and `logged_with_request_id`, the request of the first line, when there was one. No traceback and no
  `error_chain`: that first line has them.

How the tracebacks and the marks work:

- **Which traceback.** When the chain goes through a `cause` attribute, the traceback is that of the last exception
  reached that way (`shown_error()`): Python never renders such a link, so that traceback says the most.
- **What marks an exception.** A warning or a higher line written with the exception (`exc_info`), or inside its
  `except`, marks it for the request the line names (`LibreFolioBoundLogger`, `backend/app/logging_config.py`).
  `chain_reported_for()` reads that request's marks on every exception linked to the `HTTPException`, the suppressed
  contexts included.
- **Routes that log first.** The asset and FX routes (`logger.exception(...)`, then `from e`) and the backup routes (a
  warning inside the `except`, then `from None`) get no second line.
- **Only a line actually written marks.** A warning that `LOG_LEVEL` filters out marks nothing, and the safety net then
  writes the failure at its own level.

## 💥 An exception nobody handled {: #unhandled-errors }

`SecurityHeadersMiddleware` catches it, and `report_unhandled_error()` judges on the exception itself, not its chain:

- not logged anywhere: one `ERROR`, *Unhandled error*, with `request_id`, `method`, `path`, `error_type`,
  `error_chain` and the traceback;
- already in this request's log (`is_reported_for()`): nothing;
- only in another request's log, or a line outside any request (`is_reported()`): the short *Request failed with an
  error already logged*, without `status`.

The middleware then sends the JSON `500` when the response has not started, and raises the exception again. uvicorn's
own line for it, *Exception in ASGI application*, is dropped ([Request Logs](logs-and-output.md#request-logs)). A
failure after the response started gets the same line, and no second answer.

## 🤖 AI Export components {: #ai-export-error-log }

- **A component that fails to build** is written once, where it fails: `BuildContext._build()`
  (`backend/app/services/ai_export/dependencies.py`) logs a `WARNING`, *AI Export component failed to build*, with
  `component_id`, `error_type`, `reason_code` when the chain has one, and the traceback.
- **A component whose dependency failed** writes a short *AI Export component not built: a dependency failed*, with
  `component_id` and `dependency_id` and no traceback: the dependency's own line has it.
- **Once per build context.** A failure is never written again when its cached outcome is read. An optional
  component's failure is written too, so an export that comes back without a section says why.
- **A traceback is written once too.** A resource that fails to load is memoized for the request as one
  `ResourceLoadError`, raised to every component that reads it; a loader can raise an exception several requests
  share. So the line carries the traceback of `shown_error()` only when no line has carried it yet
  (`traceback_reported()`).
- **A line after the first** keeps `component_id`, `error_type` and `reason_code`, has no traceback, and names
  `logged_with_request_id`, the request whose line has it, when there was one. For a second component reading the same
  failed resource, that is this very request.
- **The `503` `snapshot_source_failure`.** The component's line is the failure's line. The `503` carries `request_id`
  and the `error_type` of the component's failure beside its problem `detail`, and the handler writes no line of its
  own.

**Tests**

- `./dev.py test services server-errors` (`backend/test_scripts/test_services/test_server_errors.py`): an
  `X-Request-Id` on every answer, never the client's, and the `request_id` in every line of the request; a `4xx`
  answered as FastAPI answers it; the three cases of a `5xx`, a cause held in a `cause` attribute included; the
  unhandled `500` as JSON, logged once and raised again, also after its answer started; the response-validation `500`
  as JSON.
- The same file, on secrets: no `Authorization`, `Cookie`, body, query string or exception message in an answer or a
  line, the message only inside the traceback; `client_log_level`; no secret in the short line.
- The same file, on shared failures: two requests failing together on one shared build, answered with a `503` or let
  go, both ids in the log and the traceback once, the second request's short line pointing to the first, also when
  the build logged its failure itself; one exception object raised by three requests in turn.
- `./dev.py test services logging-errors` (`backend/test_scripts/test_services/test_logging_errors.py`): the helpers of
  `errors.py`, the per-request mark included, `logger.exception()`, the request a line marks, uvicorn's dropped line
  (see [Request Logs](logs-and-output.md#request-logs)), `log_names_no_account()`.
- `./dev.py test services ai-export-pure`, whose
  `backend/test_scripts/test_services/test_ai_export_build_failure_log.py` pins the component's lines: two components
  reading one failed resource, two requests whose loaders raise one shared exception, a loader that logged its failure
  itself; the traceback in one line only.

## 🏦 The Asset and FX Routes {: #asset-fx-error-answers }

A `500` of the asset and FX routes never carries the error's text, which can name the database schema (an SQL error
quotes its statement). The answer's `detail` is a fixed message naming the action, such as «Internal error while
assigning providers», and the error goes to the log with its exception (`logger.exception(...)`). The handler above
adds `request_id` and `error_type`, and writes no line of its own.

- **Where.** The price routes (`backend/app/api/v1/assets/prices.py`): the query, the
  [current prices](../../backend/assets/architecture/current-quotes.md#current-quotes-and-todays-ohlc), the writes and the sync; the
  FX rates' delete (`backend/app/api/v1/fx/currencies.py`); and 26 sites of six route files: `providers.py`, `crud.py`, `events.py` and `market_data.py`
  in `backend/app/api/v1/assets/`, `providers.py` and `currencies.py` (the sync's catch-all) in
  `backend/app/api/v1/fx/`. No `500` of theirs echoes the error (`detail=str(e)`, or `f"…: {e!s}"`); an authored refusal keeps its message.
- **What stays authored.** A `400` or `404` with an authored message; the coded refusals
  `{"error_code", "message", "params"}` (the `409`s, and the events' `400`s); the `422`s with a code; the FX sync's
  `502` «Failed to sync rates: …» for an `FXServiceError`.
- **A failed merge.** `merge_assets` answers an `AssetSourceError` with its text, `404` or `400`; its messages are
  authored. `MERGE_FAILED` wraps an unexpected error: `AssetCRUDService.merge_assets()`
  (`backend/app/services/assets/crud_merge.py`) raises it for any error that stops the merge, a database error included, and
  logs that error with its exception. It is a `400` with its code and the fixed text «Merge failed: internal error».

**Tests:** `./dev.py test services routes-generic-500` (`backend/test_scripts/test_services/test_routes_generic_500.py`),
parametrized over the 26 failure paths: each a `500` that holds no word of the error while the error is logged with
its exception; a failed merge, a `400` that holds no word of the error while the service logs it; guards that the
authored refusals answer unchanged.
