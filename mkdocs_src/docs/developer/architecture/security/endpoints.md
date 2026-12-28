# 🛡️ Endpoint Protection {: #endpoint-protection }

Every endpoint that reads or changes user data requires a valid session cookie (`Depends(get_current_user)` in
FastAPI). Two kinds of route are the exception:

- the **public endpoints** below, which a browser needs before sign-in or which hold no user data;
- the **hosting panel's routes** (`/backup/panel/jobs…`, `/system/wake-sync`, `/panel/status`…), which take a token
  or a signed ticket per scope: see [The Hosting Panel's Access](#panel-access).

## 🌐 Public Endpoints (no auth required) {: #public-endpoints-no-auth-required }

| Route | Why it is public |
|-------|------------------|
| `POST /auth/login` | Sign-in itself, under the [failed sign-in limit](passwords.md#login-limit) |
| `POST /auth/logout` | Clears the session cookie |
| `POST /auth/register` | A new account, under the [password rules](passwords.md#password-rules), the [registration mode](../access_control/registration.md#registration-modes) and the [user limit](../access_control/registration.md#user-limit) |
| `GET /auth/oidc/start`, `GET /auth/oidc/callback` | A [sign-in through the external provider](sign-in-provider.md#provider-round): pages the browser opens, always a redirect. On a [closed instance](sign-in-provider.md#provider-closed) they serve linked accounts only |
| `POST /auth/oidc/invite` | The same, for whoever holds an invitation: see [An invitation starts with a POST](sign-in-provider.md#provider-invite) |
| `POST /auth/oidc/reset-link` | Links the account of a reset link instead of setting its password: see [An administrator's link](sign-in-provider.md#provider-reset-link) |
| `POST /auth/tokens/inspect` | The status of an invitation, password-reset or setup link, for whoever holds its token: see [Links in use](account-token-links.md#account-token-links) |
| `POST /auth/password-reset` | Spends a password-reset link: a new password, under the [password rules](passwords.md#password-rules), and every session of the account ended |
| `POST /auth/setup` | Spends the setup link of the [initial administrator](../access_control/initial_admin.md#initial-admin): its password, under the [password rules](passwords.md#password-rules), the account activated and signed in |
| `GET /auth/address-probe` | Whether this instance issued a nonce: `{match}` and nothing else, readable from any origin; see [Address Probe](address-probe.md#address-probe) |
| `GET /auth/address-probe.png` | The same bit as the width of a PNG, 1×1 or 2×1; see [Address Probe](address-probe.md#address-probe) |
| `GET /system/health` | Liveness: the server answers |
| `GET /system/info` | The app version only without a valid session (`SystemInfoPublicResponse`), everything with one (`SystemInfoResponse`): see [System Information and Readiness](#system-info-and-readiness) |
| `GET /system/instance` | The instance configuration the login page needs: see [Public instance configuration](../settings/public_instance.md#public-instance-configuration), and [The First-Account Flag](#first-account-open) |
| `GET /system/ready` | Readiness for health checks and orchestrators: see [System Information and Readiness](#system-info-and-readiness) |
| `GET /utilities/*` | Reference data (countries, currencies, sectors), no user data |
| `GET /ai-export/catalog` | The static AI Export catalogue, no user data |

On an instance blocked by its hosting provider, the public endpoints outside its short list answer `401`: see
[Instance Block](instance-block.md#instance-block).

## 🆕 The First-Account Flag {: #first-account-open }

`GET /system/instance` tells anyone one fact about the users: `accounts.first_account_open`, true while the `users`
table is empty, an inactive account counted (`first_account_open(session)` in
`backend/app/services/accounts/registration_service.py`).

The login page needs it. The first account of an empty instance can be created in any
[registration mode](../access_control/registration.md#registration-modes) and becomes the administrator. So the page offers
**Register here** while the flag is true, even on an instance that registers by invitation, the default of a new
install.

Publishing the flag is accepted, for three reasons:

- **It tells nothing a registration attempt would not.** An empty instance takes the first `POST /auth/register` it
  gets, whatever the mode: anyone can learn that it is empty by trying.
- **The window is short.** The flag turns false with the first registration, normally minutes after the install. The
  administrator manual asks to register before exposing the instance ([Global Settings](../../../admin/settings/index.md),
  section «Who Can Sign Up»).
- **An instance with an initial administrator never shows it.** With `LIBREFOLIO_ADMIN_EMAIL`
  ([The Initial Administrator](../access_control/initial_admin.md#initial-admin)), the `admin-bootstrap` startup step creates the
  administrator, inactive, before the first request. The instance is never empty while it serves, so the flag is false
  from the start. Without the variable, a managed instance starts empty, like any other.

## 📢 The Open-Registration Warning {: #open-registration-warning }

The web app warns an administrator who reaches an instance whose
[registration mode](../access_control/registration.md#registration-modes) is `open` through a host that is not local: anyone who
finds the instance can create an account. The warning is advice, nothing more.

- **It blocks nothing.** The registration rule stays the server's (`register_user()`). The warning is an
  [instance notice](../../frontend/state/app-state/instance-notices.md#instance-notices), which the administrator can close until the
  next page load.
- **The browser decides, from the host of the page.** `isLocalHost(location.hostname)` classifies the name or address
  the administrator used. Nothing is sent to the server, and nothing tests whether the instance is really reachable
  from the internet: a local name can still be published by a proxy or a tunnel, a public one can sit behind a firewall.
- **It tells nothing new.** It reads the account's `is_superuser`, the mode and whether `LIBREFOLIO_REGISTRATION` pins
  it, which `GET /system/instance` already publishes.

| Counts as local | Not local |
|-----------------|-----------|
| `localhost` and `*.localhost`; the loopback, private and carrier-grade NAT IPv4 ranges; `::1`, `fc00::/7`, `fe80::/10`; single-label names; names under `.local`, `.lan`, `.home.arpa` and `.internal` | Every other name, `*.ts.net` included (Tailscale Funnel can publish those names) |

The «Security» tab of Settings › Administration lists the same warning among its findings, from the same
`openRegistrationNoticeFor()`, whether or not the notice was closed
([SecurityTab](../../frontend/components/features/settings/security.md#securitytab)). The watcher:
[Open-Registration Warning](../../frontend/components/features/auth/after-login.md#open-registration-notice); administrator side:
«The Open-Registration Warning» in [Global Settings](../../../admin/settings/index.md).

## 🩺 System Information and Readiness {: #system-info-and-readiness }

### ℹ️ `GET /system/info` {: #system-info }

The route (`backend/app/api/v1/system/info.py`) runs the checks of `get_current_user` through its `signed_in_user`
dependency, where a `401` means anonymous instead of an error.

- **Without a valid session cookie** (none, an expired or invalid token, an unknown or disabled account): the app
  version only, `{"app_version": "..."}` (`SystemInfoPublicResponse`).
- **With one**: the full `SystemInfoResponse`, with app, Python and OS versions, platform, deployment mode, backend and
  frontend dependency versions.

The OpenAPI `200` response is the `anyOf` of the two schemas, the full one first.

### ✅ `GET /system/ready` {: #system-ready }

The route (`backend/app/api/v1/system/ready.py`) tells whether the instance can serve requests, for Docker health
checks, Uptime Kuma, orchestrators and hosting panels. `check_readiness()`
(`backend/app/services/platform/readiness.py`) runs two checks; the body (`ReadinessResponse`,
`backend/app/schemas/system.py`) carries one code for each.

| Check | Code | Meaning |
|-------|------|---------|
| `database` | `ok` | The database answers a query |
| | `unreachable` | It does not |
| `migrations` | `ok` | The revision in `alembic_version` is the head revision of the migration scripts |
| | `behind` | A revision the scripts know but not the head: a migration was not applied or failed |
| | `ahead` | A revision the scripts do not know: the database is newer than this version, or from another LibreFolio |
| | `unknown` | No readable revision (no `alembic_version` table or not exactly one row, several heads, no scripts), and whenever `database` is `unreachable` |

`status` is `ready`, with `200`, only when both checks are `ok`; otherwise it is `not_ready`, with `503` and the same
shape:

```json
{"status": "ready", "checks": {"database": "ok", "migrations": "ok"}, "database_revision": "<revision>", "mode": "normal", "app_version": "<version>"}
```

- **`database_revision`**: the one row of `alembic_version`, or `null` when it cannot be read (the database is
  `unreachable`, the table is missing or it does not hold exactly one row). It lets a hosting panel
  tell a database `behind` from one `ahead` after an update. A revision id says which migration the data reached, and
  nothing about its content; the head the scripts expect, counts and paths are never in the answer.
- **`mode`**: `normal`, or `awaiting_restore` while the hosting panel restores the instance
  ([Awaiting Restore](instance-block.md#await-restore)); `ready` then means ready to receive the backup.
- **`app_version`**: `get_git_version()`, the same text `GET /system/info` gives without a session, so nothing new is
  public. A panel checks the version after an update with this probe alone, because a probe does not count as a user's
  presence while `/system/info` and `/system/instance` do. It is in the `503` body too, and while awaiting a restore.
- **Codes, never messages.** The body never carries an error message or a path. The details go to the server log, once
  per change of state: `Instance not ready` (warning, with both codes and the problem) or `Instance ready` (info). A
  monitor that asks every few seconds adds no line while the state holds.
- **The head revision and the revisions the scripts know are read once per process**, from the migration scripts of `backend/alembic.ini`;
  that read tells `behind` from `ahead`. A failed read is not cached: the next check tries again.

`/system/health` answers a different question: `{"status": "ok"}` as soon as the server answers, without touching the
database. The image's `HEALTHCHECK` and both Compose files call it.

## 🔒 Private Endpoints (auth required) {: #private-endpoints-auth-required }

Every other endpoint requires a valid session cookie. Among them:

- **Auth** (profile, password) and **Settings**: user settings, onboarding progress, and the global settings. Any
  signed-in user reads these through `GET /settings/global`, only an administrator writes them; the login page needs
  none of them, it reads `/system/instance`.
- **System**: diagnostics (`/system/plugin-diagnostics`), the block page (`/system/block`, see
  [Instance Block](instance-block.md#instance-block)), the price catch-up (`/system/price-refresh`, see
  [Catch-up Progress](../../backend/scheduler/catch_up_progress.md#price-refresh)).
- **Data**: Brokers, BRIM (files and plugins), Transactions, **Uploads** (CRUD, file serving, plugin assets), FX,
  Assets, Risk, Tools, Backup, Users.

Some need more than a session:

| Routes | Extra requirement |
|--------|-------------------|
| `/users`, every route but `/users/search` | An administrator (`require_admin`): see [Administrator API](../access_control/admin_api.md#admin-user-api) |
| `GET /security/checks` | An administrator: see [The Checks on Demand](configuration-checks.md#security-checks-endpoint) |
| A personal uploaded file | Its uploader or an administrator: see [Uploaded Files: Common and Personal](requests-and-errors.md#upload-scope) |

The hosting panel's routes take no session cookie: see [The Hosting Panel's Access](#panel-access).

!!! info "📁 Files are protected too"

    Uploaded files (`/uploads/file/{id}`) and plugin assets (`/uploads/plugin/{type}/{path}`) **require
    authentication**. The session is an HTTP-only cookie, so the browser sends it for `<img>` tags too: no special
    handling is needed.

<a id="file-serving"></a>

!!! info "📄 How a file is served: inline or attachment"

    `GET /uploads/file/{id}` (`serve_file()`, `backend/app/api/v1/uploads.py`) sends `Content-Disposition: inline`
    only when the file's stored type is in `INLINE_SAFE_MEDIA_TYPES` (`backend/app/services/files/inline_media.py`:
    `application/pdf`, `application/json`, `text/plain`, `text/csv`, and the images `png`, `jpeg`, `gif`, `webp` and
    `bmp`). So the PDF fallback of the file preview, an `<iframe>`, shows the file instead of downloading it.

    Any other type (HTML, SVG, XML…) and every request with `?download=true` are an `attachment`: a type that can carry
    active content is never shown on the app's own address. Every response carries `X-Content-Type-Options: nosniff`.

    The broker report route (`GET /brokers/import/files/{id}/download`, `backend/app/api/v1/brokers/files.py`) imports
    the same list, so the two routes cannot disagree about what is safe to show.

For a complete endpoint reference, see the [API Overview](../../api/overview.md).

## 🔌 The Hosting Panel's Access {: #panel-access }

A hosting panel calls the instance without a session, with one credential per **scope**. One dependency checks all its
routes: `panel_access(scope)` in `backend/app/services/platform/hosting_panel/access.py`. `PanelScope` names the scopes.

| Scope | Routes | Credential | Bearer scheme | `401` / `503` codes |
|-------|--------|------------|---------------|---------------------|
| `backup` | `/backup/panel/*`: the four `/backup/panel/jobs…` routes (`backend/app/api/v1/backup/panel.py`) | Token `LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN` | `BackupPanelToken` | `backup_panel_unauthorized` / `backup_panel_unavailable` |
| `wake` | `POST /system/wake-sync` (`backend/app/api/v1/system/wake.py`) | Token `LIBREFOLIO_WAKE_TOKEN` | `WakeToken` | `wake_unauthorized` / `wake_unavailable` |
| `status` | `GET /panel/status` (`backend/app/api/v1/panel.py`): the setup status | Token `LIBREFOLIO_PANEL_STATUS_TOKEN` | `PanelStatusToken` | `panel_status_unauthorized` / `panel_status_unavailable` |
| `backup:restore` (`PanelScope.BACKUP_RESTORE`) | `/backup/panel/restore/*`: the seven `/backup/panel/restore…` routes (`backend/app/api/v1/backup/panel_restore.py`): see [Awaiting Restore](instance-block.md#await-restore) | Signed ticket only | `BackupRestorePanelTicket` | `backup_restore_unauthorized` / `backup_restore_unavailable` |
| `metrics` (`PanelScope.METRICS`) | `GET /panel/metrics` (`get_panel_metrics` in `backend/app/api/v1/panel.py`): read-only figures of the instance | Signed ticket only | `PanelMetricsTicket` | `panel_metrics_unauthorized` / `panel_metrics_unavailable` |

Notes on the table:

- **Token readers.** `backup_download_token()` raises `SecretFileError` or `BackupConfigError`; `wake_token()` raises
  `SecretFileError` or `SleepWakeConfigError`; `panel_status_token()` (`backend/app/config/hosting_panel.py`) raises
  `SecretFileError` or `HostingPanelConfigError`. For the two ticket-only scopes, `read_token` always answers `None`,
  so no token opens them; without the panel's public keys they are off (`404`).
- **The setup status.** `GET /panel/status` answers what [`admin_setup_status()`](../access_control/setup_link.md#setup-status)
  reads, with the instance's `mode` and its `restore`, the counts `users_used` and `users_limit`, `owner_email_change`
  (`pending`, `blocked` or `null`), `instance_key` ([The Key Check](secrets.md#instance-key-check)) and
  `users_over_limit`, a yes or no ([Over the limit](../access_control/registration.md#user-limit)), and
  `owner_email_confirmed` ([The Address Confirmed](../access_control/admin_api.md#owner-email-confirmed)): never a name or an address.
  Every field is in [`GET /panel/status`](../../api/index.md).
- **The metrics.** `collect_panel_metrics()` in `backend/app/services/platform/hosting_panel/metrics.py` collects them;
  the answer is `PanelMetricsResponse`.

### 🚦 The four steps of a call {: #panel-access-steps }

`panel_access(scope)` returns the same function for the same scope, so FastAPI runs it once per request. It takes the
`Request` and the scope's `HTTPBearer(auto_error=False)`, and returns `PanelCaller(scope, credential="token")`, a frozen
dataclass.

```mermaid
flowchart LR
    T{Token or keys set?} -->|neither| N[404]
    T -->|reader error| U[503]
    T -->|yes| L{Address over limit?}
    L -->|yes| R[429]
    L -->|no| C{Credential right?}
    C -->|no| D[401, counted]
    C -->|yes| A[PanelCaller]
```

1. **The token**, read at each call. A reader error: the scope's error line, one request line (below), then `503`
   with the scope's code. `None`, with no public keys either: `404` `{"detail": "Not Found"}`, as a path that does not
   exist, with no line, nothing counted and the limiter not read.
2. **The limiter**, on the key `client_rate_key(rate_limit_address(request))`
   ([The Client's Address](deployment.md#client-address)), skipped when the key is `None`, behind a
   [proxy nobody trusts](deployment.md#untrusted-proxy). A key over its limit (`peek()` not allowed) gets `429`
   `panel_too_many_attempts` with `Retry-After`, the wait in whole seconds rounded up, at least 1. The credential is
   not read.
3. **The credential**, from `Authorization: Bearer` only, compared with the scope's token by `hmac.compare_digest()`
   on the UTF-8 bytes. Missing or different: `hit()` on the key, when there is one, then the scope's `401`, with
   `WWW-Authenticate: Bearer`.
4. **Accepted**: the caller. A right credential is never counted, and clears nothing.

Every refusal but the `404` has the body `{"detail": {"code": …, "message": …}}`.

### ⚙️ Limiter, log line, OpenAPI {: #panel-access-details }

- **The limiter.** `PANEL_ATTEMPTS`, built by `new_panel_attempts()`: one
  [sliding-window limiter](../../backend/email/limits.md#rate-window) for all scopes, `PANEL_ATTEMPT_LIMIT` (20) refused
  credentials per key in `PANEL_ATTEMPT_WINDOW_SECONDS` (600), in memory and per process.
- **The limiter in tests.** The dependency reads the module attribute at each call, so a test puts its own in place:
  `monkeypatch.setattr(access, "PANEL_ATTEMPTS", SlidingWindowLimiter(20, 600, clock=fake))`. The autouse fixture
  `lift_panel_attempt_limit` of `backend/test_scripts/conftest.py` gives each test one without a limit in practice, as
  the sign-in limit is off there.
- **The line.** One per call, except for a scope that is off: `Hosting panel request` (`REQUEST_LINE`). INFO for the
  `outcome` `accepted`; WARNING for `refused` (`reason`: `missing` or `mismatch`), `limited` (`retry_after`) and
  `unavailable` (`reason`: `unusable`).
- **What the line holds.** `scope`, `method`, `path` (`request.url.path`, never the query) and `credential`
  (`"token"`), with the `request_id` from structlog's context variables
  ([Request Logs](logs-and-output.md#request-logs)). Never the token, the value sent, a header, the query or the
  client's address: uvicorn's access line has the address.
- **The OpenAPI tag.** `HOSTING_PANEL_TAG`, «Hosting panel», is the only tag of the fourteen routes. FastAPI adds a
  router's tags to those of what it includes and never replaces them, so the tag sits on each include and the parent
  routers have none.
- **Where the tag is set.** `backend/app/api/v1/backup/__init__.py` includes `panel.panel_router` and
  `panel_restore.panel_restore_router` with it, its other routers with `Backup & Export`;
  `backend/app/api/v1/system/__init__.py` includes `wake.wake_router` with it, the others with `System`;
  `backend/app/api/v1/router.py` includes the panel router with the prefix `/panel` and the tag.
- **The bearer schemes.** Each route asks for its scope's scheme alone, an HTTP bearer whose description names its
  variable: the OpenAPI document tells which token, or ticket, opens which route.
- **On a blocked instance** the fourteen routes stay allowed: see [Instance Block](instance-block.md#instance-block).
  The seven restore routes then answer `423 instance_blocked` themselves, past the ticket
  ([Awaiting Restore](instance-block.md#await-restore)).

### 🕒 The data-changed mark {: #data-changed-mark }

A hosting provider need not copy an instance whose data has not changed. `<data dir>/data_changed.json` holds the time
of the last change a backup would lose (`backend/app/services/platform/data_mark.py`).

- **Database changes.** Listeners on SQLAlchemy's `Session` move the mark when a transaction that changed counted data
  commits. A rolled back transaction moves nothing.
- **Everything else** calls `mark_changed()` itself: files, manual prices and rates, a restore.
- **Every start counts.** A process that opens the database moves the mark (`mark_start()`): what a process killed
  between a commit and the file write left unmarked is covered by the next start.
- **What does not count.** What the sources give again (prices, rates, provider events and profiles), sign-ins and what
  they count, and what an account already saw (the «What's new» window, the support popup, the guides, the
  [administrator's notices](configuration-checks.md#admin-notices-seen)). Interface preferences do count.
- **A doubt moves it.** A move too many costs one backup, a move missed loses data. A mark that cannot be written is
  removed, so that a new copy is made.
- **Written on the event loop.** A commit listener cannot `await`. That is safe: a few dozen bytes on the local data
  volume, with no `fsync`, under a lock the writers hold for that one write only.
- **Not seen.** A write on `session.connection()`, raw `sqlite3` or Alembic.

`data_changed.json` and its lock file `.data_changed.lock` are no part of a backup, and a restore does not swap them.

`GET /panel/status` gives the time as `data_changed_at`. A provider's copy is **fresh** only if `data_changed_at` is not
later than the `created_at` of its backup job, taken before the database is copied. `null` means: take a new copy.

```mermaid
sequenceDiagram
    participant P as Hosting panel
    participant A as Instance
    Note over A: a change at 02:10
    P->>A: start a backup
    A-->>P: created_at 03:00
    Note over A: a report uploaded at 08:15
    P->>A: GET /panel/status
    A-->>P: data_changed_at 08:15
    Note over P: 08:15 is later than 03:00: take a new copy
```

### 📐 The room a stopped job needs {: #space-needed }

A hosting provider grows a disk only when it knows which one, and by how much. `GET /panel/status` gives it as
`space_needed`: `volume_bytes` (the disk of the data), `work_dir_bytes` (the [work folder](../database/data_directory.md#work-folder)),
and `measured_at`. `null` means no job still lacks room (`backend/app/services/platform/instance_backup/space_needed.py`).

| Kind | Stopped by | Disk |
|---|---|---|
| `backup` | a backup that ended `backup_no_space` | the work folder while it builds, the volume while a kept archive moves in |
| `restore_check` | a check that ended `no_space`; a check or a confirmation the room of the volume refused (`storage_disk_missing_bytes`) | the work folder; the volume |
| `restore_apply` | the safety backup of a restore that waits `no_space` | as a backup |

- **Recorded after the clean-up.** Each need is written to `backups/.jobs/space-needed.json` with the disk's free space
  once the job's work files are gone. `read()` subtracts the room gained since, so a grown disk reads less, then `null`;
  never more than was recorded.
- **A backup stopped while it builds** gives the most it can need, `archive.required_space()`, less what was free when it
  started: one request for room is enough.
- **A backup already weighed** gives its real size plus the 64 MB reserve, less what is free on the volume: it is built
  in the work folder and moves to the data directory only once it fits. One started from the Backup tab too: a disk
  that looks short beforehand does not stop it (`_make_room_for_a_manual_backup()`).
- **Not measured.** A disk full under a job, or filled by something else meanwhile, gives no figure: the need is at least
  the 64 MB reserve.
- **Cleared by success.** A job of the same kind that succeeds clears the disks it used. A backup that is not kept never
  clears the volume's need. A check's need also ends with its check, a restore's when it no longer waits `no_space`.
- **One disk or two.** When the work folder lies on the volume's file system, its needs are the volume's.
- **Largest, not the sum.** The jobs run one at a time, so each disk gives its largest need.
- **Not counted.** The plan's space limit (its `507` names the limit to set, a backup started by hand included), and a
  request refused at once with a `507`, such as an upload or the start of a job: the refusal is the answer. A confirmation
  is the exception: its need is its check's, and ends with it.

!!! example "A backup that does not fit"

    A backup needs 700 MB in the work folder, which has 200 MB free: `work_dir_bytes` is 500 MB. The provider adds
    300 MB to that disk, and the next `GET /panel/status` reads 200 MB. A backup that then succeeds clears the need.

## 🎫 The Hosting Panel's Signed Tickets {: #panel-tickets }

Beside the tokens, `panel_access()` accepts a ticket signed by the panel's Ed25519 key, scope by scope. The panel's
public keys are read at each call (`panel_public_keys()`, `backend/app/config/hosting_panel.py`). A scope is off, with
the `404`, only when neither its token nor the keys are set.

| Part | Where | What it does |
|------|-------|--------------|
| Verification | `verify_ticket()`, `backend/app/services/platform/hosting_panel/tickets.py` | PyJWT checks signature and algorithm; the rest is checked here, in the contract's order: unknown key, times (tolerance `LIBREFOLIO_PANEL_CLOCK_SKEW_SECONDS`), audience (the origin of `LIBREFOLIO_PUBLIC_URL`), scope, `jti`, lifetime |
| Registry | `record()`, `backend/app/services/platform/hosting_panel/ticket_registry.py` | Each accepted `jti` once, in `<data dir>/panel_tickets.sqlite3` (mode 600, outside the backups); see the notes below |
| Limiter | `_ticket_caller()`, `access.py` | Counts a ticket only when it proves nothing: unverifiable, or signed with an unknown key |
| Check | `check_hosting_panel()`, `backend/app/services/platform/config_audit.py` | Keys, tolerance or audience that cannot be used: error, and every route answers `503`; in the managed profile, a token beside usable keys is a warning |

- **The registry** checks and records a `jti` in one `BEGIN IMMEDIATE` transaction. Rows are pruned
  `PRUNE_MARGIN_SECONDS` (600 s, the widest tolerance plus the longest life) after their expiry, so a clock stepping
  back never revives a ticket.
- **A registry it cannot trust** (anything but a regular file, such as a symlink, or a file it cannot use) raises
  `TicketRegistryError`: the scope's `503`.
- **A ticket with the panel's signature is never counted** by the limiter, so a panel whose clock is behind does not
  lock itself out.

`PanelCaller` then carries `credential="ticket"`, with the `kid` and the `jti`, and the request line adds both. The
contract, the codes and the test vectors are in the panel's ticket verifier.

**Tests**

- `./dev.py test services hosting-panel-access` (`backend/test_scripts/test_services/test_hosting_panel_access.py`):
  the status token's reader, the four steps for each scope, the limit across scopes and behind an untrusted proxy, the
  line.
- `./dev.py test api hosting-panel-routes` (`backend/test_scripts/test_api/test_hosting_panel_routes.py`): the tag,
  the endpoints and their operation ids, the schemes, the documented `429`.
- `./dev.py test api panel-status` (`backend/test_scripts/test_api/test_panel_status_api.py`): the status route.
