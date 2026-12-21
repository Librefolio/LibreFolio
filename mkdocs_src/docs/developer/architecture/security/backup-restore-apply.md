# 🔄 Applying a Restore at Start {: #backup-restore-apply }

A confirmed restore waits in a state file until the next start of the server, which swaps the data directory's folders
with the checked copy before any step reads the data. This page holds that half of
[Restoring a Backup](backup-restore.md#backup-restore): the state, the swap and its journal, the commit, the rollback. The code is
`apply.py` in `backend/app/services/platform/instance_backup/`.

## 📄 The Restore State {: #backup-restore-state }

One file holds the restore of a data directory, `.restore/restore.json` (`RestoreState`). It records the stage, who
confirmed it and when, the date and version of the backup, the journal of the swap, the boot that applied it, the reason
of a rollback, why a start left it waiting (`waiting`), and the session version given at the commit.

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> pending: waiting
    pending --> applying
    pending --> rolled_back: stage_missing, swap_failed
    applying --> applied
    applied --> committed
    applying --> rolling_back
    applied --> rolling_back
    rolling_back --> rolled_back
```

- **Written atomically.** A `.part` beside it, fsynced, then `os.replace` and an fsync of the folder: a reader, or the
  next start, finds the old state or the new one, never half of one. Mode `0600`.
- **Never through a link.** The file is opened with `O_NOFOLLOW`, and `.restore` must be a plain folder. A confirmation
  that finds a link or a file there is refused (`BackupPathError`, `500` `restore_folder_unusable`); a startup step logs
  an error and ignores the restore.
- **Private folders.** `.restore/` and the folders the restore makes in it are created `0700`
  (`paths.ensure_private_dir`).
- **Checked strictly.** A state is used only in the shape this LibreFolio writes: the journal may name only the four
  swapped folders, and the stage id must be 32 lowercase hexadecimal digits. So nothing read from a file of the data
  directory becomes a path outside the swap. Any other state is ignored, with an error logged.
- **One at a time.** While a restore is not finished (`pending`, `applying`, `applied`, `rolling_back`), another one is
  refused (`restore_already_pending`). Its checked copy is never dropped nor pruned, however old
  (`restore_jobs.remove_check`, `prune`).
- **The steps take turns** on an exclusive `flock` of `.restore/apply.lock`: the workers of one server run them one
  after the other. An ordinary start, with no restore, only finds that the state file does not exist: it creates no
  folder and no lock file.

### 🚫 What Cannot Be Read Is Not None {: #backup-restore-state-unreadable }

A state the file system cannot read is reported, never read as none: `EACCES` or `EPERM` on the file or on the search
of `.restore/`, `EIO`, a link swapped in as it is opened.

- **Who raises.** `_read_state` logs the error and raises `RestoreStateUnreadableError`, `restore_state_unreadable`,
  whose `reason` is the system's words, never a path. It goes through `read_restore`, `cancel_restore`,
  `prepare_restart` and `confirm_restore`: a `500` on the routes, exit `1` in `backup pending` and `backup restore`.
- **Read before the lock.** `cancel_restore` reads the state strictly before its lock, as `prepare_restart` does.
- **Still none.** A link or a folder in the file's place, or a content that does not validate, reads as none, as above.
- **Callers that read it as none**, the error logged: the startup steps (`apply_pending_restore`,
  `finish_pending_restore`), so a start applies nothing and goes on with the data as it is; the pruning
  (`protected_stage`); and the outcome route, which reads the state only for the ticket of a restart not expired, so
  no other caller makes LibreFolio read it nor log the error.

## 🔄 The Swap, the Journal and the Rollback {: #backup-restore-swap }

The startup step `pending-restore` (`app_lifespan.STARTUP_STEPS`, after `tool-catalog`, `sqlite-tmp` and `work-folders`,
before `data-directories` and `database`) applies a `pending` restore:

1. **It leaves it waiting**, with `waiting` recorded, in this order when:
    - the data directory's real path is not the one the restore was confirmed for (`other_data_directory`: a copy of
      the data directory);
    - the hosting provider blocks the instance (`instance_blocked`: `LIBREFOLIO_BLOCKED`, read at each start; a value
      that cannot be read counts as blocked);
    - another server process serves the data directory (`server_running`, see below);
    - a backup holds its lock (`backup_running`).
2. **It records it `rolled_back` without moving anything** when the checked copy is gone or changed (`stage_missing`),
   or when one of the four folders of the data directory is a link or a file (`swap_failed`).
3. **It writes the journal**, fsynced, before the first move: `applying`, the boot, and for each folder of
   `SWAPPED_FOLDERS` (`sqlite`, `custom-uploads`, `broker_reports`, `scenario_catalog`) whether the live one and the
   copy's existed.
4. **It moves**, by renames inside the data directory: each live folder to `.restore/previous/`, then the copy's in its
   place, with the mode the live one had. Then `applied`.

`secrets/`, `logs/`, `scheduler_state.json`, `backups/` and anything else in the data directory are never touched.

**The commit.** The step `restore-commit` (after `global-settings`) completes a restore `applied` by this boot. In one
transaction of the restored database it ends every session ([Session Revocation](sessions.md#session-revocation)) and
revokes the live one-time links ([Revocation](account-tokens.md#account-token-revocation)). Then it records
`committed` and removes `.restore/previous/` (the data of before only served to go back), the copy and its check
state. What a finished restore, `committed` or `rolled_back`, leaves behind, a later start removes too.

??? info "A restore waiting on a blocked instance"

    The undo of a swap and the commit still run on a blocked instance: the first repairs the data directory, and the
    block cannot change during one start. A restore can wait as long as the block lasts, and its copy keeps its disk
    space (an active restore's copy is never pruned; `backup pending --cancel` frees it).

    If LibreFolio was updated meanwhile, the step `database` of the first start after the unblock migrates the
    restored database, checked at the revision of then. The data of before stays in `.restore/previous/` until the
    commit, and a failure rolls back (`first_start_failed`).

### 🆔 The Boot {: #backup-restore-boot }

A start is known by the server's root process and by that process's creation time:

- **The root process** is `restart.server_pid()`: the parent that started this process through `multiprocessing` while
  it is alive, uvicorn's master with `--workers N` or its reloader, otherwise this process.
- **Its creation time** is read with psutil once per process, so that a reused pid is never taken for it and a clock
  step during a start does not make it another boot (`apply.current_boot()`, `boot_alive()`).
- **The workers of one server share the boot**: the first swaps, the others find the restore applied by their own boot.

### 🔒 Never Under a Running Server {: #backup-restore-serving-lock }

The step `serving-lock`, right after `data-directories` and before any step reads the data, gives every server process
a shared `flock` on the data directory itself (`hold_serving_lock()`; no file is created). The system releases it when
the process exits, however it ends.

- **The exclusive take.** `pending-restore` runs before `serving-lock`. Before it moves anything it takes the same lock
  exclusively, without waiting, until its last move (`_exclusive_serving_lock()`).
- **What it finds.** It cannot get the lock while another process serves. A process reaching `serving-lock` meanwhile
  waits until the folders have moved, so nobody reads them half moved.
- **Who serves.** A worker that uvicorn starts again beside its running siblings (after a crash, or with `SIGHUP` or
  `SIGTTIN`), or a second server on the same data directory. A pending restore then waits (`server_running`), and a
  restore that a dead start applied is not undone under such a process.
- **No `flock`.** Where it cannot be used (no `fcntl`, a file system without it), the lock finds nobody and a warning
  says so: the restore works as if there were no lock.

### ↩️ The Rollback {: #backup-restore-rollback }

The rollback is driven by what the files say, in the reverse order of the journal, and can be cut and run again.
Whatever stands in the data directory goes to `.restore/failed/`, and the folder in `.restore/previous/` comes back.

| A start finds | Reason | Then |
|---------------|--------|------|
| `applying` or `rolling_back` | A start died during the swap or a rollback (`swap_interrupted`, or the reason already recorded) | Only the rollback makes the data directory whole: it runs whoever serves, with the lock held exclusively when it can be |
| `applied` by a boot that is not running, no process serving | The first start on the restored data died before `restore-commit`, on a migration that fails or a damaged file (`first_start_failed`) | Rollback |
| An `OSError` during its own moves | `swap_failed` | Rollback at once; the start goes on with the data as it was |

**Fail closed.** `RestoreInUseError` (`restore_in_use`) stops the start rather than serve data whose restore is not
committed:

- in `pending-restore`, when the restore was `applied` by another boot that still runs, or by a dead one while a
  server process serves the data directory;
- in `restore-commit`, when it was `applied` by another boot.

A rollback that fails raises `RestoreApplyError` (`restore_apply_failed`). The data directory is half restored, so the
start stops, the state stays `rolling_back`, and every later start tries again.

## 🧪 Tests {: #backup-restore-apply-tests }

`./dev.py test services backup-apply` (`backend/test_scripts/test_services/test_backup_apply.py`): the state, the swap,
every rollback, the commit, the sessions and the links. The other restore tests are in
[Restoring a Backup](backup-restore.md#backup-restore-tests).
