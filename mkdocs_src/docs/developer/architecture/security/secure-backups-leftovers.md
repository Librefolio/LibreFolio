# 🧹 Backup Leftovers and Configuration Checks {: #secure-backups-upkeep }

Two safeguards around the [secure backups](secure-backups.md#secure-backups): what the server removes at every start
after a run killed outright, and the startup checks of the backup's configuration.

---

## 🧹 What a Run Killed Outright Leaves {: #backup-leftovers }

A run killed outright (a power cut, `kill -9`, a container stopped past its grace period) runs no clean-up. Three runs
of the backup keep clear data on disk while they work:

| Run | What it leaves in clear |
|-----|-------------------------|
| The check of a secure backup | Its decrypted copy, `<work>/jobs/check-<stage id>/archive.zip` (written through `archive.zip.part`), until it is unpacked: the backup's data, and the instance key when the backup carries it |
| `dev.py backup inspect` | A folder `<work>/jobs/inspect-<random>/` |
| A backup | The database's copy and the zip in its work folder, `<work>/jobs/backup-<id>/`; a secure one keeps the clear zip there until it is encrypted, then writes the envelope through `.lfbk.part` |

All three are in the [work folder](../database/data_directory.md#work-folder), outside the data directory. Two
startup steps remove them:

- **`work-folders`**, before the restore's steps and before anything reads the data: `sweep_work_folder()` empties
  `<work>/jobs/` (below).
- **`backup-leftovers`**, right after `restore-commit` (see the [startup steps](../overview/startup.md#startup-steps)):
  `sweep_backup_leftovers()` in `backend/app/services/platform/instance_backup/leftovers.py`, in a thread, for the
  states of the jobs and the checks, and the clear files it finds in the data directory.

**`sweep_work_folder()`** removes every entry of `<work>/jobs/`, folders with their content, but:

- the `backup-*` folders while the backups' run lock (`backups/.jobs/.lock`) is held;
- `upload/`, the `check-*` and the `stage-*` folders while the lock of the checks (`.restore/stage/.stage.lock`) is
  held;
- the `stage-<id>` copy of the restore not finished yet (`apply.protected_stage`), and every copy when the restore's
  state cannot be read;
- an `inspect-*` last modified less than `DECRYPT_FOLDER_LIFETIME` (one hour) before.

A `stage-<id>` copy it removes takes its check with it (`_forget_check`): the report in `.restore/stage/<id>/` and the
check's state, so that a check whose copy is gone cannot be confirmed any more. A failure there is a warning; the check
then goes when it expires.

It never removes the work folder itself, follows no link, and logs `Work folder emptied at startup` with `removed`,
`backup_running` and `check_running` when it removed something.

`sweep_backup_leftovers()` runs five parts, in this order:

1. **`restore`.** `restore_jobs.prune()`, as at the start of a check, then
   `restore_jobs.remove_stray_decrypted_archives()` (below).
2. **`decrypt_folders`.** `remove_stale_decrypt_folders()` on `backups/` (below).
3. **`jobs`.** `jobs.end_interrupted_jobs()`, then `jobs.remove_expired_jobs()` (below).
4. **`safety_backups`.** `retention.remove_stray_safety_backups()`: a restore's safety backup that no state names,
   once a restore was settled ([The Start That Applies It](backup-restore-apply.md)).
5. **`kept_backups`.** `retention.apply_cleanup()`: the kept backups the clean-up rules take, as the scheduler applies
   them ([Scheduler](../../backend/scheduler/index.md)).

**`prune()`.** While no check runs, a check still recorded as `running` is ended `failed`, `restore_interrupted`, its
copy and its upload removed; `prune()` returns how many it ended. What is older than `STAGE_LIFETIME` (24 hours) is
removed too.

**`remove_stray_decrypted_archives()`**, for a decrypted archive found inside a copy of `.restore/stage/`.

- It acts while `.restore/` and `.restore/stage/` are plain folders and the lock of the checks
  (`.restore/stage/.stage.lock`) is free.
- It removes `archive.zip` and `archive.zip.part` from every copy (a plain folder with a job-id name, the copy of a
  restore waiting for the next start included), each only when `lstat` finds a regular file: a link or a folder of
  that name stays.
- **Why the free lock suffices.** A check removes the decrypted archive once unpacked, or the whole copy on any error,
  always under that lock: with the lock free, one still there is what a killed run left.
- The rest of the stage, its report (and the `data/` a check of an earlier version unpacked there), stays: `prune()`
  removes it at its age.

**`remove_stale_decrypt_folders()`** removes with their content the entries of a folder named with a prefix that are
folders themselves (`lstat`, never followed) and were last modified more than `DECRYPT_FOLDER_LIFETIME` (one hour)
before. A younger one may be an `inspect` still running; a link or a file of that name stays.

- The sweep applies it to `backups/` with `.decrypt-*` (`DECRYPT_FOLDER_PREFIX`), the folders `inspect` made in the
  data directory before it used the work folder.
- `inspect` applies it to `<work>/jobs/` with `inspect-*` (`INSPECT_WORK_PREFIX`) before it makes its own folder: one
  rule, one home.

**`end_interrupted_jobs()`** acts while no run holds the run lock (`backups/.jobs/.lock`). Every job folder (a plain
folder with a job-id name) whose state reads `running` gets the end `get_job()` gives a run that died with its
process (`_end_interrupted()`):

- `failed`, `backup_interrupted`, `finished_at` now, its state written;
- then everything in the folder but `state.json` removed, and its work folder (`_remove_work_folder()`).

A state that cannot be read is left to the expiry.

**`remove_expired_jobs()`**, as at the start of every backup and in every scheduler run, removes the jobs that ended
more than `JOB_RETENTION` (one hour) ago with their work folders, and a folder whose state cannot be read once it is
that old. An interrupted
job's state stays for that hour, like any finished job's. A folder another process or a read removes meanwhile is
skipped. Both job functions act only while `backups/` and `backups/.jobs/` are plain folders: with `backups` a link,
`.jobs` in its target would look plain.

**A read of a job ends a dead run too.** `get_job()` (the Backup tab and the hosting panel following their jobs, the
downloads) ends it the same way, its work files included, without waiting for a restart.

## 📄 A State That Cannot Be Read {: #backup-unreadable-state }

A job state that cannot be read is no job, to that read and to every cleanup:

- a content that is no job's state (a document that is not a JSON object, or a date without a time zone, included);
- a folder, a link or a special file in its place;
- a file the server may not read.

`get_job()` answers `BackupJobNotFoundError`, so the routes answer `404` `backup_job_not_found`, never a `500`. It logs
one warning, `A backup job's state cannot be read`, with the job's id and the error's type name, never its content. A
start goes on, and the folder expires by its date.

The other errors of the disk, transient, stay as they come: a `500` the tab retries, which a «not found» would make it
forget.

**A restore check** whose state cannot be read is likewise none, `restore_stage_not_found`, in silence: a content that
is no check's state (a date without a time zone included), a folder, a link or a special file in its place, or no
permission to read it. The other errors of the disk reach the caller the same way: a `500` the tab retries.

- `prune` removes such a state, and one a writer killed outright left half written (`<id>.json.part`), once older than
  a check's lifetime and while no check runs.
- The report of a finished check that cannot be read is no report: the check is answered without it, never a `500`.

**One reader.** The state of a job or of a check, the report of a check and the outcome ticket of a restore are read
through `read_regular_file()`. It never follows a link, never waits on a FIFO, and closes its descriptor whatever
happens.

Without it, a folder in place of a state would leave a descriptor open at each read, and a FIFO would hold the read
forever: the start of a backup, the reads of the tab and the startup sweep included.

## 🛡️ Rules of the Sweep {: #backup-leftovers-rules }

- **Nothing a running process holds**: the run lock of the backups (a `dev.py backup create` running while the server
  starts keeps its job), the lock of the checks (a check of the command line or of the app), an `inspect` younger than
  an hour.
- **Nothing through a link**: a folder is acted on only when `lstat` finds a folder itself (`is_plain_dir()`), and an
  entry that is a link is never followed.
- **Never raises.** After `restore-commit`, a step that raises stops the start, and a cause that stays would stop every
  start ([Steps and Middleware: the Contract](../overview/startup.md#lifecycle-contract)). Each part runs in its own `try`.
- **A part that raises** is logged as an error, `A cleanup of backup leftovers failed`, with `part` (`restore`,
  `decrypt_folders`, `jobs`, `safety_backups` or `kept_backups`) and `error`, the exception's type name only: no path and no message. The
  next parts still run.
- **The log.** When something was ended or removed, one INFO line, `Backup leftovers removed at startup`, with
  `checks_interrupted`, `decrypted_archives`, `decrypt_folders`, `jobs_interrupted`, `jobs_expired`, `safety_backups`
  and `backups_cleaned`, in this order. A clean data directory, or one without `.restore/` and `backups/`, logs nothing.

Tests: `./dev.py test services backup-leftovers` (`backend/test_scripts/test_services/test_backup_leftovers.py`: each
part on its own, the locks held, the links, a part that raises, a clean data directory, the step); the order
`restore-commit` before `backup-leftovers` in `./dev.py test services backup-apply` (`test_backup_apply.py`, section
(j)).

## ⚙️ Configuration Checks of the Backup {: #backup-config-checks }

`backend/app/services/platform/instance_backup/checks.py` gives four checks in the shape of `ConfigCheck`
([Configuration Checks](configuration-checks.md#configuration-checks)), under the same rules: they change nothing,
never raise, and never put the token or a file's content in a result. With them, an unusable token, upload limit,
restore limit or recipient list shows in the start log, not only at the hosting panel's first call, the first restore
upload or the first check.

| `check_id` | State | `i18n_key` | `detail` | Severity |
|------------|-------|------------|----------|----------|
| `backup.panel_token` (reads `backup_download_token()`) | Neither `LIBREFOLIO_BACKUP_DOWNLOAD_TOKEN` nor its `_FILE` is set, the default: the panel's routes answer `404` | `backup.checks.panelToken.off` | — | `ok` (1) |
| `backup.panel_token` | A usable token | `backup.checks.panelToken.ok` | — | `ok` |
| `backup.panel_token` | `BackupConfigError` `BACKUP_DOWNLOAD_TOKEN_NOT_VISIBLE_ASCII`: a space, a tab or a character outside visible ASCII | `backup.checks.panelToken.notVisibleAscii` | — | `error` |
| `backup.panel_token` | `BackupConfigError` `BACKUP_DOWNLOAD_TOKEN_TOO_SHORT` | `backup.checks.panelToken.tooShort` | `{"minimum": 32}` | `error` |
| `backup.panel_token` | `SecretFileError`: the `_FILE` cannot give the token | `backup.checks.panelToken.unreadable` | `{"reason": …}`, the error's text: the variable and the path, never the content | `error` |
| `backup.upload_limit` (reads `backup_max_upload_mb()`) | A limit, the managed profile's 500 included | `backup.checks.uploadLimit.limited` | `{"limit_mb": n}` | `ok` |
| `backup.upload_limit` | No limit: `0`, or unset in the self-hosted profile | `backup.checks.uploadLimit.unlimited` | — | `ok` |
| `backup.upload_limit` | `BackupConfigError` `BACKUP_MAX_UPLOAD_MB_INVALID`: not a whole number | `backup.checks.uploadLimit.invalid` | — | `error` |
| `backup.upload_limit` | `ProfileDefaultError` (2) | `backup.checks.uploadLimit.profileTable` | — | `error` |
| `backup.restore_limit` (reads `backup_max_restore_mb()`, [The Restore Limit](restore-check.md#backup-restore-limit)) | A limit: the value set, or, while it is unset outside `selfhosted`, 8 times the upload limit, 4000 in `managed` | `backup.checks.restoreLimit.limited` | `{"limit_mb": n}` | `ok` |
| `backup.restore_limit` | No limit: `0`, unset in the self-hosted profile, or unset with an upload limit of `0` | `backup.checks.restoreLimit.unlimited` | — | `ok` |
| `backup.restore_limit` | `BackupConfigError` (3) | `backup.checks.restoreLimit.invalid` | `{"variable": …}`, from `exc.variable` | `error` |
| `backup.restore_limit` | `ProfileDefaultError`: while it is unset outside `selfhosted`, the upload limit's entry of `ENVIRONMENT_PROFILE_DEFAULTS` is missing or of the wrong type | `backup.checks.restoreLimit.profileTable` | — | `error` |
| `backup.recipients` (reads `backup_recipients()`, [Sealed Backups](sealed-backups.md#sealed-backups)) | One or two usable `age1…` recipients | `backup.checks.recipients.ok` | `{"count": n}` | `ok` |
| `backup.recipients` | Unset, and `backup_requires_recipients()` false (any profile but `managed`): the panel's backups are clear zips | `backup.checks.recipients.off` | — | `ok` |
| `backup.recipients` | `BackupConfigError`: `BACKUP_RECIPIENTS_INVALID`, `BACKUP_RECIPIENTS_TOO_MANY` or `BACKUP_RECIPIENTS_DUPLICATE` | `backup.checks.recipients.invalid` | `{"reason": …}`, the error's `code`, never the value | `error` |
| `backup.recipients` | Unset in the `managed` profile: the panel never gets a clear zip there | `backup.checks.recipients.missingManaged` | — | `error` |

1. A default start logs nothing new, as email off is `ok` too.
2. The entry of `ENVIRONMENT_PROFILE_DEFAULTS`, asked only while the variable is unset, is missing or of the wrong
   type ([Settings](../settings/index.md)).
3. `BACKUP_MAX_RESTORE_MB_INVALID`, not a whole number (`variable`: `LIBREFOLIO_BACKUP_MAX_RESTORE_MB`); or, while it
   is unset outside `selfhosted`, the upload limit's `BACKUP_MAX_UPLOAD_MB_INVALID` (`variable`:
   `LIBREFOLIO_BACKUP_MAX_UPLOAD_MB`).

**In `CONFIG_CHECKS`.**

- `BACKUP_CONFIG_CHECKS = (check_panel_token, check_upload_limit, check_restore_limit, check_recipients)` is unpacked
  in `CONFIG_CHECKS` right after `check_test_mode`, the last of the platform's. The accounts' `ACCOUNTS_CONFIG_CHECKS`
  and the email service's `*EMAIL_CONFIG_CHECKS` follow and close the tuple.
- The startup audit logs their error states as errors, each with its `summary`, a line naming its variable (quoted in
  «Startup Checks» of [Configuration](../../../admin/configuration_security/startup_checks.md#startup-checks)), and the start goes on.
- The routes keep their own behaviour: `503`, and their own error line at each call.

**The import.** `config_audit` imports this module to build its tuple, so `checks.py` imports `ConfigCheck` only when
a check runs, as the email service's `checks.py` does ([Email Service](../../backend/email/configuration.md#configuration-checks)):
either module can be imported first.

**The messages.** `backup.checks.*`, in the `backup` i18n subsystem, written whole in the module for the i18n usage
scan. The «Security» tab of Settings › Administration shows them, from
[`GET /security/checks`](configuration-checks.md#security-checks-endpoint).

Tests: `./dev.py test services backup-checks` (`backend/test_scripts/test_services/test_backup_checks.py`) and
`./dev.py test services config-audit`.
