# 🔄 Applying a Restore at Start {: #backup-restore-apply }

A confirmed restore waits in a state file until the next start of the server. Before any step reads the data, that
start makes a safety backup of the data as it is, then replaces the data directory's folders with the checked copy.
This page holds that half of [Restoring a Backup](backup-restore.md#backup-restore): the state, the safety backup, the
replacement and its journal, the commit, the rollback. The code is `apply.py` and `replace.py` in
`backend/app/services/platform/instance_backup/`.

## 📄 The Restore State {: #backup-restore-state }

One file holds the restore of a data directory, `.restore/restore.json` (`RestoreState`). It records the stage, who
confirmed it and when, the date and version of the backup, the journal of the run (`swap`, `replaced`), the safety
backup (`safety_backup`), the boot that applied it, the reason of a rollback, whether it put the data back from the
safety backup (`safety_backup_restored`), why a start left it waiting (`waiting`), and the session version given at the
commit.

```mermaid
stateDiagram-v2
    [*] --> pending
    pending --> pending: waiting
    pending --> rolled_back: stage_missing, swap_failed, stage_expired, allowed_backups_not_enough
    pending --> applying: safety backup checked
    applying --> applied
    applied --> committed
    applying --> rolling_back
    applied --> rolling_back
    rolling_back --> rolled_back: from the safety backup
    committed --> [*]: safety backup deleted
    rolled_back --> [*]: safety backup deleted
```

- **Written atomically.** A `.part` beside it, fsynced, then `os.replace` and an fsync of the folder: a reader, or the
  next start, finds the old state or the new one, never half of one. Mode `0600`.
- **Never through a link.** The file is opened with `O_NOFOLLOW`, and `.restore` must be a plain folder. A confirmation
  that finds a link or a file there is refused (`BackupPathError`, `500` `restore_folder_unusable`); a startup step logs
  an error and ignores the restore.
- **Private folders.** `.restore/` and the folders the restore makes in it are created `0700`
  (`paths.ensure_private_dir`).
- **Checked strictly.** A state is used only in the shape this LibreFolio writes: the journal may name only the four
  replaced folders, the stage id must be 32 lowercase hexadecimal digits, and the safety backup must be a kept folder
  name of `backups/` with a plain `.zip` name and a SHA-256 (`SafetyBackupRef`). So nothing read from a file of the data
  directory becomes a path outside the restore. Any other state is `invalid`
  ([below](#backup-restore-state-unreadable)).
- **One at a time.** While a restore is not finished (`pending`, `applying`, `applied`, `rolling_back`), another one is
  refused (`restore_already_pending`). Its checked copy is never dropped nor pruned, however old
  (`restore_jobs.remove_check`, `prune`, `sweep_work_folder`), and its safety backup is never taken by the clean-up of
  the kept backups (`protected_backup`, read by `retention.apply_cleanup`). When the state cannot be read, or
  there is none, `protected_backup` answers `EVERY_SAFETY_BACKUP`, and no `pre-restore` backup is removed.
- **The same stage confirmed again** is `restore_already_pending` before anything else is looked at, since a check
  expires before its confirmation does. The hosting panel gets `202` with the status.
- **A safety backup nobody names goes at the start.** A start killed between its safety backup and the journal, or a
  restore settled without removing its own, leaves a `pre-restore` backup no state names. The start's sweep removes it
  (`retention.remove_stray_safety_backups`), but only once the state says a restore was settled (`committed` or
  `rolled_back`). A pending restore may be making its own in another process. With no state at all (a cancel, or an
  unreadable state set aside by `--recover previous`), a safety backup may be the only copy of the data of before: it
  stays a kept backup.
- **The steps take turns** on an exclusive `flock` of `.restore/apply.lock`: the workers of one server run them one
  after the other. An ordinary start, with no restore, only finds that the state file does not exist: it creates no
  folder and no lock file.

### ⏰ Valid 24 Hours {: #backup-restore-expiry }

A restore still `pending` 24 hours after its confirmation (`CONFIRMATION_LIFETIME`) reads as `rolled_back`,
`stage_expired`: applied days later, it would replace data written since. One confirmed over a restore whose owner has no
account yet gives that one back ([A Second Restore](instance-block.md#restore-owner-owed)).

- **One reader decides.** `_read_state` gives that answer, so the routes, the command line and the start agree, and
  another restore can be confirmed at once. Only the next start writes it, whatever the restore waited for, a block
  included.
- **One date.** The restore finished 24 hours after its confirmation, not when somebody looked: the notice about it is
  one event.
- **An hour of grace for its files.** `protected_stage` and `protected_backup` keep the copy and the safety backups one
  hour more (`_EXPIRY_GRACE`), for a start that began just before the end.

### 🚫 What Cannot Be Read Is Not None {: #backup-restore-state-unreadable }

Only a missing file means that there is no restore. A state that is there and cannot be used is reported, with its
`reason`:

- `io`: the file system refuses it (`EACCES` or `EPERM` on the file or on the search of `.restore/`, `EIO`);
- `not_a_file`: a link, a folder or a FIFO stands in its place, never followed nor opened;
- `invalid`: its content does not validate.

How the callers take it:

- **Who raises.** `_read_state` logs the error and raises `RestoreStateUnreadableError`, `restore_state_unreadable`,
  whose `detail` is the system's words, never a path. It goes through `read_restore`, `cancel_restore`,
  `prepare_restart` and `confirm_restore`: a `500` on the routes, exit `1` in `backup pending` and `backup restore`.
- **Read before the lock.** `cancel_restore` reads the state strictly before its lock, as `prepare_restart` does.
- **Callers that read it as none**, the error logged: the startup steps (`apply_pending_restore`,
  `finish_pending_restore`), so a start applies nothing and goes on, serving no data
  ([Restore interrupted](instance-block.md#restore-interrupted)); the pruning
  (`protected_stage`); and the outcome route, which reads the state only for the ticket of a restart not expired, so
  no other caller makes LibreFolio read it nor log the error.

## 🔄 The Safety Backup and the Replacement {: #backup-restore-swap }

The startup step `pending-restore` (`app_lifespan.STARTUP_STEPS`, after `tool-catalog`, `sqlite-tmp` and `work-folders`,
before `data-directories` and `database`) applies a `pending` restore:

1. **It records it `rolled_back`, `stage_expired`**, before anything else, when it was confirmed 24 hours ago or more
   ([above](#backup-restore-expiry)).
2. **It leaves it waiting**, with `waiting` recorded, in this order when:
    - the data directory's real path is not the one the restore was confirmed for (`other_data_directory`: a copy of
      the data directory);
    - the hosting provider blocks the instance (`instance_blocked`: `LIBREFOLIO_BLOCKED`, read at each start; a value
      that cannot be read counts as blocked);
    - another server process serves the data directory (`server_running`, see below);
    - a backup holds its lock (`backup_running`).
3. **It records it `rolled_back` without touching anything** when the checked copy is gone or changed (`stage_missing`),
   or when one of the four folders of the data directory is a link or a file (`swap_failed`).
4. **It makes the safety backup** of the data as it is ([below](#backup-restore-safety-backup)). Without room for it,
   [kept backups may go](#backup-restore-room); otherwise the restore waits (`no_space`). When a backup holds the lock,
   `backup_running`.
5. **It writes the journal**, fsynced, before the first removal: `applying`, `mode: "replace"`, the boot, the safety
   backup, the largest session version of the live database (`session_version_before`), and for each folder of
   `SWAPPED_FOLDERS` (`sqlite`, `custom-uploads`, `broker_reports`, `scenario_catalog`) whether the live one and the
   copy's exist, and the live one's mode. A journal that cannot be written removes the safety backup; the restore
   still waits.
6. **It replaces each folder**, in that order (`replace.replace_folder`): the live one removed, then the copy's put in
   its place with the mode the live one had. Each folder done is added to `replaced`, for the log. Then `applied`.

`secrets/`, `logs/`, `scheduler_state.json`, `backups/` and anything else in the data directory are never touched.

**Putting a folder in place** (`replace.place_folder`). The copy lives in the [work folder](restore-check.md#restore-copy):

- **Same file system** as the data directory: an `os.rename`, instant whatever the size.
- **Another file system**: a copy into `.restore/incoming/<name>`, folders `0700` and files `0600`, every file and
  folder fsynced, a link or a special file refused (`OSError`); then an `os.rename` into place.

An `OSError` during the run rolls back at once (`swap_failed`), and the start goes on with the data of before.

### 🛟 The Safety Backup {: #backup-restore-safety-backup }

`replace.make_safety_backup()` is the way back: nothing is removed until it holds.

- **An ordinary kept backup.** `jobs.run_backup(origin="pre-restore", keep=True, clean_up=False)`: a `.zip` in
  `backups/`, listed with its origin like any other, without a password (the disk holds the same data in clear, and a
  restore never changes the instance key). It is made before anything serves, so no write falls between it and the run.
- **Everything carried, or nothing done.** Before it is made, `_unprotected()` lists what a backup would not carry: a
  folder that is a link or a file, a file of `sqlite/` that is not the database's own (`app.db*`), what `collect_files`
  skips. Any of them → `rolled_back`, `swap_failed`, nothing moved.
- **Read back before the first removal.** The archive's SHA-256 must be the one its job recorded, every entry must
  match its manifest (`archive.check_archive(verify=True)`), and the manifest must hold exactly the files of now. A
  backup that does not hold is removed, and the restore is rolled back (`swap_failed`) with the data untouched.
- **Nothing to protect, no backup** (`replace.nothing_to_protect()`): a data directory with no database, whatever files
  it holds (they are replaced without a backup, and a warning in the log says so), or an instance awaiting its first restore (`LIBREFOLIO_AWAIT_RESTORE`) whose database holds no
  account, or none at all. A value of the variable or a database that cannot be read protects.
- **A damaged database.** One that SQLite still copies gives a safety backup with the warning `database_integrity`, kept
  all the same. One it cannot copy gives none: `rolled_back`, `swap_failed`, and the administrator sets it aside
  ([A Damaged Database](../../../admin/backup_restore/damaged_database.md#damaged-aside)).
- **Deleted once settled** (`remove_safety_backup`, from `_remove_leftovers`): after the commit, and after a rollback
  once the data is back. A removal that fails is a warning, and the backup stays in the list.

**The commit.** The step `restore-commit` (after `global-settings`) completes a restore `applied` by this boot. In one
transaction of the restored database it ends every session ([Session Revocation](sessions.md#session-revocation)) and
revokes the live one-time links ([Revocation](account-tokens.md#account-token-revocation)). On a managed instance it
also closes the owner's account, or keeps the password they proved ([below](#backup-restore-owner-links)). Then it
records `committed` and removes the safety backup, `.restore/incoming/`, the copy and its check state. What a finished
restore, `committed` or `rolled_back`, leaves behind, a later start removes too.

??? info "A restore waiting on a blocked instance"

    The rollback of a run cut short and the commit still run on a blocked instance: the first repairs the data
    directory, and the block cannot change during one start. A restore can wait as long as the block lasts, and its
    copy keeps its disk space (an active restore's copy is never pruned; `backup pending --cancel` frees it).

    If LibreFolio was updated meanwhile, the step `database` of the first start after the unblock migrates the
    restored database, checked at the revision of then. The safety backup stays until the commit, and a failure rolls
    back (`first_start_failed`).

### 🪪 The Owner's Way In {: #backup-restore-owner-links }

Whoever prepared the backup knows the passwords in it, and may have linked an account to their own person at a
[sign-in provider](sign-in-provider.md). So the commit closes the password of the account it gives to the owner, unless
the owner [proved it at the confirmation](backup-restore.md#backup-restore-owner-password). In the same transaction it
deletes every row of `user_identities` of that account, whatever the provider: a proved password says nothing about who
opens those links.

| Account | Password | Links |
|---|---|---|
| The owner's, chosen for a managed instance (`_close_owner_account`, then `assign_owner_and_send_reset`) | closed | deleted, even when the account cannot take the owner's address |
| The owner's, its password proved at the confirmation (`_close_owner_account` with `password_proved`, then `assign_owner_keeping_password`) | stays | deleted |
| The one of `user reassign-owner`, the same function | closed | deleted |
| The owner's, kept by a restore from the panel (`owner_outcome: "kept"`) | stays | stay |
| Every other, and every account of an instance that is not managed | stays | stay |

A kept owner who no longer fits the rule at the commit is closed like a chosen one.

**The commit asks again** (`_proof_stands()`): the restored account still has a password, `LIBREFOLIO_ADMIN_EMAIL` is set
and no other account holds that address. If not, the account is closed like any chosen owner's, and a warning says so. A
command that gives the instance to an owner (`user reassign-owner`, `backup pending --recover`) drops the proof too: a
link goes out.

### 🆔 The Boot {: #backup-restore-boot }

A start is known by the server's root process and by that process's creation time:

- **The root process** is `restart.server_pid()`: the parent that started this process through `multiprocessing` while
  it is alive, uvicorn's master with `--workers N` or its reloader, otherwise this process.
- **Its creation time** is read with psutil once per process, so that a reused pid is never taken for it and a clock
  step during a start does not make it another boot (`apply.current_boot()`, `boot_alive()`).
- **Its generation**, `LIBREFOLIO_BOOT_GENERATION`: how many times the [launcher](backup-restore.md#backup-restore-restart)
  started the server again in its own process. A restart in place keeps the pid and its creation time, so a boot of
  this server's own root process with another generation is not alive.
- **The workers of one server share the boot**: the first applies the restore, the others find it applied by their own
  boot.

### 🔒 Never Under a Running Server {: #backup-restore-serving-lock }

The step `serving-lock`, right after `data-directories` and before any step reads the data, gives every server process
a shared `flock` on the data directory itself (`hold_serving_lock()`; no file is created). The system releases it when
the process exits, however it ends.

- **The exclusive take.** `pending-restore` runs before `serving-lock`. Before it moves anything it takes the same lock
  exclusively, without waiting, until the last folder is in place (`_exclusive_serving_lock()`).
- **What it finds.** It cannot get the lock while another process serves. A process reaching `serving-lock` meanwhile
  waits until the folders are in place, so nobody reads them half replaced.
- **Who else takes it.** The command line, for an instant, to know whether a server runs, always under `apply.lock`
  ([The Command Line's Request](backup-restore.md#backup-restore-request)).
- **Who serves.** A worker that uvicorn starts again beside its running siblings (after a crash, or with `SIGHUP` or
  `SIGTTIN`), or a second server on the same data directory. A pending restore then waits (`server_running`), and a
  restore that a dead start applied is not undone under such a process.
- **No `flock`.** Where it cannot be used (no `fcntl`, a file system without it), the lock finds nobody and a warning
  says so: the restore works as if there were no lock.

### ↩️ The Rollback {: #backup-restore-rollback }

The rollback puts the data back from the safety backup, whatever the run reached (`_undo_replace`,
`replace.restore_from_safety_backup`):

1. **The whole archive read back first**: its SHA-256, every entry against its manifest, only folders the data had. A
   safety backup that does not hold leaves every folder as it is (one a killed run never reached still holds the data
   of before).
2. **Each folder removed**, the four of them and `.restore/incoming/`.
3. **Each folder that existed unpacked** from the safety backup, every entry's size and SHA-256 compared with the
   manifest, every file and folder fsynced, then the folder's mode given back.
4. **`rolled_back`**, with `safety_backup_restored: true`. Without a safety backup (nothing was protected) the folders
   are made again empty, as a new instance, and `safety_backup_restored` stays `false`.

`rolling_back` is recorded before the first removal: a rollback cut short is run again from the start by the next one.

| A start finds | Reason | Then |
|---------------|--------|------|
| `applying` or `rolling_back` | A start died during the run or a rollback (`swap_interrupted`, or the reason already recorded) | Only the rollback makes the data directory whole: it runs whoever serves, with the lock held exclusively when it can be |
| `applied` by a boot that is not running, no process serving | The first start on the restored data died before `restore-commit`, on a migration that fails or a damaged file (`first_start_failed`) | Rollback |
| An `OSError` during its own run | `swap_failed` | Rollback at once; the start goes on with the data as it was |

**Fail closed.** `RestoreInUseError` (`restore_in_use`) stops the start rather than serve data whose restore is not
committed:

- in `pending-restore`, when the restore was `applied` by another boot that still runs, or by a dead one while a
  server process serves the data directory;
- in `restore-commit`, when it was `applied` by another boot.

A safety backup that cannot be put back raises `RestoreApplyError` (`restore_apply_failed`), logged as critical: *The
data could not be put back from the safety backup, and LibreFolio does not start on it*. The start stops, the state
stays `rolling_back`, and every later start tries again: mixed data is never served.

### 🕰️ A Restore an Earlier Version Left Half Way {: #backup-restore-earlier }

LibreFolio 1.3 and 1.4 renamed the live folders into `.restore/previous/`. Their state has no `mode`, which reads as
`swap`. This version does not undo those renames: a start would migrate, or create, a database that is not whole.
`earlier_restore.find()` (`backend/app/services/platform/instance_backup/earlier_restore.py`) recognises the case and
writes nothing:

| It finds | The start |
|----------|-----------|
| `mode` `swap` with `applying`, `applied` or `rolling_back` | Stops |
| A state that cannot be read, and a folder of the data in `.restore/previous/` | Stops |
| Neither the state nor `.restore/previous/` can be read | Stops: data of before cannot be ruled out |
| A state that cannot be read, and no data in `.restore/previous/` | Goes on, serving no data ([Restore interrupted](instance-block.md#restore-interrupted)) |
| `mode` `swap` with `pending` | Applies it in place, as one of its own |
| `committed` or `rolled_back`, whatever `.restore/previous/` holds | Goes on: the folder is a leftover |

- **The launcher asks first**, before uvicorn: it prints the message on the standard error and exits with **78**
  (`EXIT_STATUS`, `EX_CONFIG`), the port never opened. An exception of a startup step cannot give that code: uvicorn
  turns it into 3.
- **Asked again** by `pending-restore`, for a server started without the launcher, and by `recover_unreadable_restore()`:
  `RestoreOfEarlierVersionError`, a `RestoreApplyError`, before any lock.
- **A check that fails** never keeps the server from starting: the launcher says so and goes on, and the step decides.

## ⏱️ How Long, and How Much Room {: #backup-restore-measures }

!!! example "About 850 MB of data, measured"

    The backup of the instance takes about 18 s, the check about 2 s, the safety backup at the start about 20 s. The
    critical window, folders removed and not all in place yet, lasts about 0.05 s with the copy on the data's file
    system, about 1 s with the copy on another one.

**The peak on the disk.** While the restore runs, the data's disk holds the live data, the safety backup and, when the
work folder is on another file system, the restored data copied in. The check and the confirmation judge it in advance
(`storage_limit.judge_restore`, from `problem_after_restore` and `problem_at_confirmation`):

- **The space limit** against what stays afterwards: the restored data, the kept backups and the rest of the data
  directory, without `.restore/` and the safety backup, both gone when the restore ends.
- **The free disk** at the peak, keeping the reserve of 64 MiB: `restore_disk_growth()` adds the safety backup (the
  database, uploads and broker reports as they are on disk, an upper bound since the zip is compressed; `0` when there
  is nothing to protect) and, with the copy on another file system, the restored data beyond the live one.
- A disk without room blocks the check with `storage_limit`, `storage_reason: "disk"`. The report carries the estimate
  of the safety backup in `safety_backup_bytes`, which the confirmation dialog shows.

!!! example "A volume of 1 GB"

    Data restored over data of the same size: the peak is the live data plus its safety backup, twice the data, and
    the 64 MiB reserve stays free on top. Past about 470 MB of data the two no longer fit: the restore is blocked at
    the check, or waits with `no_space` at the start when the data grew since.

## 🧹 Room From the Kept Backups {: #backup-restore-room }

`restore_room.py` decides which kept backups may go for the safety backup, and nothing else does.

```mermaid
flowchart TD
    A["Safety backup made and weighed"] --> B{"Fits?"}
    B -- yes --> Z["Placed in backups/"]
    B -- no --> C{"Enough without what the<br/>clean-up's rules take?"}
    C -- yes --> D["Damaged ones removed first,<br/>then the oldest,<br/>as many as needed"] --> Z
    C -- no --> E{"Administrator's yes?"}
    E -- no --> F["waiting: no_space"]
    E -- yes --> G{"Enough without<br/>the allowed ones?"}
    G -- yes --> D
    G -- no --> H["rolled_back:<br/>allowed_backups_not_enough"]
```

- **The yes is a list of job ids**, `allow_removing_backups` in the state with `allowed_at`: those the report gave in
  `backups_to_allow`, as the administrator saw them. Beside them, `room_missing` tells how sure it is that they are needed:
  `certain`, or `possible` when only the shared disk of the work folder and the data may lack room: a confirmation without the yes is refused by the command line, and by the window, only for `certain`. A backup made after `allowed_at` never goes, not even by the rules.
- **Three are never candidates**: a safety backup, the kept backup the restore started from (`source_backup`), and
  anything at all for a restore a hosting panel confirmed, unless an administrator allowed it.
- **Weighed, then removed.** The check asks on an estimate, an upper bound; the start removes only once the archive
  exists and its size is known. With the work folder on the data's disk, the archive itself may not fit: the start tries
  it first, and only when it stopped for room do backups go by the estimate, and the archive is tried once more.
- **The state counts them.** `removed_backups` is written before each removal, so that an interrupted start never hides
  one; `missing_bytes` is what lacks even without all the backups that may go.
- **One that cannot be removed.** A folder nobody can write is found before the first removal (`retention.can_remove`), so
  the others are not lost in vain. When the rest is not enough, `stuck_backups` holds the ids of those allowed that stayed.
- **Asked again while it waits.** `waiting_room()` tells which of three remedies the restore needs now
  (`allow_removing_backups`, `free_space`, `restart`); `apply.allow_removing_backups()` adds the yes to a waiting restore.
  Both serve `backup pending`, `--json` included (`space`), and the restore card, through the status and the restart
  ([The HTTP API](backup-restore.md)).

## 🧪 Tests {: #backup-restore-apply-tests }

- `./dev.py test services backup-apply` (`backend/test_scripts/test_services/test_backup_apply.py`): the state, every
  rollback, the commit, the sessions and the links.
- `./dev.py test services backup-replace` (`test_backup_replace.py`): the safety backup, the replacement killed after
  any folder, the way back, `no_space`, nothing to protect, the clean-up that spares the safety backup, the boot's
  generation, the work folder's sweep.
- `./dev.py test services backup-restore-room` (`test_backup_restore_room.py`): what may go, the estimate, the yes, the
  removals, one disk and two.
- `./dev.py test services launcher` (`test_launcher.py`): the restart in place and the stops.

The other restore tests are in [Restoring a Backup](backup-restore.md#backup-restore-tests).
