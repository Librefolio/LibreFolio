# 🔒 Instance block {: #instance-block }

The instance block is a flag: whether the hosting provider blocked this instance (backend side:
[Instance Block](../../../architecture/security/instance-block.md#instance-block)). The first `423` `instance_blocked` from the API
turns it on, and the `(app)` layout then shows the block page instead of the app. Paths are relative to
`frontend/src/`.

```mermaid
flowchart LR
    API["API answers 423<br>instance_blocked"] --> Client["zodios-client.ts<br>interceptor"]
    Client -->|"markBlocked()"| State["instanceBlockState<br>(plain module)"]
    State -->|"subscribe()"| Face["instanceBlock<br>(runes face)"]
    Face --> Layout["(app) layout<br>InstanceBlockedPage"]
```

---

## 🧩 Two modules {: #two-modules }

Two modules of `lib/features/instance/` hold the flag, so that the API client, which turns it on, imports no module
with runes: the AI Export probe loads the client without Svelte's compiler, and a gate keeps the client rune-free
([the probe's frontend bridge](../../../architecture/patterns/ai_export_probe_workflow.md#frontend-bridge)).

- **The state**: `instanceBlockState` (`instanceBlockState.ts`), a plain module without runes. It holds `blocked`,
  which `markBlocked()` and `clear()` change, and `subscribe(listener)`, which calls the listener synchronously after
  every change and returns the function that stops it.
- It also exports `isInstanceBlockedError()`, `INSTANCE_BLOCKED_STATUS` and `INSTANCE_BLOCKED_CODE`, and imports
  nothing from the API, so the client imports it without a cycle.
- **The reactive face**: `instanceBlock` (`instanceBlock.svelte.ts`, Svelte 5 runes), which the `(app)` layout reads.
  Its `$state` starts from `instanceBlockState.blocked` when the module loads (a block marked earlier shows at once),
  and only its subscription writes it afterwards, synchronously: a change shows in `instanceBlock.blocked` in the
  same tick.
- The face's `markBlocked()` and `clear()` are the plain module's own, and it re-exports the two constants and
  `isInstanceBlockedError()`. A page may take all it needs from the face; a module on the API client's import graph
  imports the plain module.
- **Getter**: `blocked`, on both.

```ts
// lib/api/zodios-client.ts marks the plain state: no runes on the API client's import graph
import {instanceBlockState, isInstanceBlockedError} from '$lib/features/instance/instanceBlockState';

if (isInstanceBlockedError(error.response?.status, error.response?.data)) instanceBlockState.markBlocked();

// a page or a component reads the reactive face
import {instanceBlock} from '$lib/features/instance/instanceBlock.svelte';

instanceBlock.blocked; // true, in the same tick: the (app) layout shows InstanceBlockedPage
```

---

## 🔁 On and off {: #on-and-off }

- **On**: the error interceptor of `lib/api/zodios-client.ts` calls `instanceBlockState.markBlocked()` when
  `isInstanceBlockedError(status, data)` is true: status `423` (`INSTANCE_BLOCKED_STATUS`) and `detail.code`
  `instance_blocked` (`INSTANCE_BLOCKED_CODE`). The error still reaches its caller.
- **Read**: in `routes/(app)/+layout.svelte`, the branch `$isAuthenticated && instanceBlock.blocked` comes before the
  bootstrap ones, so `InstanceBlockedPage` replaces the app and the app shell never starts: its requests never pile up
  refusals.
- **Off**: `clear()`, which also runs when the signed-in account changes, signing out included. `instanceBlockState.ts`
  registers the reset (`registerClientSessionReset('instanceBlock', …)`); the face follows the state and registers
  none. A page load starts with the flag off.

The backend answers `423` only to a signed-in user. Anyone else gets the `401` of `get_current_user()`, which the
interceptor turns into the login as usual, except on `/` (the login already) and on the anonymous pages of a link,
which handle the `401` themselves ([A 401 on a Link Page](../../components/features/auth/link-pages.md#link-page-401)).

---

## 🧱 The block page {: #block-page }

`InstanceBlockedPage.svelte` (`lib/features/instance/components/`) is the full-page block page:

- On mount it reads `GET /system/block` (`fetchBlock`, a prop that tests replace). When `blocked` is false, the block
  was lifted meanwhile: it clears the flag and reloads the window.
- When that request fails, the page stays, without the date, the subscription link and the backup section, and does
  not ask again while mounted: a reload brings them back.
- Its text depends on the role: `instance.block.adminDescription` for `is_superuser`, `instance.block.userDescription`
  for the others, under the title `instance.block.title`.
- `instance.block.deletionDate` shows `deletion_date` in the interface locale (`uiLocale()`). The ISO day is read at
  midnight UTC and formatted in UTC, so no time zone moves it.
- An administrator also gets **Manage subscription** (`instance.block.manageSubscription`) when `billing_url` is an
  `http(s)` address, checked again here; it opens in a new tab, `rel="noopener noreferrer"`.
- The block message is one `<section role="alert">`, which also holds the logout button: labelled by `auth.logout`,
  it calls the layout's `logout()`. The page has no button to delete one's own account, though
  `DELETE /auth/users/me` stays allowed.
- It mounts its own `ToastContainer`: the `(app)` layout mounts one only with the app shell, which this page replaces,
  and the backup card reports its errors and a backup with warnings by toast.

### 💾 The backup section {: #backup-section }

When the answer's `backup_available` is `true`, and only then, a second `<section>` follows the alert, named by its
`<h2>` (`aria-labelledby`, text `instance.block.backupTitle`). It holds:

- `BackupDownloadCard` (`lib/features/backup/`), the same card as **Settings › Administration › Backup**: start a
  backup of the whole instance, follow it, download the archive, delete it;
- the backups already kept (`instance.block.keptBackupsTitle`), as `BackupList` with `allowRestore={false}`: download or
  delete, no restore.

The server decides who gets it (the administrators: see
[Instance Block](../../../architecture/security/instance-block.md#instance-block)); the page never guesses it from the role, so a
`false`, a missing field, a pending or a failed request mean no section, for an administrator too.

The section stays outside the `role="alert"` one, so a screen reader announces the block, not the card and its
progress. The card's
routes answer on a blocked instance: the four of the backup, and `GET /backup/instance/options`, the rules of a secure
backup's password.

Colours are colour roles only. The test ids are `instance-blocked`, `instance-blocked-description`,
`instance-blocked-deletion-date`, `instance-blocked-billing`, `instance-blocked-logout`, `instance-blocked-backup` and
`instance-blocked-kept-backups`; inside the backup section, the card keeps its own (`backup-download-card` and the
others).

---

## 🧪 Tests {: #tests }

- `./dev.py test front-utility component-unit` runs `InstanceBlockedPage.test.ts`, which mounts
  `BackupDownloadCardStub` (`frontend/src/__tests__/harness/`) in place of the card: it checks where the card goes and
  when, while `lib/features/backup/BackupDownloadCard.test.ts` covers what the card does.
- `./dev.py test front-utility core-unit` runs `instanceBlock.test.ts`: `isInstanceBlockedError()`, the flag and its
  reset at a change of account, and the face. A change through `instanceBlockState` shows in `instanceBlock.blocked`
  with nothing awaited, a block marked before the face loads is on from its first read, and one session reset, the
  plain module's, clears both.
