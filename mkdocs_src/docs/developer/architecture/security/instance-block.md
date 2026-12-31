# 🚧 Instance Block and Restore Gates

Three states close an instance to its users: a hosting provider **blocks** it, a hosting panel restores it onto a new
machine (**awaiting restore**), or a restore **stopped half way**. Each has its own switch, its own guard on the
`/api/v1` router and its own short list of routes that still answer.

```mermaid
flowchart LR
    N[Normal] -->|LIBREFOLIO_BLOCKED on| B[Blocked]
    B -->|LIBREFOLIO_BLOCKED off| N
    E[Empty machine] -->|LIBREFOLIO_AWAIT_RESTORE on| A[Awaiting restore]
    A -->|committed, mode off, restart| N
    A -->|committed, mode off + block on| B
    N -->|start: state unreadable or owner not set| I[Restore interrupted]
    I -->|backup pending --recover, restart| N
```

The `/api/v1` router (`backend/app/api/v1/router.py`) runs four dependencies, in this order:

| # | Guard | Switch | Refused caller gets |
|---|-------|--------|---------------------|
| 1 | `refuse_when_blocked` | `LIBREFOLIO_BLOCKED` | `423 instance_blocked`, signed-in users only |
| 2 | `refuse_when_awaiting_restore` | `LIBREFOLIO_AWAIT_RESTORE` | `423 instance_awaiting_restore`, anyone |
| 3 | `refuse_when_restore_interrupted` | `restore_interrupted()`, decided at start | `423 instance_restore_interrupted`, anyone |
| 4 | `refuse_when_over_limit` | more active accounts than the limit | see [The User Limit](../access_control/registration.md#user-limit) |

The first three live in `backend/app/api/v1/instance_block.py`.

---

## 🚧 Instance Block {: #instance-block }

A hosting provider blocks an instance with `LIBREFOLIO_BLOCKED`. `backend/app/config/platform.py` reads both variables
from the process environment at each call, never through `Settings`, and they work in every profile:

- `instance_blocked()`: `1`, `true`, `yes` and `on` block; `0`, `false`, `no` and `off` do not, in any case. Unset or
  blank is not blocked; any other value raises `ValueError`.
- `instance_deletion_date()`: `LIBREFOLIO_DELETION_DATE`, an optional ISO date shown on the block page; any other value
  raises `ValueError`.

`log_configuration_audit()` reads both at startup, so a value they cannot read stops the server (see
[Configuration Checks](configuration-checks.md#configuration-checks)).

**The guard.** `refuse_when_blocked` is the first dependency of the `/api/v1` router, so it covers every API route
(`APIRoute`) under it, today's and tomorrow's. FastAPI gives no router dependency to a plain `Route`, a
`WebSocketRoute` or a `Mount`, so none of them belongs under `/api/v1`.

FastAPI hands a dependency the endpoint function of the matched route (`request.scope["endpoint"]`), not its path.
So the allow-list `ALLOWED_WHEN_BLOCKED` is a `frozenset` of endpoint functions.

## 📋 What Answers on a Blocked Instance {: #block-allow-list }

| Endpoints | Functions | For |
|-----------|-----------|-----|
| `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` | `auth.login`, `auth.logout`, `auth.get_me` | Signing in and out, and who is signed in |
| `GET /auth/oidc/start`, `GET /auth/oidc/callback` | `auth_oidc.start`, `auth_oidc.callback` | Signing in through the external provider, for an account [already linked and active](sign-in-provider.md#provider-closed) |
| `POST /auth/tokens/inspect`, `POST /auth/password-reset` | `auth.inspect_link_token`, `auth.reset_password_with_link` | A link already sent: read it, or set a new password with a reset link (1) |
| `DELETE /auth/users/me`, `GET /auth/users/me/deletion-preview` | `auth.delete_own_account`, `auth.preview_own_account_deletion` | Deleting one's own account, and seeing first what it would delete; the block page has no button for it yet |
| `POST /backup/instance`, `GET /backup/instance/options`, `GET /backup/instance/jobs`, `GET /backup/instance/jobs/{job_id}`, `GET /backup/instance/jobs/{job_id}/file`, `DELETE /backup/instance/jobs/{job_id}` | `backup_instance.start_instance_backup`, `backup_instance.get_instance_backup_options`, `backup_instance.list_instance_backups`, `backup_instance.get_instance_backup_job`, `backup_instance.download_instance_backup`, `backup_instance.delete_instance_backup_job` | The administrator's full backup (2) |
| `POST /backup/panel/jobs`, `GET /backup/panel/jobs/{job_id}`, `GET /backup/panel/jobs/{job_id}/file`, `DELETE /backup/panel/jobs/{job_id}` | `backup_panel.start_panel_backup`, `backup_panel.get_panel_backup_job`, `backup_panel.download_panel_backup`, `backup_panel.delete_panel_backup_job` | The same for the hosting panel, with its token (`panel_access(PanelScope.BACKUP)`) instead of a session: the provider hands the data back |
| `GET /backup/restore/outcome` | `backup_restore.get_restore_outcome` | The outcome of a restore, with the restart's one-time ticket instead of a session (3) |
| `GET /system/block`, `GET /system/instance` | `block.get_instance_block`, `instance.get_instance_config` | The block page |
| `GET /system/health`, `GET /system/ready`, `GET /system/info` | `health.health_check`, `ready.get_readiness`, `info.get_system_info` | Probes and version |
| `GET /system/test-lane-health` | `health.test_lane_health` | The test runner's probe, `404` outside test mode |
| `POST /system/wake-sync` | `wake.wake_sync` | The scheduled wake-up, with its own token: on a blocked instance it runs no job and answers `200` with `status: "blocked"` |
| `GET /panel/status` | `panel.get_panel_status` | The hosting panel's status, with its own token (4) |
| `GET /panel/metrics` | `panel.get_panel_metrics` | The hosting panel's figures, with a signed ticket of scope `metrics`; it answers as on any other instance |
| The seven `/backup/panel/restore…` routes | `_PANEL_RESTORE_ROUTES` (`backup_panel_restore.*`) | The panel's restore (5) |

1. Without them, someone who lost the password could never reach the block page, the account deletion or the backup.
   They read a link already sent or spend a reset link, and create no account.
2. Start, poll, download, delete, and the list of the backups the instance keeps, so one already made can be found.
   `GET /backup/instance/options` gives the rules of a [secure backup's](secure-backups.md#secure-backups) password, so
   the block page's card can offer a secure backup too. `GET /backup/instance/storage` stays refused: a statistic, no
   way out for the data.
3. See [The Outcome Ticket](backup-restore.md#backup-restore-outcome). A restart that came back blocked reads
   `pending`, `waiting: "instance_blocked"`. It starts nothing, changes nothing but its own ticket, and returns three
   fields and no data.
4. Read by [`admin_setup_status()`](../access_control/setup_link.md#setup-status); it answers as on any other instance, with
   the fields listed in [The Hosting Panel's Access](endpoints.md#panel-access).
5. Each route reads its ticket first, then answers `423 instance_blocked` itself, so a caller without a valid ticket
   learns nothing of the block. No restore happens on a blocked instance ([Awaiting Restore](#await-restore)).

## ⛔ The Refusal {: #block-refusal }

On a blocked instance, an endpoint outside the list first runs `get_current_user()` with the request's own database
session (FastAPI caches the dependency), then refuses:

- **without a valid session**: the `401` of `get_current_user()`;
- **with a valid session**: `423 Locked`, with the code `INSTANCE_BLOCKED_CODE`:

    ```json
    {"detail": {"code": "instance_blocked", "message": "This instance is blocked by its hosting provider"}}
    ```

On an instance that is not blocked the guard returns at once and leaves the session unused. On a blocked one it runs
before the route's own dependencies and before the body is validated: a signed-in caller of a refused route gets the
`423` even with an invalid body, never a `422`.

**What a caller without a session can tell.** Only signed-in users get the `423`:

| Routes | Not blocked | Blocked |
|--------|-------------|---------|
| Protected routes outside the list | `401` | The same `401` |
| Public routes outside the list (below) | Their usual answer | `401` |
| The routes of the list | Their usual answer | The same answer |

The public routes outside the list:

- `POST /auth/register`;
- `POST /auth/setup`, the [initial administrator](../access_control/initial_admin.md#initial-admin): a blocked instance stays
  blocked until the subscription is paid;
- `POST /email/verification/confirm`, which [spends a verification link](../../backend/email/api.md#api-verification-confirm);
- `POST /email/verification/resend`, which [sends the verification email again](../../backend/email/api.md#api-verification-resend)
  with the sign-in's credentials instead of a session;
- `POST /auth/oidc/invite` and `POST /auth/oidc/reset-link`, the rounds to the sign-in provider that
  [begin from a link](sign-in-provider.md#provider-link);
- `GET /auth/address-probe` and `GET /auth/address-probe.png`, `GET /utilities/*`, `GET /ai-export/catalog`.

From them, a caller without a session can tell that the instance is blocked, and nothing more: they return no data.
The protected routes and the routes of the list do not reveal the block: `/system/instance`, `/system/info` and
`/system/ready` answer as on any other instance. Three tell, each to one caller only:

- the wake-up (`status: "blocked"`) and the outcome of a restore (`waiting: "instance_blocked"`), to the holder of their
  token or ticket;
- the return from the sign-in provider (`/?auth_error=instance_blocked`), to a person the provider has just signed in.

## 🧾 The Block Page {: #block-page }

`GET /system/block` (`backend/app/api/v1/system/block.py`) is for signed-in users only, and allowed on a blocked
instance. It returns `InstanceBlockResponse` (`backend/app/schemas/system.py`):

| Field | Value |
|-------|-------|
| `blocked` | Whether the instance is blocked |
| `deletion_date` | `LIBREFOLIO_DELETION_DATE`, `null` without a date |
| `billing_url` | Where the subscription is managed (`LIBREFOLIO_BILLING_URL`, from `registration_service.billing_link()`), for administrators only (1) |
| `backup_available` | The user's `is_superuser`: only an administrator may still download a full backup |

1. `null` for other users, and when the variable is unset or not an `http(s)` address; `billing_link()` logs the
   latter once per process.

The block page (`frontend/src/lib/features/instance/components/InstanceBlockedPage.svelte`) checks again that
`billing_url` is an `http(s)` address, then shows an administrator a **Manage subscription** link, opened in a new
tab (`rel="noopener noreferrer"`).

When `backup_available` is `true`, and only then, the page shows the backup card of **Settings › Administration ›
Backup** under the block message. The card's `backup_instance` routes are on the list above; nothing else on the
server changes for it (see [Instance block](../../frontend/state/app-state/instance-block.md#instance-block)).

A part of the block page owned by another subsystem adds one field to `InstanceBlockResponse` and fills it in
`block.py` with one call to its service.

## ✏️ Rules of the List {: #block-list-rules }

The list is short on purpose; any addition goes through the developer first.

- **The data may leave, never come in.** The full backup is on the list, for the administrator and for the hosting
  panel. The routes of a restore (`/backup/restore/…`: upload, check, confirmation, status, cancellation, restart) stay
  out, and nobody stops the server through the API.
- **A restore confirmed before the block waits.** The startup step reads `LIBREFOLIO_BLOCKED` and leaves it waiting
  (`instance_blocked`) until the first start after the unblock, at most 24 hours from its confirmation
  ([The State of a Restore](backup-restore-apply.md#backup-restore-expiry)).
- **The outcome stays readable.** When the block takes effect at the restart a page asked, that page's session may be
  gone (without `JWT_SECRET` every start ends them) and the status route answers `401` or `423`. So the page reads
  `instance_blocked` from `GET /backup/restore/outcome`, with its ticket.
- **The panel's restore routes** are on the list only so their ticket is read first; each then refuses a blocked
  instance itself and restores nothing.
- **Registration stays out.** An invitation link can be read but not accepted: the `/invite` page says the instance is
  blocked, and so does `/setup` for the setup link (see [Links in Use](account-token-links.md#account-token-links)).

Tests: `./dev.py test api instance-block` (`backend/test_scripts/test_api/test_instance_block.py`) pins the list by
name and by route. It checks that every API route under `/api/v1` resolves `refuse_when_blocked` first, and that the
only other routes there are the API's documentation (the two pages, their start scripts and `openapi.json`).

**Outside the guard.** Routes outside the `/api/v1` router are not covered: the built web app, `/mkdocs`, and the API's
documentation where it is on (`/api/v1/docs`, `/api/v1/redoc`, `/api/v1/openapi.json`: debug and test instances only).
The browser still loads the app, which turns the first `423` into the block page (see
[Instance block](../../frontend/state/app-state/instance-block.md#instance-block)).

The scheduler does not go through HTTP, so the guard does not reach it: `run_due_jobs()` checks `instance_blocked()`
itself and runs no job on a blocked instance ([Scheduler](../../backend/scheduler/run_loop.md#run-checks)).

## ⏳ Awaiting Restore {: #await-restore }

A hosting panel that restores an instance onto a new machine starts it with `LIBREFOLIO_AWAIT_RESTORE`.
`awaiting_restore()` (`backend/app/config/platform.py`) reads it from the process environment at each call, with the
values of `instance_blocked()`. Any other value raises `ValueError`: `log_configuration_audit()` stops the start on it,
and logs a warning while the mode is on.

**The guard.** `refuse_when_awaiting_restore` is the second dependency of the router. While the mode is on, every
endpoint outside `ALLOWED_WHEN_AWAITING_RESTORE` answers `423` with `INSTANCE_AWAITING_RESTORE_CODE`,
`instance_awaiting_restore`, to anyone. Unlike the block it never asks for a session: the volume is empty, or holds
the data being restored, and nobody may register, set up an administrator or sign in. The list:

| Endpoints | Functions |
|-----------|-----------|
| `GET /system/health`, `GET /system/test-lane-health`, `GET /system/ready`, `GET /system/info` | `health.health_check`, `health.test_lane_health`, `ready.get_readiness`, `info.get_system_info` |
| `GET /system/instance` | `instance.get_instance_config` |
| `POST /system/wake-sync` | `wake.wake_sync`: `_wake_run()` answers `status: "awaiting_restore"` and runs no job |
| `POST /auth/logout` | `auth.logout`: only removes the session cookie, and a refusal would leave it valid |
| `GET /panel/status` | `panel.get_panel_status` |
| `GET /panel/metrics` | `panel.get_panel_metrics` |
| The four `/backup/panel/jobs…` routes | `backup_panel.start_panel_backup`, `get_panel_backup_job`, `download_panel_backup`, `delete_panel_backup_job` (1) |
| The seven `/backup/panel/restore…` routes | `_PANEL_RESTORE_ROUTES` |

1. In the mode a start answers `409 backup_awaiting_restore` (`backup/panel.py`, `_awaiting_restore()`), so a backup
   of the empty data never starts.

**The mode field.** `InstanceMode` (`backend/app/schemas/system.py`), `normal` or `awaiting_restore`, is the `mode` of
`ReadinessResponse` (`/system/ready`), `InstanceConfigResponse` (`/system/instance`) and `PanelStatusResponse`
(`/panel/status`). The web app's root layout reads it from `/system/instance`: `AwaitingRestoreGate.svelte` shows
`InstanceAwaitingRestorePage.svelte` instead of every route. That page asks `/system/instance` every 30 seconds and
reloads once the mode reads `normal` (`frontend/src/lib/features/instance/components/`).

**The start.** `Step.skip_when` (`backend/app/services/platform/lifecycle.py`) is asked when a startup step comes; a
step whose predicate answers `True` is not run, with one `Startup step skipped` info line. `STARTUP_STEPS`
(`backend/app/services/platform/app_lifespan.py`) marks seven with `skip_when=_serving_no_data` (`awaiting_restore()
or restore_interrupted()`, so [A Restore Stopped Half Way](#restore-interrupted) skips them too): `admin-bootstrap`,
`owner-sync`, `stored-currencies`, `provider-prewarm`, `market-holidays`, `brim-parse-pool` and `scheduler`. The
database, the restore's own steps (`pending-restore`, `restore-commit`) and the idle monitor still run.

### 📥 The Panel's Restore Routes {: #await-restore-routes }

`backend/app/api/v1/backup/panel_restore.py` reuses the administrator's restore (`api/v1/backup/restore.py`: the same
upload writer, limits, check on a copy, confirmation and restart); only the caller changes.

**The gate.** Every route depends on `_restore_gate`, which refuses in this order:

1. `panel_access(PanelScope.BACKUP_RESTORE)`: the ticket only ([The Hosting Panel's Access](endpoints.md#panel-access));
2. `423 instance_blocked` on a blocked instance;
3. `409 restore_mode_required` outside the mode, so a stolen signing key can at most fill an empty volume.

**Only an envelope.** The routes keep an `.lfbk` envelope only, `400 restore_envelope_required` otherwise, the file
removed. `_receive_envelope()` refuses a body that does not start with `LFBK` before a byte is written;
`upload_panel_restore_archive()` removes a finished file whose `kind` is not `envelope`.

**A refused upload never costs the previous good one.** The writer finishes with `finish(replace_others=False)`, so
earlier uploads stay until this one is accepted. Only then does `restore_jobs.remove_replaced_uploads(keep=…)` remove
them, except the one a running check reads.

**What the panel sees.** The views are closed models with `extra="forbid"` (`backend/app/schemas/hosting_panel.py`):

| View | Holds |
|------|-------|
| `PanelRestoreStageReport` | The administrators as `administrators_count`, the control totals as a verdict and `control_totals_differences_count`; no tables, files or sizes. With the blocker `storage_limit`: `storage_reason` (`limit` or `disk`), `storage_required_bytes`, `storage_disk_missing_bytes`, as in the administrator's report |
| `PanelRestoreStatus` | `confirmed_via` instead of the username: a panel confirmation records `confirmed_via: panel` and the ticket's `kid` as `confirmed_by` |
| `PanelRestoreSummary` (in `/panel/status`) | `state`, `reason`, `waiting`, `backup_created_at`, `stage_id` (1), `owner_refusal` ([the owner's account](#restore-interrupted-owner)) |

1. When the state cannot be read, `_restore_summary()` (`backend/app/api/v1/panel.py`) answers `200` with `state`
   `unreadable` and the `reason` (`io`, `not_a_file` or `invalid`), the other four `null`: never `null`, never a
   `500`.

- Every `500 restore_state_unreadable` of these routes carries the `reason` (`io`, `not_a_file`, `invalid`) in its
  `detail` (`_state_unreadable(exc)`).
- The panel sees only the checks it started (`origin` `panel`): any other check answers `404 restore_stage_not_found`
  (`_panel_check()`).
- Repeats answer `202` with the check or the state found: a `POST …/stage` with the same `upload_id` while its check
  runs, a confirmation of the same stage, a restart while the restore is under way or committed.
- The router is `NoInputEchoRoute`: a `422` never repeats the password.

### 🏁 Ending the Mode {: #await-restore-end }

Only the panel ends it, removing the variable and restarting once the status reads `committed`. For a blocked
instance, the panel starts the machine with the block off and, at `committed`, changes the variables in one machine
update: mode off, `LIBREFOLIO_BLOCKED` on, `LIBREFOLIO_DELETION_DATE` unchanged. Both guards read the environment at
each request, so the first request after that single restart already gets `423 instance_blocked`.

Tests:

- `./dev.py test api await-restore-mode` (`backend/test_scripts/test_api/test_await_restore_mode_api.py`): the list
  pinned by name and route, both switches, the blocked instance's restore;
- `./dev.py test api panel-restore` (`backend/test_scripts/test_api/test_panel_restore_api.py`): the scope, the order of
  the refusals, the routes, the report;
- `./dev.py test services await-restore-mode` (`backend/test_scripts/test_services/test_await_restore_mode.py`).

## 🧩 A Restore Stopped Half Way {: #restore-interrupted }

When the state of the restore, `.restore/restore.json`, cannot be read (its owner or permissions changed, a disk
error, a link or a folder in its place, content no LibreFolio wrote), a restore may have stopped half way. LibreFolio
cannot tell which data it holds, so it serves none. The command-line side is
[An Unreadable Restore State](../../../admin/cli_backup/pending.md#backup-pending-unreadable).

**The probe.** `backend/app/services/platform/restore_guard.py` owns it. The startup step `restore-state`, right after
`pending-restore`, calls `probe_restore_state()` in a thread. It asks `apply.restore_state_problem()`
(`backend/app/services/platform/instance_backup/apply.py`), which returns the `RestoreStateUnreadableError`, or `None`
when the state can be read or there is none, and never raises.

- The answer is kept for the whole process; `restore_interrupted()` returns it, `False` in a process that never probed.
- When the state cannot be read, the step logs one error with the `reason` (`io`, `not_a_file`, `invalid`), never the
  state's content: `The state of the restore cannot be read: LibreFolio serves no data. ./dev.py backup pending
  says what to do`. It never stops the start.
- A state made readable while the process runs counts only at the next start. The way out is
  the owner of `.restore/` put right for `io`, `./dev.py backup pending --recover previous` with LibreFolio stopped for
  the other reasons, then a restart. The recovery moves no folder: the data of before is in the
  [safety backup](backup-restore-apply.md#backup-restore-safety-backup).

**The start.** While `restore_interrupted()`, `STARTUP_STEPS` skips what repairs, writes or warms up the data:
`post-migration-fixes` and `lone-transfer-legs` (`skip_when=restore_interrupted`), and the seven steps of
[Awaiting Restore](#await-restore) (`skip_when=_serving_no_data`). The other steps carry no skip: the database,
`global-settings`, `restore-commit`, `backup-leftovers`, `serving-lock` and `idle-monitor` among them.

### 🛡️ The Guard {: #restore-interrupted-guard }

`refuse_when_restore_interrupted` is the third dependency of the router. While `restore_interrupted()`, every endpoint
outside `ALLOWED_WHEN_RESTORE_INTERRUPTED` answers `423` with `INSTANCE_RESTORE_INTERRUPTED_CODE`,
`instance_restore_interrupted`, to anyone. The list is `ALLOWED_WHEN_AWAITING_RESTORE` itself (a test pins them
equal): the probes, `/system/info`, `/system/instance`, `/system/wake-sync` and the hosting panel's routes.

**The panel's backup start** answers `409 backup_restore_interrupted` (`BACKUP_RESTORE_INTERRUPTED_CODE`) instead. A
backup of data in doubt would pass the coordinator's checks and push a good copy out of those it keeps. The guard first
runs the panel's credential check by hand, `panel_caller(request, PanelScope.BACKUP)`
(`backend/app/services/platform/hosting_panel/access.py`), so a caller without a valid credential gets the same `401`,
`404`, `429` or `503` as outside the state. Following, downloading and deleting a panel job still answer.

In this state:

- `InstanceConfigResponse` (`backend/app/schemas/system.py`, `GET /system/instance`) says `restore_interrupted: true`;
  the field is `false` otherwise;
- `_wake_run()` (`backend/app/api/v1/system/wake.py`) answers `status: "restore_interrupted"` and runs no job;
  `awaiting_restore` wins over it;
- `GET /panel/status` answers `200` with `restore.state` `unreadable` and its `reason`, as whenever the state cannot be
  read.

### 🖥️ The Web App {: #restore-interrupted-web-app }

`AwaitingRestoreGate.svelte` reads `instanceConfig.config.restore_interrupted`. While it is `true` it shows
`InstanceRestoreInterruptedPage.svelte` instead of every route, and wins over the awaiting-restore page
(`frontend/src/lib/features/instance/components/`). The page, on the login's `AnimatedBackground`, asks
`/system/instance` every 30 seconds and reloads once `restore_interrupted` reads `false`.

The recovery is a command on the server (`./dev.py backup pending [--recover previous|owner]`), so the help depends on
the prop `selfHosted` (default `selfHostedConfirmed()`, `frontend/src/lib/features/instance/profile.ts`):

| Profile | Recovery guide | Support |
|---------|----------------|---------|
| **Self-hosted**: the administrator runs the server | «How to recover», `data-testid="instance-restore-interrupted-docs"`, to `admin/cli_backup/pending/#backup-pending-unreadable` (1) | The support link when the instance has one; never the «contact whoever provides the service» line |
| **Managed**: the customer cannot run the command | None | «Contact support» (`data-testid="instance-restore-interrupted-support"`) when the address is usable, otherwise a line (2) |

1. Not for the owner's-account reason ([below](#restore-interrupted-owner)), which has no guide.
2. The support address is `instanceConfig.config.support_url` (`LIBREFOLIO_SUPPORT_URL`, or the prop `supportUrl`).
   `supportChannel(supportUrl, {githubFallback: false})` (`frontend/src/lib/features/support/supportChannel.ts`)
   checks it again and keeps a `mailto:` address or an `http(s)` page, opened in a new tab.

- `reportHref()` adds the report of `buildCheckReport()` with the code `platform.restore_interrupted`, the same report
  as a [security check](configuration-checks.md#security-checks-endpoint)'s support button.
- Without a usable address the page shows no link but the line `instance-restore-interrupted-support-missing`
  (`instance.restoreInterrupted.supportMissing`): contact whoever provides the service. Never the project's GitHub.

The API client's response interceptor (`frontend/src/lib/api/zodios-client.ts`) reads the configuration again on a
`423 instance_restore_interrupted` (`isInstanceRestoreInterruptedError()`,
`frontend/src/lib/features/instance/instanceBlockState.ts`), so the gate shows the page even when the configuration
was read before.

### 👤 The Owner's Account {: #restore-interrupted-owner }

A second reason closes the instance the same way. After a restore from the app on a managed instance
(`confirmed_via == "admin"` with an `owner_user_id`, see [Backup and Restore](backup-restore.md#backup-restore)), the
owner gets their account at the first start, before the instance serves any data.

1. The startup step `restore-owner`, right after `restore-commit`, awaits `assign_restored_owner()`
   (`backend/app/services/platform/instance_backup/owner.py`). It gives the account once and records the outcome in the
   restore's state (`owner_outcome`):
    - `assign_owner_keeping_password` when the password
      [was proved](backup-restore.md#backup-restore-owner-password) (`apply.owner_keeps_password()`): `password_kept`.
      The owner's address gets a notice without a link;
    - `assign_owner_and_send_reset` otherwise: `sent`, or `link_only` when the email did not go;
    - `error:<CODE>` when either refuses.
2. The step then calls `probe_owner_assignment()`, which asks `apply.owner_assignment_problem()`: `None`, `pending`,
   or the code of the refusal (from `error:<CODE>`).
3. The answer is kept in `_owner_problem`; one error line logs the value when it is not `None`.

`restore_interrupted()` is true for either reason, so the skipped steps after `restore-owner`, the `423`, the `409` of
the panel's backup start, `/system/instance` and the wake-up follow with no other code.
`restore_interrupted_reason()` says which (`restore_state` wins over `owner_assignment`), and
`InstanceConfigResponse.restore_interrupted_reason` carries it.

**Several workers.** Only the worker holding the owner lock (`.restore/owner.lock`) assigns the owner, so another
worker's probe can find `pending` and would stay closed for good. The router dependency therefore awaits
`refresh_restore_state()` first: for `pending` only, and at most every `OWNER_RECHECK_SECONDS` (2 s), it asks again in
a thread.

**`owner_refusal`.** One word for a program, the same in `backup pending --json` and in `/panel/status`
(`OwnerRefusal`, `backend/app/schemas/backup.py`). `apply.owner_refusal()` gives it from the state of the restore: the
refusal in lower case, `pending`, or `unknown` for a code it does not know. It never replaces `reason`.

- `no_account` comes from the database as it is now, never from the outcome `none`, which stays in the state after an
  owner is named: a managed instance, a committed restore, no account with `is_instance_owner`.
- Not known (a database that cannot be read) is `null`, never `no_account`.

**`owner_changed`** (only in `backup pending --json`) is the state's own field: a command put in `owner_user_id` an
account other than the restore's choice, while the restore waited for its owner or with `--recover new_owner`.
`confirm_restore()` writes `false`, and nothing turns `true` back. It never says that the work is done: that is `reason` and
`owner_refusal` both `null`. `null` means an unreadable state, or one written without the field.

A refusal code is never asked again in the process. The ways out, each with a restart when the instance is closed:

- `./dev.py backup pending --recover owner` clears the refusal, and the account is tried again. The restore's choice, while
  it is in the database; once it is gone, the account that holds the address of `LIBREFOLIO_ADMIN_EMAIL`, else nobody
  (`instance_owner.owner_seat()`, the one rule). `apply.reset_owner_assignment()` picks and writes it under the owner and
  apply locks: a start only gives the account the state names. The account a backup marks as its owner is never taken: no
  rule strips a colleague of their address and password;
- `./dev.py backup pending --recover new_owner` creates the owner's account when `owner_seat()` finds nobody and the
  address is free ([below](#restore-new-owner));
- `./dev.py user reassign-owner <username>` gives another account to the owner. `owner.assign_owner_by_hand()` holds the
  owner lock over the assignment and then records the account and its outcome in the state
  (`apply.record_owner_by_hand()`). Killed between the two, it leaves the refusal: run again, it finishes.

**What `backup pending` says.** The command runs inside `log_names_no_account()` (`backend/app/logging_config.py`): its log
lines lose the fields that name an account, whatever module writes them. The username of the account it took is said only
to a person at a terminal, never with `--json` nor into a pipe.

The page (`InstanceRestoreInterruptedPage.svelte`, prop `reason`) says that the owner's account is not ready and
cites `backup pending --recover owner`.

Tests:

- `./dev.py test services restore-owner-guard` and `./dev.py test api restore-owner-guard`
  (`test_restore_owner_guard.py`, `test_restore_owner_guard_api.py`): the probe, the recheck with a patched clock, two
  workers with a real state, the step's place, the `423` walk of every route;
- `./dev.py test services restore-guard` (`backend/test_scripts/test_services/test_restore_guard.py`): the probe, its
  log line, the step's place and the skipped steps;
- `./dev.py test api restore-interrupted` (`backend/test_scripts/test_api/test_restore_interrupted_api.py`): the list
  pinned by name and route, the third dependency, `/system/instance`, wake-sync, `/panel/status`.

### 🔁 A Second Restore Over an Owner Still Owed {: #restore-owner-owed }

A restore can be confirmed over one whose owner has no account yet. Until it commits, the data of the first may come back,
so the first one's state travels inside the new one (`RestoreState.owner_owed`), in the same file and the same atomic
writes. Wherever the process dies, the instance stays closed.

```mermaid
flowchart LR
    A["committed<br/>owner still owed"] -->|second confirmed| B["pending<br/>carries the first"]
    B -->|cancel| A
    B -->|applied, then undone| C["rolled_back<br/>carries the first"]
    C -->|restore-commit| D["the first again<br/>holds the one undone"]
    B -->|applied, committed| E["the second<br/>the first forgotten"]
```

- **The guard reads through.** While the state on top is not `committed`, `owner_assignment_problem()` answers for the one it
  carries. `choices`, `owner_refusal` and the hosting panel's routes read the top only.
- **What is owed** (`apply._owner_owed_by()`): an owner not given yet, refused, or whom nobody picked; also a managed
  instance with no owner in its database.
- **Given back in one write.** A cancel writes the first state back. After a rollback, `restore-commit` removes what the
  second left, then writes the first back with the second in `undone`. A confirmation that expired reads so at once.
- **Whoever asks about the second reads `RestoreState.latest`**: the ticket of its restart, `GET /backup/restore/status`, the
  administrators' notice and the command that follows a restart. `backup pending` prints both restores. Neither field is in
  a line of `--json` or in an answer of the API.
- **Nobody names an owner meanwhile**: `user reassign-owner` is refused until the second restore ends. An owner given just
  before the confirmation is recorded in the state carried (`apply._restore_in()`).

Tests: `./dev.py test services backup-owner-real`, group (i): every way a second restore ends, for every kind of owner owed,
and the process killed after each write.

### 🆕 An Account Created for the Owner {: #restore-new-owner }

Whoever reads the owner's mailbox becomes administrator, so only a person's command creates the account: no start and no
route reaches `owner.create_owner_by_command()`.

- **One rule for the offer and the act.** `instance_owner.new_owner()` says whether there is an account to create, and its
  username (`LIBREFOLIO_ADMIN_USERNAME`, then the same with a number: `user_service.username_candidates()`). `choices` asks it
  through `owner.owner_to_create()`, only for `user_not_found` and `no_account`; the command asks again under the owner
  lock, and the transaction asks a third time. `choices` holds `new_owner` alone, never beside `owner`.
- **One transaction, which starts with a write** (`instance_owner.create_owner_and_send_reset()`, `begin_writes()`): two
  commands at once give one account, and the second is refused with `EMAIL_TAKEN`. It then shares `_hand_over()` with
  `assign_owner_and_send_reset()`: the owner's mark, an unusable password, no link to a provider, one reset link.
- **A password nobody knows, never `NO_PASSWORD`**: with that mark «Forgot password?» would answer «ask an administrator»,
  and this account is the administrator.
- **Its `session_version` starts as that of [any new account](sessions.md#new-account-version).**
- **The record comes after.** Killed before the commit, nothing happened. Killed after it, a closed instance offers `owner`,
  which finds the new account by its address; an open one has its owner already, and `user owner-link` sends the link.
- **Nobody is named** with `--json` or `--yes`, nor in the command's log (`log_names_no_account()`): the username and the
  address are only in the question a person reads at a terminal.

Tests: `./dev.py test services backup-owner-real` (the command on a real restored database: every state, two runs, killed at
each step, nobody named) and `./dev.py test services owner-assignment` (the rule and the transaction).
