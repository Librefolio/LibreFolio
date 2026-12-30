# 📖 API Reference

LibreFolio's REST API is built with **FastAPI** and mounted under `/api/v1`. This page lists its routers, the
interactive pages generated from the code, and the guards that answer for the whole instance.

- 🌐 **[API & Frontend Communication](overview.md)**: the OpenAPI client pipeline, the contract rules, compression,
  notable endpoints
- 🧪 **[API Testing with cURL](curl-testing.md)**: call the API from a terminal

---

## 🖥️ Interactive Documentation

1. Start a debug server: `./dev.py server --debug`.
2. Open one of the pages generated from the code, to explore the endpoints, their request and response schemas, and
   to run requests from the browser:
    - 🚀 [**Swagger UI**](http://localhost:6040/api/v1/docs){:target="_blank"}: best for exploring and testing
      endpoints.
    - 💻 [**ReDoc**](http://localhost:6040/api/v1/redoc){:target="_blank"}: best for reading the documentation.

!!! warning "Off on every other instance"

    `/api/v1/docs`, `/api/v1/redoc` and `/api/v1/openapi.json` exist only where the documentation is switched on:
    with `./dev.py server --debug`, which sets `LIBREFOLIO_API_DOCS=1`, with that variable set by hand, or in test
    mode. Anywhere else, Docker and managed instances included, they answer `404` (`{"detail": "Not Found"}`): an
    instance in use publishes no map of its API. The links above work on a debug server only.

??? info "What a browser sees on an unknown address"

    A browser's page request to one of these pages, to any other unknown address under `/api/` or to a missing
    `/mkdocs/` page is redirected (`302`) to `/`, by `address_not_found()` in
    `backend/app/services/platform/static_site.py`. It tells a page request by `Sec-Fetch-Mode: navigate`, or, when
    that header is missing, by an `Accept` that wants HTML. In the web app, `frontend/src/routes/+error.svelte` sends
    an unknown page back to the page the user came from, or to `/dashboard`.

- The schema does not need the pages: `./dev.py api schema` (and `./dev.py api sync`) builds it in process from the
  application ([API & Frontend Communication](overview.md)).
- The pages are LibreFolio's own (`backend/app/api/api_docs.py`), with their libraries pinned and checked: see
  [The Content-Security-Policy and Frame Protection](../architecture/security/response-headers.md#managed-headers).

---

## 🔀 The routers

FastAPI builds the routes at startup from the Python function definitions, so the generated documentation always
matches the code. `backend/app/api/v1/router.py` mounts every router under `/api/v1`:

| Prefix | What it serves |
|---|---|
| `/auth` | Sign-in, the current account and its own actions ([below](#auth)) |
| `/users` | User search for any signed-in user (`GET /users/search`); account management, invitations, account links and the choice of who keeps access over the limit, administrators only. Each account carries `pending_email_change` while its change of address waits; the Profile changes of address can be revoked among the account links |
| `/email` | The instance's email ([below](#email)) |
| `/security` | The security checks of the instance, evaluated on demand (`GET /security/checks`, administrators only): [The Checks on Demand](../architecture/security/configuration-checks.md#security-checks-endpoint) |
| `/settings` | User settings, admin-managed global settings, scheduler state and log, the cache admin routes (`/settings/cache/status`, `/settings/cache/clear/{name}`, `/settings/cache/clear-all`: [Cache Registry & Admin](../architecture/settings_cache.md)) and the plugin settings (`/settings/plugins`: [Plugin Settings](../architecture/patterns/plugin_settings/interface.md#api)) |
| `/system` | Server info, probes, diagnostics and instance state ([below](#system)) |
| `/uploads` | File uploads and media serving |
| `/files/pdf-fonts` | The PDF viewer's CJK fonts, fetched once and served by the instance; signed-in users only, out of the OpenAPI schema |
| `/icons` | The icons of brokers, assets and data sources, fetched by the server and served from its own copy; signed-in users only, out of the OpenAPI schema: [Icons Served by the Instance](../architecture/security/icons.md) |
| `/assets` | Asset management (CRUD, price history): includes `/prices`, `/provider` (search, live quotes), `/events` |
| `/transactions` | Transaction management |
| `/brokers` | Broker management and sharing: includes `/import` (BRIM broker report import) |
| `/backup` | Backup and export |
| `/panel` | The hosting panel's routes ([below](#panel)) |
| `/portfolio` | Portfolio analysis and metrics |
| `/fx` | Foreign exchange: includes `/fx/providers` and `/fx/currencies` |
| `/signals` | Domain-agnostic signal preview (`POST /signals/preview`) |
| `/risk` | Risk analysis: analytics catalog, queries, scenario catalog, per-asset eligibility for a period (`POST /risk/eligibility`). The Asset Detail risk view is in beta |
| `/ai-export` | Versioned AI Export datasets and analyses |
| `/tools` | Atomic Tool calculations: catalog, batch compute (`POST /tools/compute`, streamed on `POST /tools/compute/stream`), the answer to a paused calculation (`POST /tools/rounds/{execution_id}`), per-process diagnostics ([Tool plugins](../architecture/patterns/tool_plugins/index.md)) |
| `/utilities` | Reference data: sectors, countries, ISO currencies |

### 🔑 `/auth` {: #auth }

- **Session**: sign-in and sign-out (`/auth/login`, `/auth/logout`). The session is a cookie that lasts
  `session_ttl_hours`, with no refresh token ([Token Expiration](../architecture/security/sign-in.md#token-expiration)).
- **The account**: the current account (`/auth/me`), registration (`/auth/register`, with an invitation where the
  registration mode asks for one), the profile and the password (`/auth/profile`, `/auth/change-password`), and the
  deletion of one's own account (`DELETE /auth/users/me`, with its preview).
- **A new address**: with email and links usable, a new address waits for its link (`PUT /auth/profile` answers
  `email_change: "pending"` and the user carries `pending_email_change`); `DELETE /auth/profile/email-change` cancels
  it, `POST /auth/profile/email-change/resend` sends it again
  ([A Change Asked from Profile](../backend/email/email-change.md#flow-profile-email-change)).
- **What's new**: the user carries `whats_new`, the changelog chapters left to show after an update;
  `POST /auth/whats-new/seen` records that the user closed them ([What's new](../frontend/onboarding/deferred-popups.md#whats-new)).
- **Links an account receives**: inspect a token (`/auth/tokens/inspect`), the password reset
  (`/auth/password-reset`) and the initial administrator's setup (`/auth/setup`).
- **The [Address Probe](../architecture/security/address-probe.md#address-probe)**: `/auth/address-probe` (and its image,
  `/auth/address-probe.png`).

### 📧 `/email` {: #email }

- **Administrators only**: the state, a test email and the links an administrator sends (`GET /email/status`,
  `POST /email/test`, `POST /email/links`).
- **Without a session**: the «forgot password» email and the verification link (`POST /email/password-reset`,
  `POST /email/verification/confirm`, `POST /email/verification/resend`).
- **A new address**: `POST /email/email-change/check` reads what a change link's page shows without spending the
  link; `POST /email/email-change/confirm` is the click that confirms it. The owner's change on a managed instance
  needs no session; a change asked from the Profile needs the session of its account
  ([403 without it](../backend/email/api.md#api-email-change-confirm)).

The whole API: [The API](../backend/email/api.md#api) of the Email Service.

### ⚙️ `/system` {: #system }

One module per resource in the `backend/app/api/v1/system/` package; its `__init__.py` only composes the `/system`
router.

| Route | Who | What |
|---|---|---|
| `GET /system/info` | Anyone | The app version only without a session, everything with one |
| `GET /system/health` | Anyone | Health check |
| `GET /system/ready` | Anyone | `200` when the database answers and its schema is at the head revision; `503` otherwise, with `migrations` `behind` or `ahead`, the database's `database_revision` and the running `app_version` |
| `GET /system/plugin-diagnostics` | Signed in | Plugin diagnostics |
| `GET /system/connection` | Signed in | The connection check |
| `GET /system/latest-release`, `GET /system/container-image-status` | Signed in | The [update check](../architecture/security/deployment.md#container-image-check); `404` on a managed instance |
| `GET /system/instance` | Anyone | The public instance configuration ([Public instance configuration](../architecture/settings/public_instance.md#public-instance-configuration)) |
| `GET /system/block` | Signed in | Whether the hosting provider blocked the instance, its deletion date and, for an administrator, where the subscription is managed and whether a backup can still be downloaded ([Instance Block](../architecture/security/instance-block.md#instance-block)) |
| `GET /system/price-refresh` | Signed in | Whether the scheduler is catching up on prices now, for the notice **Updating prices…** ([Catch-up Progress](../backend/scheduler/catch_up_progress.md#price-refresh)) |
| `POST /system/wake-sync` | `LIBREFOLIO_WAKE_TOKEN` | The scheduled wake-up: runs the scheduler's due jobs and streams their report |

`/system/info` and `/system/ready` in detail:
[System Information and Readiness](../architecture/security/endpoints.md#system-info-and-readiness).

---

## 🏢 The hosting panel's routes {: #panel }

Fourteen routes carry the OpenAPI tag «Hosting panel», and only they: the two `/panel` routes, the four
`/backup/panel/jobs…` routes, the seven `/backup/panel/restore…` routes (scope `backup:restore`, a signed ticket only:
[Awaiting Restore](../architecture/security/instance-block.md#await-restore)) and `POST /system/wake-sync`. Who may call them:
[The Hosting Panel's Access](../architecture/security/endpoints.md#panel-access).

| Route | Credential | Off (`404`) when |
|---|---|---|
| `GET /panel/status` (`get_panel_status`) | `LIBREFOLIO_PANEL_STATUS_TOKEN`, or a signed ticket of scope `status` | Neither `LIBREFOLIO_PANEL_STATUS_TOKEN` nor `LIBREFOLIO_PANEL_PUBLIC_KEYS` is set |
| `GET /panel/metrics` (`get_panel_metrics`) | A signed ticket of scope `metrics` only (no token) | `LIBREFOLIO_PANEL_PUBLIC_KEYS` is not set |

Both answer `200`, `401`, `404`, `429` and `503`, on a blocked instance and on one awaiting a restore.

### 📊 `GET /panel/metrics`

`PanelMetricsResponse` holds the read-only figures of the instance: seventeen keys, always all present, each `null`
when it cannot be measured, never a `500`. Sizes are in MiB, except `data_bytes`: everything in the data directory,
in exact bytes, the used space the storage limit counts. `backups_mb` counts the backups the instance keeps, without
the work files of the backup jobs. The other figures: counts of brokers, transactions and assets; the checks
of the Security tab that are not ok, as `PanelConfigWarning` (id and severity only); the failures of the last 24
hours, counted from the scheduler's job log, which keeps 500 entries.

### 🚦 `GET /panel/status`

`PanelStatusResponse` holds exactly fourteen keys. It never carries a name, an email address, an id or the key:

| Key | Values | Meaning |
|---|---|---|
| `admin_setup` | `none`, `pending`, `done`, `expired` | Where the setup of the [initial administrator](../architecture/access_control/initial_admin.md#initial-admin) stands, as [`admin_setup_status()`](../architecture/access_control/setup_link.md#setup-status) reads it |
| `setup_expires_at` | UTC time or `null` | When the setup link stops working; only while `pending` |
| `mode` | `normal`, `awaiting_restore` | The instance's mode |
| `restore` | `PanelRestoreSummary` or `null` | `state`, `reason`, `waiting`, `backup_created_at`, `stage_id`, `owner_refusal`; `null` when no restore was ever recorded |
| `users_used` | count | The places the users take, as [`user_usage()`](../architecture/access_control/registration.md#user-limit) counts them |
| `users_limit` | count or `null` | `LIBREFOLIO_MAX_USERS`; `null` when not set or not usable (the route never answers `500` because of it) |
| `owner_email_change` | `pending`, `blocked`, `null` | Where the change of the owner's address a hosting provider started stands, as `instance_owner.owner_change_status()` reads it |
| `instance_key` | `ok`, `mismatch` | Whether the instance key is the one its data was written with ([The Key Check](../architecture/security/secrets.md#instance-key-check)) |
| `users_over_limit` | boolean | True while the active accounts outnumber the plan's limit, as `user_limit_service.over_limit_state()` reads it ([Over the limit](../architecture/access_control/registration.md#user-limit)) |
| `owner_language` | `en`, `it`, `fr`, `es`, `null` | The language the owner chose in their account settings; `null` without an owner or a chosen language |
| `data_changed_at` | UTC time or `null` | [The data-changed mark](../architecture/security/endpoints.md#data-changed-mark): the last change a backup would lose; `null` when there is no readable mark |
| `space_needed` | `PanelSpaceNeeded` or `null` | [The room a stopped job needs](../architecture/security/endpoints.md#space-needed): `volume_bytes`, `work_dir_bytes`, `measured_at`; `null` when no job still lacks room |
| `owner_link` | `PanelOwnerLink` or `null` | [The link the owner is expected to open](../architecture/access_control/admin_api.md#owner-link): `purpose` (`email_change`, `reset`), `sent`, `expires_at`, `expired`; `null` when none waits, which after a restore does not mean that the owner chose a password |
| `owner_email_confirmed` | `true`, `false`, `null` | [Whether the owner opened a link](../architecture/access_control/admin_api.md#owner-email-confirmed) emailed to the address the variable has now, one of «forgot password» included; `null` when nothing can be said, as while a restore is under way or still owes the owner their account |

??? info "The special states of `restore`"

    - When the state of the restore cannot be read, `state` is `unreadable` with `reason` `io`, `not_a_file` or
      `invalid`, still in a `200`.
    - `state` is `committed` with `reason` `owner_assignment` when the restore is done but the owner of the restored
      data has no account yet. `owner_refusal` says why ([the owner's account](../architecture/security/instance-block.md#restore-interrupted-owner)).
    - `owner_refusal` `no_account` is different: the instance serves and `reason` is `null`, but nobody is recorded as its
      owner.
    - `state` `rolled_back` does not say that the instance serves. A restore undone over one whose owner has no account yet
      stays on top until the next start when a full disk kept the first from being written back. The instance is still
      closed: `GET /system/instance` says `restore_interrupted_reason` `owner_assignment`.

---

## 🚧 Instance-wide guards

Four dependencies of the `/api/v1` router (`backend/app/api/v1/router.py`) refuse whole states of the instance, in
this order: the first that stands answers.

| State | Trigger | Answer | Allowed routes |
|---|---|---|---|
| **Blocked** | `LIBREFOLIO_BLOCKED` | `423 Locked`, `detail.code` `instance_blocked`, to a signed-in user; `401` to a caller without a valid session, public routes outside the list included | A short list ([Instance Block](../architecture/security/instance-block.md#instance-block)) |
| **Awaiting restore** | `LIBREFOLIO_AWAIT_RESTORE` | `423 Locked`, `instance_awaiting_restore`, to anyone | The probes (`/system/health`, `/system/ready`, `/system/info`), `/system/instance`, the scheduled wake-up, the sign-out (`/auth/logout`) and the panel's routes ([Awaiting Restore](../architecture/security/instance-block.md#await-restore)) |
| **Restore interrupted** | The restore state (`.restore/restore.json`) unreadable at the process start, or an instance restored from the app whose owner has no account yet | `423 Locked`, `instance_restore_interrupted`, to anyone; the panel's backup start answers `409` `backup_restore_interrupted` once the panel's credential is checked | The same as awaiting restore ([A Restore Stopped Half Way](../architecture/security/instance-block.md#restore-interrupted)) |
| **Over the user limit** | Active accounts outnumber `LIBREFOLIO_MAX_USERS` | `423 Locked`, `user_limit_exceeded`, to a signed-in user; `401` without a session | The blocked list less the administrator's full backup; for an administrator also the full backup and `GET`/`POST /users/over-limit…` ([Over the limit](../architecture/access_control/registration.md#user-limit)) |

- **Restore interrupted, recovery**: `GET /system/instance` says `restore_interrupted: true` with
  `restore_interrupted_reason` `restore_state` or `owner_assignment`. The administrator runs
  `./dev.py backup pending`, which says what to do (`--recover owner` when the owner could not be given, `new_owner` when
  no account can be taken for them), and restarts LibreFolio.
- **Wrong instance key** (`instance_key: "mismatch"` in `GET /panel/status`) is no guard: the instance keeps serving.
  Only two things of the hosting panel stop: its backup start answers `409` `backup_instance_key_mismatch` once the
  panel's credential is checked, and `POST /system/wake-sync` runs no job and answers the status
  `instance_key_mismatch` ([The Key Check](../architecture/security/secrets.md#instance-key-check)).

---

## 📋 Pydantic Schemas

The API validates and serializes its data with **Pydantic** models: they define every structure exchanged between
the frontend and the backend. They live in `backend/app/schemas/`.
