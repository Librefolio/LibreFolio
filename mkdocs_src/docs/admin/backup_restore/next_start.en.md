# 🔄 The Start After a Restore {: #next-start }

A confirmed restore waits for the next start of LibreFolio, from the app or from the command line alike. That start swaps the data, and keeps the swap only if it completes: until then the former data is still there.

```mermaid
flowchart LR
    A[Restore confirmed] --> B[Next start: swap]
    B --> C{First start completes?}
    C -- yes --> D[Restore kept, former data removed]
    C -- no --> E[Next start puts the former data back]
```

---

## 🔀 What Changes {: #what-changes }

- 🔀 **The swap.** The database and the three folders of files change places with the checked copy, in an instant whatever the size. `secrets/`, `logs/`, `scheduler_state.json` and `backups/` stay as they are: the installation keeps its own instance key, and the keys of the data providers were already re-encrypted with it on the copy.
- 🚪 **Every session ends.** Everyone signs in again, on every device, with an account of the backup and the password it had then.
- 🔗 **One-time links are revoked.** No invitation, password-reset or email-verification link sent before works any more, not even those in the backup: send new ones.
- ✅ **The first start must complete.** If it fails (failed migration, damaged file), the next start puts the former data back by itself, and `backup pending`, like the card in Settings › Administration › Backup, says that the rollback was done, with the reason.

??? info "👤 An account waiting for its email verification"

    It stops waiting: when its owner asks the sign-in page for a new link, the page answers that the account is disabled. An administrator reactivates it with **Reactivate** ([What Each Action Does](../users/accounts.md#actions)) or deletes it ([Delete an Account](../users/delete.md#delete)) so that its owner signs up again.

---

## 🔌 Who Starts LibreFolio Again {: #supervisors }

You start the restore: with the restart of the command line, or with **Restore and restart** in Settings › Administration › Backup, which stops LibreFolio. Nothing in LibreFolio restarts the server: whatever supervises it does, after that stop and after a first start that fails.

| Supervisor | Restarts LibreFolio by itself |
| --- | --- |
| Docker Compose | With `restart: unless-stopped`, in both compose files LibreFolio ships |
| systemd | With `Restart=always` |
| None | No: start LibreFolio yourself, and the restore, or the way back, happens at that start |

!!! warning "🔁 A policy that restarts only after a failure"

    **Restore and restart** stops LibreFolio cleanly: a policy such as `on-failure` does not start it after that stop.

---

<nav class="lf-step-nav" markdown>
[← 2. Check a Backup](check.md){ .lf-step-nav__prev }
[What Follows →](index.md#what-follows){ .lf-step-nav__next }
</nav>
