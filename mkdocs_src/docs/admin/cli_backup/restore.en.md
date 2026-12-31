# ♻️ Restore an Archive {: #backup-restore }

**Where: where the server runs** — terminal of the server, LibreFolio folder; with Docker [inside the container](docker.md#backup-docker). The restore is recorded for the path of the data directory: a server that finds its data directory under another path does not apply it.

1. **Run the command.**

    ```bash
    # Check the archive on a copy, then restart LibreFolio to restore it
    pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
    ```

    Result: the same check on a copy and the same report as [Try a Restore on a Copy](dry_run.md#backup-restore-dry-run); if the archive can be restored, the question:

    ```text
       Type "restore" to restore this archive now (LibreFolio, if it runs, restarts for everybody):
    ```

2. **Type `restore`**, in lower case; spaces around it do not count. Anything else, `Restore` or an empty line included, ends with `Nothing restored: the copy was removed.` and exit code `1`. When backups kept on the server may be deleted, the command asks for [the word `delete`](#restore-allow) first.

    Result: LibreFolio restarts and applies the restore, and the command waits for the outcome, five minutes at most.

    ```text
    ✅ The restore is confirmed: LibreFolio restarts now to apply it, and every session ends.
       … waiting for the server to stop
       … the server is starting again
    ✅ The restore was applied
       Sign in with an administrator of the backup.
    ```

3. **Sign in** with an administrator of the backup.

!!! warning "Everybody is stopped for the time of the restart"

    From the confirmation to the end of the restore nobody can use LibreFolio, and what was entered after the backup is replaced. Choose the moment before you type `restore`, or before you schedule a script with `--yes`.

---

## 🏁 How It Ends {: #restore-outcomes }

The last message says how the restore ended, and the exit code tells a script:

| The command says | Exit code | What to do |
| --- | --- | --- |
| `✅ The restore was applied` | `0` | Sign in with an administrator of the backup |
| `⚠️ The restore was rolled back …`, with the reason | `1` | The data is as it was before: [the reasons](pending.md#backup-pending) |
| `⚠️ The restore cancelled itself …`, `(allowed_backups_not_enough)` | `1` | The backups you allowed deleting were not enough, or one could not be deleted: do what the command says, then restore again |
| `❌ The start that applied the restore did not complete, and nothing started LibreFolio again` | `1` | Start LibreFolio: that start puts the data of before back |
| `⚠️ The restore was cancelled meanwhile` | `1` | Nothing: an administrator cancelled it, and the data stays as it is |
| `❌ Nothing restarted: the server does not see the checked copy (copy_missing)`, or `knows this data directory by another path (other_data_directory)` | `1` | Nothing restarted. Run the command where the server runs, in the same container |
| `✅ The restore waits for the next start of the server, which is not running` | `0` | Start LibreFolio within 24 hours |
| `⚠️ The server stopped and nothing started it again` | `6` | Start LibreFolio within 24 hours |
| `⚠️ The server did not answer`, or `could not be asked to restart` | `6` | Restart the whole server within 24 hours |
| `⏳ A restore waits for the next start of the server`, with a reason | `6` | The start could not apply it: [why it waits](pending.md#backup-pending) |
| `⚠️ The hosting provider blocked this instance`, `(instance_blocked)` | `0` | Nothing restarted: the restore waits until the instance is unblocked |
| `⏳ Not applied yet` or `⏳ Still being applied`, after five minutes | `6` | Follow it with `backup pending` |

In a script, `6` means confirmed but not applied yet: do not restore again, look at `backup pending --json`. With LibreFolio stopped or blocked when you confirm, the code is `0`.

Until a start applies it, a restore changes nothing: the checked copy waits in the [work folder](../filesystem.md#work-folder), `jobs/stage-<id>/`, and `backup pending --cancel` drops it. To restart the whole server by yourself: `docker compose restart librefolio`, or stop it and [start it again](../cli_tools/server.md#start-the-server).

!!! warning "A restart that empties the work folder loses the copy"

    A container recreated (`docker compose down`, an `up -d` after an update) or a reboot with the work folder in RAM removes the checked copy: the start leaves the data as it is and records the rollback with `stage_missing`. Run `backup restore` again.

??? info "Administrators who sign in only through the provider"

    They have no password: after the restore they come in from the [provider](../configuration_accounts/sso.md#sso), if this LibreFolio uses the same one as the backup. Otherwise create a link for one of them on the server, with [`user reset-link`](../users/command_line/reset_link.md#reset-link).

??? info "The owner of a managed instance"

    The password of then and the links to the [provider](../configuration_accounts/sso.md#sso) of the owner's account stop working. The owner chooses a new password from the link sent to the address of `LIBREFOLIO_ADMIN_EMAIL`. If the email did not go, send a new link with [`user owner-link`](../users/command_line/owner_link.md#owner-link).

    To keep the password of then, the owner restores [from the app](../backup_restore/restore_app.md#restore-owner) and types it there.

---

## ⚙️ Options {: #restore-options }

### `--dry-run` {: #restore-dry-run }

The check only, and the instance is left as it is: [Try a Restore on a Copy](dry_run.md#backup-restore-dry-run).

**Default**: off, the restore itself.

### `--yes`, `-y` {: #restore-yes }

Confirms without asking, and LibreFolio restarts at once, in a script too. Without a terminal, for example in a script, it is required: otherwise `❌ No terminal to ask on: add --yes to confirm the restore. Nothing restored: the copy was removed.`, exit code `1`.

It does not allow deleting backups: that needs the option below.

**Default**: off: the command asks you to type `restore`.

### `--allow-removing-backups` {: #restore-allow }

Lets the restore delete backups kept on the server, if its safety backup needs their room. It matters only when the check finds that this room may be needed. Without the option, the command lists them and asks:

```text
⚠️  These 2 backups may be deleted (77.0 MB)
   Before it restores, LibreFolio makes a safety backup of the data of now: it may need their room.

   In /app/backend/data/prod-docker/backups:
     • 2026-10-15 09:41 UTC   46.0 MB   librefolio-backup-20261015-094100-ui-8c1f2a90
     • 2026-10-08 22:00 UTC   31.0 MB   librefolio-backup-20261008-220000-cli-41d7be03

👉 Do you need any of them? Copy them elsewhere before you answer.

   Type "delete" to allow it, or press Enter to stop here:
```

Anything but `delete` restores nothing and deletes nothing, exit code `1`.

`--yes` without this option never deletes a backup. When the room is surely too little, it prints the same list and restores nothing, exit code `1`. When it only may be, it says so and the restore goes on: it waits if the room is not enough.

Only as many as needed go, those with a damaged database first, then the oldest: [When the Safety Backup Has No Room](../backup_restore/next_start.md#safety-room).

**Default**: off: the command asks you to type `delete`.

### `--password-file FILE`, `--password-stdin` {: #restore-password }

The password of a [secure archive](secure.md#secure-password), required without a terminal.

**Default**: asked at the terminal.

### `--instance-key-file FILE` {: #restore-instance-key }

The instance key of another installation: [Another Installation's Key](instance_key.md#backup-restore-instance-key).

**Default**: none.

### `--identity-file FILE` {: #restore-identity }

The private key of a [sealed archive](sealed.md#backup-sealed).

**Default**: none.

---

## 🔄 What That Start Does {: #restore-next-start }

```mermaid
stateDiagram-v2
    state "Rolled back" as RolledBack
    [*] --> Checked: backup restore
    Checked --> [*]: not confirmed, copy removed
    Checked --> Waiting: restore, LibreFolio restarts
    Waiting --> [*]: backup pending --cancel
    Waiting --> Replaced: start of the whole server, after its safety backup
    Replaced --> Completed: the first start completes
    Replaced --> RolledBack: the first start fails
    RolledBack --> [*]: data as before
    Completed --> [*]
```

Until the first start on the restored data completes, the data of before waits in a safety backup, made by the start before it removes anything: that is why a failed start can always go back.

1. 🛑 **Only a start of the whole server.** Every server process holds a lock on the data directory from the beginning of its start until it exits. A start that finds it held by another process leaves the restore waiting (`server_running`): restart the whole server, never one worker.
    - The other process is a worker that uvicorn starts again beside its siblings, with `--workers`, or a second server on the same directory.
    - A start that finds the restore applied by another server still running, or by another start, stops instead of serving data whose restore is not completed.
2. 🛟 **The safety backup.** A backup of the data as it is, in `backups/` (**Before a restore** in the list, `pre-restore` in its folder name), without a password, read back and checked before anything is removed.
    - Without room for it on the disk, old backups may go, those you allowed included; otherwise the restore waits (`no_space`): [When the Safety Backup Has No Room](../backup_restore/next_start.md#safety-room).
    - A data directory that never held data has nothing to protect, and gets none.
3. 🔀 **The data replaced.** The instance's `sqlite/`, `custom-uploads/`, `broker_reports/` and `scenario_catalog/` are removed one by one and replaced by those of the copy: a rename when the copy is on the same disk, otherwise a copy written and synced to disk first, then renamed.
4. 🔒 **What stays.** `secrets/`, `logs/`, `scheduler_state.json` and `backups/` are not touched: the instance keeps its [instance key](../configuration_secrets/instance_key.md#instance-key), its logs and its archives.
5. ✅ **The first start must complete.** It goes on, on the restored data, already at this LibreFolio's revision. Once through, before it answers anyone, it ends every session, revokes the one-time links of the backup and deletes the safety backup and the copy: the restore is completed.
6. ↩️ **Otherwise, back as before.** If that first start fails (a migration, a damaged file) or is interrupted, the next start puts the data back from the safety backup by itself, deletes it, and records the rollback with the reason ([Follow or Cancel a Restore](pending.md#backup-pending)). With Docker the container restarts by itself; if nothing restarts the server, start it yourself.

---

## 🔑 After the Restore {: #restore-after }

- 🔑 Everyone signs in again, on every device, with an account of the backup and the password of then. The report of the check names the administrators of the backup.
- 🔗 No link sent before the restore works any more (invitations, password resets, email verifications), not even those still in the backup: send new ones.
- 📧 An account the backup held waiting for its email verification loses its link and stops waiting: the sign-in page does not send it another one and answers that the account is disabled. Such an account never signed in: it holds no data.
- 👤 An administrator activates it in [Users & Invitations](../users/accounts.md#actions), with the address staying unverified, or deletes it ([Delete an Account](../users/delete.md#delete)), so that its owner signs up again and receives a new link.
- 🆘 If nobody remembers an administrator's password of then, whoever runs the server creates a reset link with [`user reset-link`](../users/command_line/reset_link.md#reset-link), or sets a new password with `user reset`. Once in, an administrator sends reset links to the others from [Users & Invitations](../users/reset_links.md#reset-links).

---

## 💡 Good to Know {: #restore-good-to-know }

- 🚦 One restore at a time: while one waits or is being applied, `backup restore` stops before the check with `❌ A restore already waits for the next start: ./dev.py backup pending --cancel drops it (restore_already_pending)`, exit code `1`. `--dry-run` still works.
- ❓ It stops there too when it cannot read the state of the restore, because it cannot tell whether one waits: `❌ The state of the restore cannot be read: <reason> (restore_state_unreadable)`, exit code `1`, nothing checked.
- ❌ If the confirmation is refused, the command prints one line with a code, removes the copy and exits with `1`: `restore_stage_outdated` (LibreFolio updated between the check and the confirmation), `restore_stage_expired` (question waiting more than 24 hours), `restore_already_pending` (another restore confirmed meanwhile). Run the command again; after `restore_stage_outdated`, check the archive again.
- 🔗 Keep the four folders real folders of the data directory, neither links nor mounted on their own, holding only LibreFolio's files. A folder that is a link, a link inside one, or a file in `sqlite/` that is not the database's own cannot go in the safety backup: the start leaves the data as it is and records the rollback with `swap_failed`.
- ⌛ `Ctrl+C` while the command waits undoes nothing, and the command exits with `130`. If LibreFolio is already restarting, the restore goes on, and `backup pending` says how it ended; otherwise nothing restarts, and the restore waits for the next start.
- 💽 The start needs room for the safety backup, at most the size of the database and the files; with the work folder on another disk, also for the restored data copied in. The check blocks a restore that would not fit ([The Disk Reserve](../backup_restore/space.md#disk-reserve)).
- 🗃️ To keep the data of before, make a backup before you confirm: the safety backup is deleted once the restore is settled.
- 🗝️ The restore keeps this installation's instance key. The check re-encrypts with it the saved secrets of an archive of another installation, when it knows their key:
    - the archive holds it: a [secure archive](secure.md#backup-secure), with a key LibreFolio generated;
    - you give it with `--instance-key-file` ([The Instance Key of Another Installation](instance_key.md#backup-restore-instance-key)).
- 🔢 Otherwise they cannot be read here: the report counts them, to enter again after the restore, unless you put that installation's key back first ([Saved Secrets and the Instance Key](../configuration_secrets/plugin_settings.md#plugin-secrets)). See «The instance key is in a secure archive only» in [Check an Archive](inspect.md#check-an-archive).
