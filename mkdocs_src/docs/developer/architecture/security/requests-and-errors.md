# ✏️ Requests and Validation {: #requests-and-validation }

What a request may carry, who may see an uploaded file, and what a `422` sends back. What a `5xx` answers and logs is
in [Error Answers](error-answers.md#error-answers).

## 🔢 Numbers in Requests {: #request-numbers }

Every field typed `float` that a request fills refuses infinity and NaN in its schema: in the body or a model nested
in it, or as a query, path, header or cookie parameter. The rule is for requests only.

- **How a float refuses.** It is `Annotated[float, AllowInfNan(False)]`, which pydantic names `FiniteFloat`, or it
  carries bounds that exclude both. An upper bound (`le`, `lt`) excludes infinity and any bound excludes NaN, so
  `ge=0` alone still lets infinity through.
- **Money is `Decimal`**, which refuses both by default. A finite value too large for its column is another matter:
  see [Decimal Columns](../database/column_types.md#decimal-columns).

### ❓ Why the rule exists {: #request-numbers-why }

- **The threat.** Pydantic accepts `inf`, `-inf` and `nan` in a `float` by default (`allow_inf_nan=True`). The request
  body is parsed with Python's `json`, which reads `1E+400` as infinity and accepts the `NaN` and `Infinity` tokens.
- **What a value let in does.** It can be saved and used, and reads back as `null`: FastAPI serialises the answer of a
  route with a `response_model` through pydantic, which writes infinity and NaN as `null`. A route without a
  `response_model` that returns the value as it is fails with a `500`: Starlette's JSON renderer refuses them
  (`allow_nan=False`).
- **Field by field, not in the base model.** `allow_inf_nan=False` on `StrictModel` (`backend/app/schemas/common.py`)
  would reach beyond the requests. The same base backs the response models and the internal payloads (AI Export,
  risk), where a computed NaN would become an exception inside a service.

### 🧪 The guard and today's floats {: #request-numbers-guard }

`./dev.py test services request-float-inputs` (`backend/test_scripts/test_services/test_request_float_inputs.py`)
walks every route of the app with `fastapi.routing.iter_route_contexts`, which also sees the routes of included
routers, unlike a plain loop over `app.routes`.

- **The judge.** A `TypeAdapter` per request float: a float that accepts any of `inf`, `-inf`, `NaN` or `1E+400`
  fails, named by route, model and field.
- **No empty pass.** Two barriers: a minimum number of routes walked, and at least one float found.
- **Today: six request floats.** Five are signal parameters of the annotation requests that `POST /assets/prices/query`
  and `POST /fx/currencies/convert` accept (`backend/app/schemas/signals/`): `epsilon` and `relative_epsilon`,
  declared in `SignalAnnotationRequestBase`, of both `SignalLineCrossoverRequest` and `SignalThresholdCrossingRequest`,
  and `threshold` of the second. All are `FiniteFloat`.
- **The sixth** is the plain value of a plugin setting (`PluginSettingWriteItem.value`, `PATCH /settings/plugins/bulk`).
  `PluginSettingPlainValue` (`backend/app/schemas/plugin_settings.py`) has `AllowInfNan(False)` on its `float` branch,
  and `validate_value()` (`backend/app/services/plugin_settings/fields.py`) also refuses a non-finite number before
  saving: see [Types and Validation](../patterns/plugin_settings/declaring.md#types).

### 🧩 Free-form JSON {: #request-numbers-free-form }

A request can also carry free-form JSON: a position typed `Any`, `object` or pydantic's `JsonValue`, where any number
may sit. The guard walks those positions too.

- **The list is closed.** The guard requires exactly the free-form positions it knows (`KNOWN_FREE_FORM`). Each must
  refuse a non-finite number anywhere inside (at the top, in a list, in a nested mapping) without the number in the
  refusal's message. A new free-form position fails the guard until it is added there with its probe.
- **How they refuse.** All but one run `ensure_json_safe` (`backend/app/utils/json_utils.py`) in a
  `field_validator(mode="before")`: the answer is a `422` that names the path, such as `provider_params.deep[1]`,
  never the value ([Validation Errors Without the Input](#validation-errors)).
- **The exception.** `ToolComputeItem` refuses through `allow_inf_nan=False` in the config of its base,
  `ToolTransportModel`, which `JsonValue` respects and `Any` does not. The tools route's own JSON parser
  (`parse_json()` in `backend/app/services/tools/wire.py`) also refuses the `NaN` and `Infinity` tokens, and a number
  too large for a double such as `1E+400`.

Today there are eight positions:

| Position | Type | Routes | Schema |
|----------|------|--------|--------|
| `FAAssetCreateItem.profile` | `Any` | `POST /assets` | `backend/app/schemas/assets/assets.py` |
| `FAAssetPatchItem.profile` | `Any` | `PATCH /assets`, `POST /assets/validate` | `backend/app/schemas/assets/assets.py` |
| `FAEnricherSeed.params` | `Any` | `POST /assets/enrichers/recognize` | `backend/app/schemas/assets/enrichers.py` |
| `FAProviderAssignmentItem.provider_params` | `Any` | `POST /assets/provider` | `backend/app/schemas/provider.py` (base `FAProviderConfigBase`) |
| `FAProviderProbeRequest.provider_params` | `Any` | `POST /assets/provider/probe` | `backend/app/schemas/provider.py` (base `FAProviderConfigBase`) |
| `RiskAnalyticRequest.parameters` | `JsonValue` | `POST /risk/query` | `backend/app/schemas/risk/` |
| `SignalRequest.params` | `JsonValue` | `POST /assets/prices/query`, `/fx/currencies/convert`, `/signals/preview` | `backend/app/schemas/signals/` |
| `ToolComputeItem.parameters` | `JsonValue` | `POST /tools/compute` | `backend/app/schemas/tools.py` |

??? info "Not covered: a bare `dict` or `list`"

    Without item types, the walk does not open it. `TXMixedBatch` (`POST /transactions/validate` and `/commit`,
    `backend/app/schemas/transactions/batch.py`) holds its rows so, as `List[dict]`. The service validates them one by
    one afterwards, each with its own model, where a `SafeDecimal` refuses infinity and NaN.

## 📁 Uploaded Files: Common and Personal {: #upload-scope }

Each uploaded static file (`<data directory>/custom-uploads/<uuid>.<ext>`, with its JSON sidecar `<uuid>.json`, see
[Data Directory on Disk](../database/data_directory.md#data-directory)) has a scope, `UploadScope`
(`backend/app/schemas/uploads.py`). The rule lives in `backend/app/services/files/static_uploads.py`, the routes in
`backend/app/api/v1/uploads.py`.

| Scope | Who sees it |
|-------|-------------|
| `common` | Every signed-in user (icons, logos, asset photos, avatars) |
| `personal` | Its uploader and the administrators (`is_superuser`) |

- **The scope.** The sidecar stores it. `POST /uploads` takes an optional multipart field `scope`, `common` or
  `personal`. Without it, the inheritance rule of `effective_scope()` decides, and the result is stored.
- **The inheritance rule.** The application's own files (uploader id `0`, `SYSTEM_USER_ID`: the seeded default
  avatars) are common, `image/*` is common, anything else is personal. `effective_scope()` applies it at every read to
  a sidecar without a scope, a seeded avatar's or one written before scopes existed, with no migration.
- **Seeing a file** (`can_view_upload()`). `GET /uploads` lists the common files and the user's own personal ones,
  every file for an administrator; `my_files_only=true` keeps only one's own files, of both scopes.
- **Someone else's personal file is invisible.** `GET /uploads/{id}/preview` and `GET /uploads/file/{id}` (download,
  `img_preview` thumbnail, text window) answer it with the `404` *File not found* of a file that does not exist. The
  check runs first, before the thumbnail cache and any type check.
- **Changing a file** (`can_manage_upload()`). `DELETE /uploads/{id}` and `PATCH /uploads/{id}` with
  `{"scope": "common"}` or `{"scope": "personal"}` (`UploadUpdateRequest`) belong to the uploader and the
  administrators. Another user gets `403` on a common file, and the same `404` on a personal one.
- **`can_delete`.** Every `UploadFileInfo` carries `scope` and `can_delete`: whether the requesting user may delete the
  file and change its scope.
- **Private thumbnails.** `img_preview` answers carry `Cache-Control: private, max-age=3600`, never `public`: they are
  signed-in content, which the browser may keep and a shared cache in front of the instance must not.
- **Several workers** (`dev.py server --workers N`). Each worker caches a sidecar for up to an hour
  (`upload_metadata`), but checks its stamp (inode, mtime, size) at every read. `_save_metadata()` replaces a sidecar
  atomically (a temporary file in the same folder, then `os.replace`): a scope changed through one worker holds at once
  in the others, and no reader sees half a file.

The broker report files of [BRIM](../../backend/brim/architecture/index.md) answer differently, and deliberately so: their
routes (`/brokers/import/files/…`) give `403` to a user without access to the file's broker.

**Tests:** `./dev.py test services static-uploads`, `./dev.py test api uploads` and
`./dev.py test api uploads-serve-file`.

## 🤐 Validation Errors Without the Input {: #validation-errors }

FastAPI answers a request that fails validation (`RequestValidationError`) with `422` and one error per problem, each
with the `input` that caused it: the value of a field that breaks its constraint and, for a missing field, the whole
object it is missing from, a password or a token of the body included. No `422` of the app sends that input back.

- **Where.** `install_validation_error_handler(app)` (`backend/app/api/validation_errors.py`) registers a handler for
  `RequestValidationError`; `backend/app/main.py` calls it once, so it answers for every route.
- **The answer.** The handler builds a new `RequestValidationError` from the errors without their `input` and hands it
  to FastAPI's own `request_validation_exception_handler()`. The answer is FastAPI's, `422` with `{"detail": [...]}`,
  each error keeping `type`, `loc`, `msg` and, when the constraint has one, `ctx`.
- **What the client keeps.** It still knows which field is wrong and why; nothing of the request's body comes back.
- **What it leaves alone.** A `422` a route raises itself, an `HTTPException` with its own `detail` such as a coded
  refusal, is not a validation error and goes out unchanged. The OpenAPI schema does not change: FastAPI's
  `ValidationError` still declares `input`, optional, so the generated client stays as it is.
- **Why every route.** The login, the registration, the password change and reset, the setup link, `tokens/inspect`,
  the profile and the resend of an email verification take a password or a token in their body. A malformed request
  to any of them would get it back. The plugin-settings routes add their own guard for their secrets
  (`_NoInputEchoRoute`, see [Plugin Settings](../patterns/plugin_settings/secrets.md#secrets)).
- **Non-finite numbers.** Python's `json` reads `1E+400` and `-1E+400` as infinities and takes `NaN`, `Infinity` and
  `-Infinity`, which RFC 8259 does not have. A `Decimal` field refuses each with `finite_number`.
- **Why that needs the handler.** FastAPI's default `422` would carry the value as `input` (`inf`), which Starlette's
  JSON renderer (`allow_nan=False`) cannot write: a `500` on any route with a `Decimal` in its body. Without the
  `input`, the answer is a readable `422`: one error, `finite_number`, whose `msg` does not hold the value, without
  `ctx`.

**Tests:** `./dev.py test api validation-errors` (`backend/test_scripts/test_api/test_validation_errors_api.py`).

- **In process**, a small app with and without the handler: a password too short, a missing field, two errors at
  once, a query parameter, a body that is not JSON, then a valid request and a route's own `422`, answered unchanged.
- **On the lane's server**: every route with a secret in its body, the secret field invalid and another field
  missing, the secret nowhere in the answer; the shape a plain `422` keeps; the OpenAPI schema.
- **Section 4, non-finite numbers, in process**: `1E+400`, `-1E+400`, `NaN`, `Infinity` and `-Infinity` on a plain
  and on a constrained `Decimal`; a `500` without the handler (the premise) and a `422` that a strict JSON parser reads
  with it, 20 cases.
- **Section 4, on the lane**: `1E+400` and `NaN` as the amount of `POST /api/v1/fx/currencies/convert`, a `Decimal`,
  refused before the route runs, signed in as an account of the test's own.

### 🔑 The rule for secret validators {: #secret-validator-messages }

The handler drops `input` only: `msg` and `ctx` stay as Pydantic wrote them. A validator that formats the value into
its message (`raise ValueError(f"… {value}")`) puts part of it in `msg`, while the `ValueError` itself, in
`ctx.error`, serializes to `{}`.

- **The rule.** The validator of a secret field (a password, a token, a secret, a key, a credential) says what is
  wrong, never with what: no value in the message.
- **Public fields may show it**, as the currency validators of `schemas/common.py` do with the code they refuse.
- **The checks.** None of the routes that take a credential breaks the rule; their tests look for the secret in the
  whole answer. `backend/test_scripts/test_schemas/test_secret_validator_messages.py`
  (`./dev.py test schemas secret-validator-messages`) reads the source of `backend/app/schemas` and fails for any
  `field_validator` of a field named like a secret that formats its value into what it raises.

A `422` never sends the request's input back; a `500` from a response that breaks its model never writes the response
to the log: see [Request Logs](logs-and-output.md#request-logs).
