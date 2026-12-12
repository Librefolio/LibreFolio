# ♻️ Restore an Archive {: #backup-restore }

**Where: where the server runs** — terminal of the server, LibreFolio folder; with Docker [inside the container](docker.md#backup-docker). The restore is recorded for the path of the data directory: a server that finds its data directory under another path does not apply it.

1. **Run the command.**

    ```bash
    # Check the archive on a copy, then restore it at the next start of the server
    pipenv run ./dev.py backup restore /mnt/nas/librefolio/librefolio-backup-20261015-121500.zip
    ```

    Result: the same check on a copy and the same report as [Try a Restore on a Copy](dry_run.md#backup-restore-dry-run); if the archive can be restored, the question:

    ```text
       Type "restore" to restore this archive at the next start of the server:
    ```

2. **Type `restore`**, in lower case; spaces around it do not count. Anything else, `Restore` or an empty line included, ends with `Nothing restored: the copy was removed.` and exit code `1`.

    Result, exit code `0`:

    ```text
    ✅ The restore waits for the next start of the server: restart LibreFolio to apply it.
       That start replaces the database and the files, and ends every session: sign in with an administrator of the backup.
       ./dev.py backup pending shows it; ./dev.py backup pending --cancel drops it.
    ```

    Nothing has changed yet: the server keeps running on its data, and the checked copy waits in `.restore/stage/<id>/`, however long it takes.

3. **Restart LibreFolio** when it suits you: stop the whole server, then [start it again](../cli_tools/server.md#start-the-server); with Docker, `docker compose restart librefolio` ([Back Up with Docker](docker.md#backup-docker)). If the server is stopped, its next start applies the restore.

    Result: that start applies the restore before it reads any data (below).

---

## ⚙️ Options {: #restore-options }

### `--dry-run` {: #restore-dry-run }

The check only, and the instance is left as it is: [Try a Restore on a Copy](dry_run.md#backup-restore-dry-run).

**Default**: off, the restore itself.

### `--yes`, `-y` {: #restore-yes }

Confirms without asking. Without a terminal, for example in a script, it is required: otherwise `❌ No terminal to ask on: add --yes to confirm the restore. Nothing restored: the copy was removed.`, exit code `1`.

**Default**: off: the command asks you to type `restore`.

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
    Checked --> Waiting: restore
    Waiting --> [*]: backup pending --cancel
    Waiting --> Swapped: start of the whole server
    Swapped --> Completed: the first start completes
    Swapped --> RolledBack: the first start fails
    RolledBack --> [*]: data as before
    Completed --> [*]
```

Until the first start on the restored data completes, the data of before waits in `.restore/previous/`: that is why a failed start can always go back.

1. 🛑 **Only a start of the whole server.** Every server process holds a lock on the data directory from the beginning of its start until it exits. A start that finds it held by another process leaves the restore waiting (`server_running`): restart the whole server, never one worker.
    - The other process is a worker that uvicorn starts again beside its siblings, with `--workers`, or a second server on the same directory.
    - A start that finds the restore applied by another server still running, or by another start, stops instead of serving data whose restore is not completed.
2. 🔀 **The swap.** The instance's `sqlite/`, `custom-uploads/`, `broker_reports/` and `scenario_catalog/` swap places with those of the copy: renames inside the data directory, instant whatever the size. The instance's folders go to `.restore/previous/`.
3. 🔒 **What stays.** `secrets/`, `logs/`, `scheduler_state.json` and `backups/` are not touched: the instance keeps its [instance key](../configuration_secrets/instance_key.md#instance-key), its logs and its archives.
4. ✅ **The first start must complete.** It goes on, on the restored data, already at this LibreFolio's revision. Once through, before it answers anyone, it ends every session, revokes the one-time links of the backup and removes the former data and the copy: the restore is completed.
5. ↩️ **Otherwise, back as before.** If that first start fails (a migration, a damaged file), the next start puts the data back as it was by itself and records the rollback with the reason ([Follow or Cancel a Restore](pending.md#backup-pending)). With Docker the container restarts by itself; if nothing restarts the server, start it yourself.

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
- 🔗 Keep the four folders real folders of the data directory: one that is a link, or mounted on its own, cannot be swapped. The start leaves the data as it is and records the rollback with `swap_failed`.
- 💽 The swap needs no space of its own: the copy of the check becomes the instance's data, and the former data is removed once the first start completes.
- 🗝️ The restore keeps this installation's instance key. The check re-encrypts with it the saved secrets of an archive of another installation, when it knows their key:
    - the archive holds it: a [secure archive](secure.md#backup-secure), with a key LibreFolio generated;
    - you give it with `--instance-key-file` ([The Instance Key of Another Installation](instance_key.md#backup-restore-instance-key)).
- 🔢 Otherwise they cannot be read here: the report counts them, to enter again after the restore, unless you put that installation's key back first ([Saved Secrets and the Instance Key](../configuration_secrets/plugin_settings.md#plugin-secrets)). See «The instance key is in a secure archive only» in [Check an Archive](inspect.md#check-an-archive).
