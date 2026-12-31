# 💾 Restoring a Backup {: #backup-restore }

A restore of the whole instance comes in two moves, and neither touches the live data:

1. **The check** unpacks an archive into a copy in the work folder, `<work>/jobs/stage-<stage id>/`, brings it to
   this LibreFolio's revision and checks it; its report stays in `.restore/stage/<stage id>/`
   ([The Copy and Its Room](restore-check.md#restore-copy)).
2. **The confirmation** records the restore. The next start of the server applies it, before any startup step reads
   the data ([Applying a Restore at Start](backup-restore-apply.md#backup-restore-apply)).

```mermaid
flowchart LR
    A[Upload and check] --> B[Confirm]
    B --> C[("restore.json<br/>pending")]
    C --> D[Restart]
    D --> E[Start: replace]
    E --> F{First start<br/>completes?}
    F -- yes --> G[committed]
    F -- no --> H[rolled_back]
    D -. ticket .-> I[Outcome]
```

| Code | What it holds |
|------|---------------|
| `backend/app/services/platform/instance_backup/` | `apply.py` (the state, the rollback, the commit), `restore_room.py` (the kept backups that may go for the safety backup), `replace.py` (the safety backup, the replacement, the way back), `restart.py`, `restart_request.py` (the restart the command line asks for), `outcome.py` (the ticket of the outcome), `restore_jobs.py` (the checks of the API), `paths.py`, `instance_backup/totals.py` |
| `backend/app/api/v1/backup/restore.py` | The routes |
| `backend/app/launcher.py` | The server's process, which starts it again in place |
| `scripts/backup_cli.py`, `backup_room.py`, `backup_restart.py` | The command line; what it says and asks about the kept backups; its restart and the wait for the outcome |

The administrator's side is «Restore an Archive» in [Command-Line Tools](../../../admin/cli_tools/index.md).

## 🧮 The Control Totals of the Copy {: #backup-restore-totals }

Once the copy is up to date, the check compares the ledger's control totals
([Ledger Control Totals](../../backend/financial_math/ledger_totals.md#ledger-totals)) that the backup recorded in its manifest with
the copy's (`instance_backup/totals.py`). A difference is a warning (`control_totals_changed`), never a refusal, since a
migration may correct data.

- **The copy's totals** come from `compute_control_totals()`
  (`backend/app/services/financial_math/ledger_totals.py`), like the snapshot's at the backup, on an engine of their
  own over an immutable, read-only connection (`mode=ro&immutable=1`).
- **Why a separate engine.** Every engine of the process sets the journal mode when it connects (`set_sqlite_pragma`,
  `db/session.py`), which a plain read-only connection to a rollback-journal file refuses.
- **The manifest's totals** go as they are to `ControlTotals.from_json()`. It reads an amount only as plain decimal
  text, at most 60 digits on each side of the point, and refuses anything else before reading it. An exponent an
  archive recorded is never expanded: the comparison is then `absent`.
- **One reader for both sides.** The rule lives in `from_json()` only; `compare_totals()` does not repeat it, and the
  copy's own totals go through the same reader.
- **A total that cannot be read back** (more than 60 digits, as an exact huge quantity of an old or hand-edited
  database gives) makes the comparison `unreadable`, with the warning «The control totals of the copy cannot be read:
  they are not compared». It is never a failed check.

## 🔐 The Routes {: #backup-restore-routes }

Every route under `/backup/restore` requires an administrator (`require_admin`), except `GET /backup/restore/outcome`,
which takes the one-time ticket of a restart instead ([The Outcome Ticket](#backup-restore-outcome)). That route is
also the only one in `ALLOWED_WHEN_BLOCKED` ([Instance Block](instance-block.md#instance-block)). An error answers
`{"detail": {"code": …, "message": …}}` (`coded_http_error`, `utils/runtime/http_errors.py`), never with a path of the server in it.

| Route | What it does | Success |
|-------|--------------|---------|
| `PUT /backup/restore/upload`, `POST /backup/restore/stage`, `GET /backup/restore/stage/{stage_id}` | Upload an archive and check it on a copy. The password of a secure backup comes with `POST /backup/restore/stage`, tried in the request ([Secure Backups](secure-backups.md#secure-backups)) | |
| `DELETE /backup/restore/stage/{stage_id}` | Drops an ended check and its copy | |
| `POST /backup/restore/stage/{stage_id}/confirm` | Confirms the restore of a finished check | `202` `RestoreStatus`, the administrator's username in `confirmed_by` |
| `GET /backup/restore/status` | The restore's state (below) | `RestoreStatus` |
| `DELETE /backup/restore/pending` | Drops the restore waiting with its checked copy and its check record, as `backup pending --cancel` does | `204` |
| `POST /backup/restore/restart` | Stops the server so that it applies the restore waiting ([The Restart](#backup-restore-restart)) | `202` `RestoreRestartAccepted`: the `RestoreStatus` and `outcome_ticket`, `Cache-Control: no-store` |
| `GET /backup/restore/outcome` | No session: the ticket of the restart in the `X-Restore-Ticket` header ([The Outcome Ticket](#backup-restore-outcome)) | `200` `RestoreOutcome`, `Cache-Control: no-store` |

**`RestoreStatus`.** It tells of the restore tried last, also when one undone gave back the restore before it
([A Second Restore](instance-block.md#restore-owner-owed)); the hosting panel's views then tell of the one given back. Its
`state` is `none`, `pending`, `in_progress` (`applying`, `applied` or `rolling_back`), `committed` or `rolled_back`, with
`reason`, and `safety_backup_restored` when a rollback put the data back from the
[safety backup](backup-restore-apply.md#backup-restore-safety-backup). A restore a start left waiting also carries
`waiting`: `backup_running`, `other_data_directory`, `server_running`, `instance_blocked` or `no_space` (no room for
the safety backup). The hosting panel's views carry `waiting` and `safety_backup_restored` as they are.

Three more fields are in the status and in the outcome of a restart, for a restore that ended
`allowed_backups_not_enough`: `removed_backups`, when some backups went all the same (one of them could not be deleted, or
the estimate fell short), and otherwise `missing_bytes`, the room its safety backup still lacked. Beside either,
`stuck_backups` counts the allowed backups that could not be deleted; the state holds their ids. They are left out of every
other answer, and the hosting panel's status has none of them.

**`space`**, for a restore waiting with `no_space`, says what it needs now (`restore_room.told()`): `remedy`
(`allow_removing_backups`, `free_space` or `restart`), `missing_bytes`, whether the yes was given (`allowed`) and the
backups it is about (`backup_ids`, the newest first). It is left out when the last start could not measure the room.

**`RestoreOutcome`** holds `state` (`pending`, `in_progress`, `committed` or `rolled_back`), `reason`, `waiting` and
`safety_backup_restored`, and what the safety backup's room needs or lacked ([The Outcome Ticket](#backup-restore-outcome)),
nothing else. The route answers as often as asked until the ticket expires, a final outcome included.

### 🔑 The Password of the Owner's Account {: #backup-restore-owner-password }

On a managed instance the confirmation names the account of the backup that becomes the owner's (`owner_user_id`). With
`owner_password`, that account's password in the backup, the account keeps it; without, the restore closes it and the
owner gets a link ([The Owner's Way In](backup-restore-apply.md#backup-restore-owner-links)).

- **Only from the current owner.** Any other administrator gets `403` `owner_password_not_owner`, whatever they typed,
  and no try is counted. The report tells the page in `owner_choice.may_use_password`, and in each candidate's
  `has_password`.
- **Looked at last** (`_prove_owner_password()`, `apply.py`), on the checked copy, once everything else allows the
  restore: a confirmation refused for another reason counts no try. The tries are
  [limited](restore-check.md#restore-verify-password).
- **Only the yes is kept**, `owner_password_proved` in the restore's state. The password is never stored, logged or
  sent back, nor is anything made from it.

In the app, `OwnerChoiceModal.svelte` asks for both. The command line and the hosting panel name no account and take no
password.

### ❌ Refusals and Failures {: #backup-restore-route-errors }

| Route | Answer | When |
|-------|--------|------|
| `POST …/stage` | `507` `no_space` (the check's own code) | A full disk or quota at its start (its folders, its first state) |
| `POST …/stage` | `500` `stage_failed` | Any other failure of the file system at its start: permissions, a read-only disk, `EIO` |
| `POST …/stage` | `503` `backup_restore_unavailable` | The restore limit cannot be read (`_restore_limit()`, [The Restore Limit](restore-check.md#backup-restore-limit)): no check starts |
| `DELETE …/stage/{stage_id}` | `409` `restore_pending` | The copy belongs to a restore not finished yet |
| `…/confirm` | `404` `restore_stage_not_found`, `410` `restore_stage_expired` | No such check, or it expired |
| `…/confirm` | `409` `restore_stage_running`, `restore_not_restorable`, `restore_stage_outdated`, `restore_already_pending` | The check still runs; it refused the archive or found what forbids a restore; LibreFolio was updated since the check; another restore waits |
| `…/confirm` | `409` `backups_not_removable` | `allow_removing_backups` names what is not a kept backup a restore may delete, one deleted meanwhile included; or the disk filled up since the check, and the room of now needs one it does not name, or more than all of them (`restore_room.outgrown`). Nothing is written, and the check still stands |
| `…/confirm`, managed instance | `409` `owner_choice_required`, `owner_choice_invalid`, `owner_email_not_set` | No owner's account named; one the report does not offer; no `LIBREFOLIO_ADMIN_EMAIL`. Only a restore confirmed from the app answers these: the hosting panel and the command line name no account, and without the variable they confirm the restore with no owner |
| `…/confirm`, managed instance | `409` `owner_conflict` | The backup's accounts would defeat the owner's assignment. The hosting panel's confirmation answers it too |
| `…/confirm`, managed instance | `400` `owner_password_wrong`, `409` `owner_no_password`, `403` `owner_password_not_owner` | Not the password of the account in the backup; an account that has none; an administrator who is not the owner now. Nothing is confirmed, and the check still stands |
| `…/confirm` and `…/verify-password`, managed instance | `429` `TOO_MANY_ATTEMPTS`, with `Retry-After` | [Too many wrong passwords](restore-check.md#restore-verify-password) |
| `…/confirm` | `400` `owner_choice_not_applicable` | An owner's account, or a password for it, on an instance that is not managed |
| `…/confirm` | `500` `restore_folder_unusable` | `.restore` is not a plain folder ([The Restore State](backup-restore-apply.md#backup-restore-state)) |
| `…/confirm` | `507` `backup_no_space` | A full disk or quota anywhere in the confirmation: the `.restore` folder, the lock, the state's write |
| `…/confirm` | `500` `restore_confirm_failed` | Any other failure of the file system |
| `DELETE …/pending` | `404` `restore_not_pending` | No restore waits |
| `DELETE …/pending` | `500` `restore_cancel_failed` | The file system fails before the restore is dropped (its lock, or removing its state): the restore still waits |
| `…/restart` | `409` `restore_not_pending` | No restore waits |
| `…/restart` | `409` `backups_not_removable` | `allow_removing_backups` as at `…/confirm`, and always for a restore the hosting panel confirmed. Nothing is written, no restart, the restore still waits |
| `…/restart` | `500` `restore_restart_failed` | The ticket cannot be written, a full disk included: no restart, no ticket, the restore still waits |
| `…/restart` | `500` `restore_folder_unusable` | `.restore` is not a plain folder: no restart, no ticket, the restore still waits |
| `…/status`, `…/confirm`, `DELETE …/pending`, `…/restart` | `500` `restore_state_unreadable` | The file system cannot read the state ([What Cannot Be Read Is Not None](backup-restore-apply.md#backup-restore-state-unreadable)) |
| `GET …/outcome` | `404` `restore_outcome_not_found` | Any ticket that does not give the outcome |

What the server logs, and what stays:

- **The check.** `no_space` logs a warning, `A check of a backup archive could not start: not enough free space`;
  `stage_failed` an error, `A check of a backup archive could not start`, with the error's type and the system's
  reason; `backup_restore_unavailable` («The restore limit of this instance cannot be read») an error. In all three
  the upload stays, for another try.
- **The confirmation.** `backup_no_space` logs a warning, `A restore could not be confirmed: not enough free space`;
  `restore_confirm_failed` an error, `A restore could not be confirmed`, with the type and reason. Nothing is
  confirmed, since the state is written last and atomically; the check and its copy stay, and the same confirmation
  answers `202` once the failure is gone.
- **The cancel.** `restore_cancel_failed` logs an error, `A pending restore could not be cancelled`. Once the state is
  dropped, `apply.cancel_restore(drop_copy=True)`, behind the route and the command alike, never raises: a copy it
  cannot remove is a warning, `The copy of a cancelled restore could not be removed: it goes when its check expires`,
  with `stage_id` and the error. The route answers `204`, and `prune` removes the copy at its age.
- **After a cancel**, confirming that check again answers `404` `restore_stage_not_found`.
- **The restart.** `restore_restart_failed` logs an error, `The ticket of the restore's outcome could not be written:
  no restart`, with the type and reason. The restore card has its own sentence for it.
- **An unreadable state.** `GET …/status` answers «The state of the restore cannot be read: the server's log has the
  cause», never `none`. The confirmation writes nothing: the restore the state holds may be half applied, and its
  journal must not be overwritten. The cancel leaves the state, the copy and the ticket untouched; the restart writes
  no ticket and does not restart.

### 💽 A Full Disk {: #backup-restore-no-space }

A full disk or quota that a backup route meets before it answers is a `507`. `jobs.out_of_space()` recognises it:
`ENOSPC` or `EDQUOT` in the error or one of its causes, or SQLite's `SQLITE_FULL`. Its code is `backup_no_space` for an
upload, at the start of a backup and at the confirmation of a restore, and `no_space` at the start of a check, the code
of a check that runs out of space.

`UploadWriter` (`restore_jobs.py`) maps a full disk met anywhere in the upload to `UploadNoSpaceError`: from the
creation of its folder, `<work>/jobs/upload/` in the [work folder](../database/data_directory.md#work-folder), to the
end of the file, its `fsync` and `close` included (a network file
system or a quota may report it only there). It takes its descriptor before closing it, so that `abort()` never closes
it twice: nothing of the upload is left.

### 📏 The Upload Limit {: #backup-restore-upload-limit }

Every `RestoreStatus` carries `upload_limit_mb`, the largest archive `PUT /backup/restore/upload` accepts at the time
of the answer, in megabytes: `0` for no limit, `null` when the limit cannot be read. The upload then answers `503`
`backup_upload_unavailable`, and an error naming the variable is logged.

The limit cannot be read when:

- `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB` is not a whole number (`BackupConfigError`);
- `ENVIRONMENT_PROFILE_DEFAULTS` gives the active profile no value for it (any profile but `selfhosted`), or a value of
  the wrong type (`ProfileDefaultError`, [Settings](../settings/index.md)).

`_upload_limit()` and `_readable_limit_mb()` in `restore.py` treat the two alike, so the status still answers `200`.
The startup checks report it too (`backup.upload_limit`,
[Configuration Checks of the Backup](secure-backups-leftovers.md#backup-config-checks)).

### ⌨️ The Command Line {: #backup-restore-cli }

On the server, `./dev.py backup restore ARCHIVE` confirms as `cli`, once the word `restore` is typed at a terminal or
with `--yes`. `./dev.py backup pending [--cancel]` shows the restore, or drops it with its copy.

The command prints what it reads from an archive or from the restore's state (versions, revision, table and
administrator names, who confirmed, the data directory's path) through `_safe()` in `scripts/backup_cli.py`. Every
character that is not printable, control characters and escape sequences included, becomes `?`, so an archive cannot
drive the operator's terminal.

## 🔌 The Restart {: #backup-restore-restart }

A restore is applied at a start, never while the server serves.

1. `POST /backup/restore/restart` answers `202` with the restore waiting and the ticket of its outcome
   ([The Outcome Ticket](#backup-restore-outcome)). Its optional body, `{"allow_removing_backups": [...]}`, is the yes for a
   restore that waits for room, saved before the ticket: `409` `backups_not_removable` changes nothing and does not
   restart, and a restart that fails after it leaves the yes in place.
2. Once the answer is sent, a `BackgroundTask` calls `restart.request_restart()`, which logs a warning and signals the
   server's root process (`restart.server_pid()`, as for [the boot](backup-restore-apply.md#backup-restore-boot)):
   SIGUSR1 when that process is the launcher itself (`LIBREFOLIO_LAUNCHER_PID`), the request file and SIGTERM when it
   is the launcher seen from a worker ([The Launcher](#backup-restore-launcher)), SIGTERM otherwise.
3. uvicorn shuts down, its workers included. The shutdown budget bounds the stop («Stopping the Server» in
   [Configuration](../../../admin/configuration_security/shutdown.md#shutdown)).

- **Only to apply a restore.** The route answers `409` `restore_not_pending` unless a restore waits; on a blocked
  instance it is refused like the others.
- **Testable.** The signal goes through `restart.send_signal`, `os.kill` by default, read at each call: the tests
  replace it and never stop a real server.
- **The whole server.** Since the signal goes to the root process, the next start is one of the whole server, which
  finds no sibling holding the serving lock. uvicorn's `SIGHUP` is not one: it replaces the workers one at a time, each
  new one started before the old one ends, so the restore keeps waiting (`server_running`).

### ⌨️ The Command Line's Request {: #backup-restore-request }

`dev.py backup restore` runs in a process of its own, sometimes in another container, and cannot know the server's root
process. It signals nothing: it leaves a request that the server takes (`restart_request.py`).

```mermaid
sequenceDiagram
    participant C as backup restore
    participant R as .restore/
    participant S as A server process
    C->>R: restart-request.json
    S->>R: looks every 2 s, removes it
    S->>R: restart-answer.json
    S->>S: request_restart()
    C->>R: reads the answer, then restore.json until it is settled
```

- **One taker.** Every process looks; the one whose `unlink` succeeds has taken the request.
- **The answer first.** Without a written answer nothing restarts: the command tells the operator to restart by hand
  when nobody answers within 10 seconds, or when the request was taken and dropped, and withdraws it.
- **Refusals** (`apply.restart_refusal()`): `not_applicable`, `other_data_directory`, `instance_blocked`,
  `copy_missing`. Only a pending restore with `confirmed_via` `cli` is restarted: one the hosting panel or the app
  confirmed waits for its own restart. `backup pending` never leaves a request.
- **One minute.** A request older than that is removed and never obeyed, so one left behind restarts nothing.
- **Is there a server?** `apply.serving_now()` asks for the serving lock under `apply.lock`, without waiting. A start
  asks the same under the same lock, so the question never makes it find «a server serves».
- **Not suspended meanwhile**: a waiting request is a busy check of the idle monitor.

### 🚀 The Launcher {: #backup-restore-launcher }

The Docker image's command is `python -m backend.app.launcher <uvicorn's arguments>` (`backend/app/launcher.py`):
uvicorn in the launcher's own process. `dev.py server` calls the same `main()` (not under coverage), with `--reload`
or `--workers` as asked; the tests cover a single uvicorn, two workers and the reloader.

- **SIGUSR1** calls uvicorn's own SIGTERM handler, so uvicorn shuts down as for any stop. Once it returned `0`, the
  launcher replaces itself with a new copy (`os.execve`): the same pid (PID 1 stays PID 1), the same work folder, where
  the copy waits. `LIBREFOLIO_BOOT_GENERATION` grows by one.
- **With `--workers` or `--reload`** uvicorn's supervisor runs in the launcher's process and drops SIGUSR1. A worker
  then creates the request file the launcher names (`LIBREFOLIO_RESTART_REQUEST`, `librefolio-restart-<uid>-<pid>` in
  the temporary folder) and sends SIGTERM. Once uvicorn returned, the launcher removes the file and starts again in
  place. A file left by an earlier run is removed at the start, and one whose SIGTERM could not be sent is removed at
  once.
- **The listening socket.** Before the `execve`, the launcher closes the inheritable sockets opened since it started:
  with workers, uvicorn's own would hold the port. A descriptor the launcher was started with (`--fd`) stays.
- **SIGTERM, SIGINT**: uvicorn shuts down, and the launcher exits with `143` or `130`. A stop during a restart's
  shutdown wins; with workers the supervisor keeps the stop signals, so the server starts again and its supervisor
  stops it once more.
- **Before uvicorn** it stops with `78` on a data directory where
  [an earlier version left a restore half way](backup-restore-apply.md#backup-restore-earlier).
- **A start that fails** (uvicorn's exit code not `0`, such as a first start on the restored data that fails) is never
  started again: the launcher exits with that code, and the supervisor decides.
- **Never SIGUSR1 elsewhere.** `request_restart()` sends it only to the launcher's pid: any other process would end
  without its shutdown. Without SIGUSR1 (Windows) it sends SIGTERM.

Two cases leave the next start to the supervisor:

- **Without the launcher**, as with uvicorn started by hand, the SIGTERM ends the server, and only a supervisor that
  starts it after any stop (Docker's `restart: unless-stopped`, both compose files of the repository; systemd's
  `Restart=always`) brings it back.
- **A start that fails** ends the launcher with uvicorn's code; the rollback happens at the start after it.

Without a supervisor a server that stopped stays stopped until someone starts it, and the restore, or its rollback,
is applied then.

## 🎫 The Outcome Ticket {: #backup-restore-outcome }

A restore ends every session, and without `JWT_SECRET` every start does too. Once the server is back, the page that
asked the restart cannot tell from its session what became of the restore. So the restart request hands it a one-time
ticket (`instance_backup/outcome.py`), and `GET /backup/restore/outcome` tells the holder of that ticket, without a
session, the state of that restore and nothing else.

- **Issued** by `POST /backup/restore/restart`, before the stop is scheduled, under the restore's lock
  (`apply.prepare_restart`), so that two restart requests take turns and no cancel or confirmation comes in between.
  It is `secrets.token_urlsafe(32)`, 256 random bits, returned once in `outcome_ticket`. When it cannot be written, the
  route answers `500` and the server keeps running.
- **Kept as a hash.** Only its SHA-256 is stored, in `.restore/outcome-ticket.json` (`OutcomeTicket`), with the stage
  of its restore, `issued_at` and `expires_at`: `0600`, written atomically, never through a link, read only in the
  shape this LibreFolio writes.
- **Survives the restart.** `.restore` is never replaced, so the ticket outlives the restart, the replacement, the commit and a
  rollback.
- **In a header.** The page sends it in `X-Restore-Ticket`, never in the URL, which the access log records
  ([Request Logs](logs-and-output.md#request-logs)). The route ignores the query string, and a `?ticket=…` typed by
  hand is written there as `***`. LibreFolio never logs it, and the page keeps it in memory only.
- **One restore, one hour.** It answers only for the restore of its stage, until one hour after the restart request
  (`OUTCOME_TICKET_TTL`), room for a first start that migrates a large database. It answers as often as it is asked,
  a final outcome (`committed`, `rolled_back`) included.
- **Why not once.** Were a final answer read only once, losing it to a connection reset while LibreFolio starts would
  leave the retry a `404`. The page would fall back on its session, which reads «restored» after a rollback without
  `JWT_SECRET`.
- **One ticket per restart.** A new restart request replaces it; a new confirmation and a cancel, from the API or the
  command line, remove it, and so does its holder presenting it expired.
- **One answer for every miss.** No ticket, a malformed one, an unknown one (never issued, replaced or removed), an
  expired one (then removed) or one of another restore: the same `404` `restore_outcome_not_found`.
- **Nothing to probe.** The hashes are compared in constant time (`hmac.compare_digest`), and a wrong ticket changes
  nothing: the route removes a ticket only when its own holder presents it expired. The ticket is checked before the
  state of the restore, so a caller without the ticket of a restart not expired never makes LibreFolio read that
  state, nor log that it cannot.
- **Nothing more.** `RestoreOutcome` holds `state`, `reason`, `waiting` and `safety_backup_restored`, and the
  room: `remedy` and `missing_bytes` in `space`, or the three numbers of `allowed_backups_not_enough`. No name, date,
  version or path, and never which backups, nor whether a yes was given.

**A ticket file that cannot be read.** Any well-formed ticket reaches the file without a session. So a file that cannot
be read (a link included) or is not in its shape is logged as an error once per data directory in each server process,
then at `debug` while the same failure lasts. A failure of another kind, or one after the file was written, removed or
read successfully, is logged as an error again.

**The page's fallback.** When the route answers `404`, `401` or `423` (a ticket expired, replaced or removed, a server
without the route, a proxy in between), the page falls back on `GET /backup/restore/status` with its session. There a
`401` means that the session ended (`restoreOutcome()`, `frontend/src/lib/features/backup/backupApi.ts`).

## 🧪 Tests {: #backup-restore-tests }

- `./dev.py test services backup-apply` and `backup-replace`: the state, the safety backup, the replacement and the
  rollback ([Applying a Restore at Start](backup-restore-apply.md#backup-restore-apply-tests)).
- `./dev.py test services launcher`: the restart in place.
- `./dev.py test services backup-outcome` (`backend/test_scripts/test_services/test_backup_outcome.py`): the ticket.
- `./dev.py test api backup-restore-apply`: the routes, the ticket, the signal recorded and never sent.
- `./dev.py test services backup-owner-password` and `api backup-owner-password`: the owner's password at the
  confirmation and at the commit, its refusals, the count shared with `verify-password`.
- `./dev.py test utils backup-cli-restore`: the command line.
- `./dev.py test services backup-restart-request` and `utils backup-cli-restart`: the command line's request, on the
  server's side and on the command's, without a server.
- `./dev.py test e2e backup-restore-restarts`: `restore --yes` against a real server, with one worker and with two.
- `./dev.py test e2e backup-roundtrip`: a populated instance backed up, restored on an empty one, then started in a
  fresh process.
