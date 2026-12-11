# 🔁 A New Setup Link for the Initial Administrator {: #setup-link }

```bash
pipenv run ./dev.py user setup-link
```

The command prints a new setup link for the administrator created from `LIBREFOLIO_ADMIN_EMAIL` at the first start ([The Initial Administrator](../../configuration_accounts/initial_admin.md#initial-admin)), as long as nobody has used theirs: they open it, choose the password and are signed in. Use it when the link has expired, got lost or was cancelled.

- ⏱️ The link works once, for 72 hours. The earlier setup links are invalidated, the one of `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` included.
- 🚫 After a cancellation — **Cancel setup link** in [Users & Invitations](../waiting.md#cancel-setup), or `user deactivate` on the waiting administrator — the administrator still waits: this command gives it a new link.
- 📮 After a new address for the waiting administrator — `LIBREFOLIO_ADMIN_EMAIL` changed before a restart, or [`user set-email`](set_email.md#set-email) — its links, sent to the old address, are invalidated: this command gives it a link for the new one. The same address with other capitals of the letters A-Z is no change: the link keeps working.
- 🔚 Set up another way — `user activate`, or a password from `user reset` or from a [reset link](reset_link.md#reset-link) — the administrator waits no more: its links are invalidated for good and the command stops with the error below.
- 🌐 Complete link with `LIBREFOLIO_PUBLIC_URL`, the path only (`/setup#token=…`) without it ([as for invitations](invite.md#invite)).
- 📧 The command only prints the link: it sends no email.
- ❌ Without a waiting administrator, the command stops with `No administrator account is waiting for its setup link` and exits with `1`. The same if the administrator completes the setup while the command runs: the command checks again just before it issues the link and gives none to an account already set up.
