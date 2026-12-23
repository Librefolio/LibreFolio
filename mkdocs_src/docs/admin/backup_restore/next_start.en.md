# 🔄 The Start After a Restore {: #next-start }

A confirmed restore is applied by a start of LibreFolio, the one that **Restore and restart** or `backup restore` asks for. That start first makes a safety backup of the data as it is, then replaces the data, and keeps the restore only if it completes: until then the safety backup holds the former data.

```mermaid
flowchart LR
    A[Restore confirmed] --> S[Next start: safety backup]
    S --> B[Data replaced]
    B --> C{First start completes?}
    C -- yes --> D[Restore kept, safety backup deleted]
    C -- no --> E[Next start puts it back]
```

??? info "⏰ A confirmed restore that expired, or lost its copy"

    Either way the data stays as it is, and the archive must be checked and confirmed again:

    - **Expired** (`stage_expired`): 24 hours passed from the confirmation without a start that applied it. Applied later, the restore would replace what was entered since.
    - **Copy gone** (`stage_missing`): the container was recreated before the restart, by `docker compose down`, a new image or an `up -d` that changes it. The checked copy waits inside the container: restart it, never recreate it.

---

## 🔀 What Changes {: #what-changes }

- 🛟 **A safety backup first.** Before it removes anything, the start makes an ordinary backup of the data as it is, without a password, and checks it. It shows among the [backups on the server](kept.md#kept-backups) as **Before a restore**. A data directory that never held data, or an instance waiting for its first restore with no accounts, has nothing to protect: no safety backup.
- 🔀 **The data replaced.** The database and the three folders of files are replaced by the checked copy, one after the other. `secrets/`, `logs/`, `scheduler_state.json` and `backups/` stay as they are: the installation keeps its own instance key, and the keys of the data providers were already re-encrypted with it on the copy.
- 🚪 **Every session ends.** Everyone signs in again, on every device, with an account of the backup and the password it had then.
- 🔗 **One-time links are revoked.** No invitation, password-reset or email-verification link sent before works any more, not even those in the backup: send new ones.
- ✅ **The first start must complete.** If it fails (failed migration, damaged file) or is interrupted, the next start puts the former data back from the safety backup by itself. `backup pending`, like the card in Settings › Administration › Backup, says that the rollback was done, with the reason.
- 🗑️ **The safety backup is deleted** once the restore is settled: when it is kept, and after a rollback once the data is back. To keep the data of before, [make a backup](create_app.md#settings-backup) before you confirm.

!!! example "The room a restore needs"

    The data takes 400 MB and, once the archive is checked, the disk has 600 MB free. The start needs room for the safety backup, at most 400 MB, plus the 64 MB LibreFolio always keeps free: 464 MB, which fits. With 400 MB free it would not, and the check blocks the restore ([The Disk Reserve](space.md#disk-reserve)).

??? info "💽 No room for the safety backup at the start"

    If the disk filled up since the check, the start leaves the data as it is and the restore waits: the card says there is not enough free space for the safety backup (`no_space` in `backup pending --json`). Free some space, then restart LibreFolio.

??? info "👤 An account waiting for its email verification"

    It stops waiting: when its owner asks the sign-in page for a new link, the page answers that the account is disabled. An administrator reactivates it with **Reactivate** ([What Each Action Does](../users/accounts.md#actions)) or deletes it ([Delete an Account](../users/delete.md#delete)) so that its owner signs up again.

---

## 🔌 Who Starts LibreFolio Again {: #supervisors }

**Restore and restart**, in Settings › Administration › Backup, and [`backup restore`](../cli_backup/restore.md#backup-restore) on the command line start LibreFolio again by themselves, in the Docker image and with `dev.py server`: the same process starts again, and the container is not restarted.

A first start that fails ends LibreFolio: whatever supervises it starts it again, and that start puts the former data back.

| Supervisor | Starts LibreFolio again after a failed start |
| --- | --- |
| Docker Compose | Yes, with `restart: unless-stopped`, in both compose files LibreFolio ships |
| systemd | With `Restart=always` |
| None | No: start LibreFolio yourself, and the way back happens at that start |

!!! warning "🔁 A server started with uvicorn directly"

    A server you start with `uvicorn` yourself, not through the image, only stops at **Restore and restart** or `backup restore`. Its supervisor must start it after a clean stop too: `on-failure` does not.

---

<nav class="lf-step-nav" markdown>
[← 2. Check a Backup](check.md){ .lf-step-nav__prev }
[What Follows →](index.md#what-follows){ .lf-step-nav__next }
</nav>
