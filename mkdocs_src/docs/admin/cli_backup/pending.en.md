# ⏳ Follow or Cancel a Restore {: #backup-pending }

**Where: terminal of the server, LibreFolio folder** (Docker: [inside the container](docker.md#backup-docker)); `--recover previous` only with LibreFolio stopped.

```bash
# The restore waiting for the next start, or the last one
pipenv run ./dev.py backup pending

# Drop the restore waiting, and its checked copy (the same as --recover cancel)
pipenv run ./dev.py backup pending --cancel

# Let the restore waiting delete the kept backups it needs, and restart LibreFolio
pipenv run ./dev.py backup pending --allow-removing-backups

# When the state of the restore cannot be read: set it aside (LibreFolio stopped)
pipenv run ./dev.py backup pending --recover previous

# On a managed instance, when nobody can be taken for the owner: create their account
pipenv run ./dev.py backup pending --recover new_owner

# For a script: the state as one JSON line, and the same actions with fixed exit codes
pipenv run ./dev.py backup pending --json
pipenv run ./dev.py backup pending --recover cancel --json
```

Result: without options, `backup pending` changes nothing and exits with `0`, except when it cannot read the state of the restore ([An Unreadable Restore State](#backup-pending-unreadable)). It shows one of these lines:

| It prints | What it means |
| --- | --- |
| `ℹ️ No restore waits for the next start` | No restore confirmed, or the last one dropped |
| `⏳ A restore waits for the next start of the server`, then `backup made by LibreFolio <version> on <date> UTC; confirmed by <who> on <date> UTC` | Confirmed, not applied yet. `<who>` is `cli` for this command, otherwise the username of the administrator who confirmed it |
| `⏳ A restore is being applied by the server` | A start applied it and has not completed yet. If that process ended abnormally, the next one puts the data back |
| `⛔ A restore made by an earlier version stopped half way, and this version does not start on it` | Start the version you used before, once, then update again ([exit status 78](../configuration_security/shutdown.md#exit-78)) |
| `✅ The last restore was applied on <date> UTC: backup made by LibreFolio <version> on <date> UTC` | Completed |
| `⚠️ The last restore was rolled back on <date> UTC, the data is as it was before: <reason> (<code>)` | Undone, for the reason in the table below |
| `   The data of before was put back from the safety backup the start made before the restore` | Under the line above, when the data came back from the safety backup |
| `✅ The restore before it was applied on <date> UTC: backup made by LibreFolio <version> on <date> UTC` | On a managed instance, below a restore that was undone: the one before it is the last again, because its owner had no account yet. The line on the owner's account follows |
| `⚠️ LibreFolio serves no data meanwhile: the owner has no account in the data of now` | On a managed instance, below a restore confirmed while the owner had no account: the instance stays closed meanwhile. The lines under it say what to do |
| `⚠️ The last restore cancelled itself: the data is as it was, and no backup was deleted (allowed_backups_not_enough)` | The backups you allowed deleting were not enough: the lines below say how much space to free before you restore again |
| `⚠️ The last restore cancelled itself: the data is as it was (allowed_backups_not_enough)`, with a list | The backups in the list could not be deleted, for example for their permissions: delete them yourself, or free the space the lines name, then restore again |

When a start found a restore waiting without applying it, one more line says why, and the restore keeps waiting, up to 24 hours from its confirmation:

- `⚠️ At the last start a backup was running: the next start applies it (backup_running)`: a backup was running at the start, for example a `backup create` from the command line.
- `⚠️ It was confirmed for another data directory (<path>): this one does not apply it (other_data_directory)`: the server found its data directory under a different path than the one of the confirmation, for example a copy of the data directory. Drop it with `--cancel`, then run `backup restore` where the server runs.
- `⚠️ At the last start another server process was serving the data directory: restart the whole server to apply it (server_running)`: a worker restarted while the others were serving (`--workers`), or another server on the same data directory. Restart the whole server.
- `⚠️ The hosting provider blocked this instance: the restore waits until it is unblocked (instance_blocked)`: the instance is blocked by its hosting provider. The line also shows when the block is found by the command itself, not only at the last start.
- A line that ends with `(no_space)`: the disk had no room for the [safety backup](restore.md#restore-next-start). The command measures it again and says what to do now: [No Room for the Safety Backup](#pending-no-space).
- On a managed instance, the owner's account of the restore has its own line:
    - `✉️ The owner's account is set: a link to choose its password went to the owner's address`.
    - `🔑 The owner's account is set: it kept the password of the backup, checked when the restore was confirmed`: the owner [typed it in the app](../backup_restore/restore_app.md#restore-owner).
    - `🔑 The owner's account kept its password and its open sessions (restore from the hosting panel)`.
    - `⏳ The owner's account is set at the next start of the server`: the data is restored, the account is not set yet, for example after `--recover owner` while the server runs. Restart the server.
    - When the link's email could not go, `⚠️ The owner's account is set, but no email could be sent`: repair the email, then run [`user owner-link`](../users/command_line/owner_link.md#owner-link).
    - When it failed, `❌ The owner's account could not be set (<cause>)`: `backup pending --recover owner` tries again, with the account that has the owner's address if the chosen one is no longer there; [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner) gives the instance to another account instead.
    - When no account can be taken for the owner, `backup pending` says so and names two commands: [An Account for the Owner](#pending-new-owner).
    - When none can be created either, for example because `LIBREFOLIO_ADMIN_EMAIL` is not set, `⚠️ No owner was assigned at the restore` says to name one with `./dev.py user reassign-owner <username>`.

| Code | `<reason>` | What to do |
| --- | --- | --- |
| `first_start_failed` | `the first start after it did not complete` | The log of that start gives the cause |
| `swap_interrupted` | `the start that applied it was interrupted` | Nothing: a start stopped while it replaced the data, and the next one put the data back from the safety backup |
| `swap_failed` | `its safety backup could not be made, or its folders could not be put in place` | The safety backup could not be made, or a folder not put in place. Make the four folders real folders of the data directory, neither links nor separate mounts, with only LibreFolio's files; the log of that start has the cause |
| `stage_missing` | `its checked copy was gone` | The copy in the [work folder](../filesystem.md#work-folder) was removed or changed, for example by a container recreated: check the archive again |
| `stage_expired` | `it expired 24 hours after its confirmation, before any start applied it, and the data was not touched` | Run `backup restore` again |

`allowed_backups_not_enough` has lines of its own, in the table above.

A rollback also removes the restored data, the copy and the safety backup: to try again, run `backup restore` again. If even going back to the former data fails (disk, permissions, a safety backup changed on disk), LibreFolio does not start: the log holds `The data could not be put back from the safety backup, and LibreFolio does not start on it`, and every start tries again.

---

## 💽 No Room for the Safety Backup {: #pending-no-space }

| It prints | What to do |
| --- | --- |
| `⚠️ No room for the safety backup, unless these 4 backups are deleted (no_space)`, with their list | Copy the ones you need elsewhere, then run `backup pending --allow-removing-backups`. Or free the space it names some other way, and restart LibreFolio |
| `⚠️ No room for the safety backup: 210.4 MB are missing (no_space)` | Not even deleting the backups would be enough: free that much on the data disk, then restart LibreFolio |
| `⚠️ The next start may delete these 4 backups, as allowed (no_space)`, with their list | Restart LibreFolio |
| `⚠️ The backups you allowed are no longer enough: 210.4 MB are missing (no_space)` | Free that much before you restart: otherwise the restore cancels itself |
| `ℹ️ There is room for the safety backup now; at the last start there was not (no_space)` | Restart LibreFolio |

---

## ⚙️ Options {: #pending-options }

### `--allow-removing-backups` {: #pending-allow }

Lets the restore that waits delete the backups `backup pending` lists, if its safety backup needs their room, then restarts LibreFolio at once, for everybody. It asks nothing: read the list first.

- The command follows the restore to its end, with the [exit codes of `backup restore`](restore.md#restore-outcomes).
- When it can allow nothing, it says why and exits with `1`; nothing restarts. That is the case of a restore confirmed by a hosting panel (`backups_not_removable`), or of backups that would not be enough (`no_space`).
- When the restore needs none of them, nothing is allowed: exit code `0`, and you restart LibreFolio.

**Default**: off.

### `--cancel` {: #pending-cancel }

Drops the restore waiting, with its copy: [below](#backup-pending-unreadable).

**Default**: off: the command only shows the state.

### `--json` {: #pending-json }

The state as one JSON line, for scripts: [For Scripts](pending_scripts.md#backup-pending-json).

**Default**: off: lines for a person.

### `--recover CHOICE` {: #pending-recover }

`previous`, `cancel`, `owner` or `new_owner`, with fixed exit codes: [For Scripts](pending_scripts.md#backup-pending-json).

**Default**: none.

### `--yes` {: #pending-yes }

Only with `--recover new_owner`: creates the account without asking. Needed with `--json`, and where there is no terminal to ask on.

**Default**: off: the command shows the account and asks.

---

## 👤 An Account for the Owner {: #pending-new-owner }

On a managed instance, a restored backup may hold nobody to take for the owner: the account chosen at the restore is gone, and no other has the address of `LIBREFOLIO_ADMIN_EMAIL`. `backup pending` then names two commands:

- [`user reassign-owner`](../users/command_line/reassign_owner.md#reassign-owner), when one of the accounts is the owner's under another address: they keep their portfolios;
- `backup pending --recover new_owner`, otherwise: it creates an account without portfolios.

1. Run `pipenv run ./dev.py backup pending --recover new_owner`. It shows the username and the address of the account, and changes nothing yet.
2. Check the address: whoever reads that mailbox becomes administrator and can reach every portfolio here.
3. Type `create`. Any other answer changes nothing.
4. If LibreFolio was closed, restart it at once: only then the link opens.
5. The owner opens the link in the email and chooses a password. The link works for 30 minutes.

The username is the one of `LIBREFOLIO_ADMIN_USERNAME`, with a number at its end when it is taken. The other accounts, their sessions and their portfolios stay as they are. `LIBREFOLIO_MAX_USERS` counts the new account, but does not stop it: past the limit, the owner [chooses who keeps the access](../configuration_accounts/user_limit.md#user-limit-over).

!!! warning "It cannot be undone"

    From here on the restore cannot be cancelled: the new account goes only with another restore.

??? info "The link expired, or never arrived"

    The owner uses **Forgot Password?** on the sign-in page. Or [`user owner-link`](../users/command_line/owner_link.md#owner-link) sends a link that works for 7 days.

---

## 🧩 An Unreadable Restore State {: #backup-pending-unreadable }

```mermaid
flowchart LR
    U["State unreadable"] --> Q{"reason"}
    Q -- io --> P["Give .restore/ back<br/>to LibreFolio's user"]
    P --> A["backup pending<br/>again"]
    Q -- not_a_file<br/>invalid --> S["Stop LibreFolio"]
    S --> R["--recover previous"]
    R --> N["Start LibreFolio,<br/>or restore again"]
```

A permission problem is fixed in place: the restore may still be fine. Anything else means that LibreFolio cannot trust the state, so you set it aside.

The state of the restore, `.restore/restore.json`, can become unreadable: owner or permissions changed, a disk error, a link or a folder in its place, content LibreFolio did not write. A restore may have stopped half way, and LibreFolio does not know which data it holds. `backup pending` says so, with what to do, and exits with `1`.

**`io`: the file system refuses it.** The command names the file, its owner and the owner it must have, and prints the command that gives `.restore/` back:

```text
❌ The state of the restore cannot be read (restore_state_unreadable: io)
   Why: Permission denied.
   A restore may have stopped half way: LibreFolio serves no data until you choose.

   This file belongs to root; it must belong to librefolio:
      /app/backend/data/prod-docker/.restore/restore.json

👉 Give .restore/ back to the user that runs LibreFolio, as root:
      chown -R librefolio /app/backend/data/prod-docker/.restore && chmod -R u+rwX /app/backend/data/prod-docker/.restore
   Then look again:
      ./dev.py backup pending
   If nothing changes, the disk may be failing: read the system's log
```

Then start LibreFolio again: a restore that waited is applied.

**`not_a_file`, `invalid`: the state is damaged.** Set it aside:

```text
❌ The state of the restore cannot be read (restore_state_unreadable: invalid)
   Why: it holds no state this LibreFolio reads.
   A restore may have stopped half way: LibreFolio serves no data until you choose.

   Nothing is removed while the state cannot be read:
     • checked copies: 1

👉 Stop LibreFolio, then set the state aside (no data moves):
      ./dev.py backup pending --recover previous
   Then start LibreFolio as it was, or restore another backup
```

While the state cannot be read, no checked copy is removed, neither by the server's clean-up nor by Settings › Administration › Backup, and no restore can be confirmed.

**`--recover previous`**, with LibreFolio stopped, only sets the state aside: no data moves. LibreFolio then serves the data again, and another restore can be confirmed.

!!! warning "A restore that stopped while it replaced the data"

    The folders may then be part of the backup and part of before. The data of before is in the safety backup, **Before a restore** in the [backups on the server](../backup_restore/kept.md#kept-backups) (`pre-restore` in its folder name), and `backup pending` names its folder. After `--recover previous`, restore it with `backup restore` before you start LibreFolio. It is never deleted meanwhile.

- 🔍 The unreadable state is kept as `.restore/restore.json.unreadable-<date>` for a look, and never read again.
- ▶️ Then start LibreFolio on the data as it is, or restore a backup again with `backup restore`.
- ⛔ With LibreFolio running it stops with `(restore_in_use)`, exit code `5`; with no restore state, `(restore_nothing_to_recover)`, exit code `3`; with a readable state, `(choice_not_valid)`, exit code `4` ([For Scripts](pending_scripts.md#backup-pending-json)).
- 🕰️ With data an earlier version left in `.restore/previous/`, it touches nothing and stops with `(restore_apply_failed)`, exit code `5`: run it with [the version you used before](../configuration_security/shutdown.md#exit-78).
- 🔁 Run twice, the second run changes nothing.

**`--cancel`**, the same as `--recover cancel` but with the exit codes below, drops the restore waiting with its checked copy, whoever confirmed it:

| Outcome | It prints | Exit |
| --- | --- | --- |
| Dropped | `✅ The restore waiting for the next start was dropped, with its copy: the data stays as it is` | `0` |
| Dropped, copy not removed (permissions, disk) | `✅ The restore waiting for the next start was dropped: the data stays as it is` and `⚠️ Its checked copy could not be removed: it goes when its check expires` | `0` |
| Not droppable, for a file-system error before (the lock, or removing the state) | `❌ The restore could not be cancelled: <reason>. It still waits for the next start (restore_cancel_failed)` | `1` |
| Unreadable state | The `restore_state_unreadable` line of `backup pending` | `1` |
| No restore waiting, or one already being applied | `❌ No restore waits for the next start: nothing to cancel (restore_not_pending)` | `1` |

When the copy is not removed, LibreFolio tries again at its first start once the check is 24 hours old. With an error, the log above holds `The copy of a cancelled restore could not be removed: it goes when its check expires`; a copy left without an error, such as one with a read-only folder, has none.
