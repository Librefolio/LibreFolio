# 🔐 Access Control and User Administration

Who may do what in LibreFolio, at two levels:

- **On a broker**: a role (`OWNER`, `EDITOR`, `VIEWER`) and an ownership share, per user and per broker. This is the
  broker RBAC.
- **On the instance**: the system-wide administrator flag (`users.is_superuser`), who may create an account, and what
  an administrator or the server's operator can do to the other accounts.

How users, brokers and sessions fit together is in [Users, Authentication, and Brokers](../users_and_brokers.md).

```mermaid
flowchart LR
    U[User] -->|role + share| B[Broker]
    U -->|is_superuser| A[Administrator]
    A -->|admin API| U
    O[Server operator] -->|./dev.py user| U
    E[Environment] -->|LIBREFOLIO_ADMIN_EMAIL| I[Initial administrator]
```

---

## 🛡️ Broker Access

- 🛡️ **[Broker Roles and Rules](broker_roles.md)** — the three roles, the ownership share, the last-owner rule,
  leaving and self-demotion, the `/brokers/{broker_id}/access` routes.

---

## 👥 User Administration {: #registration }

- 👑 **[Superusers and the User CLI](superusers.md)** — who becomes an administrator, promote and demote, the last
  administrator, what `./dev.py user …` changes and checks.
- 🚪 **[Registration, Invitations and the User Limit](registration.md)** — the registration modes, what a registration
  answers, invitations, `LIBREFOLIO_MAX_USERS` and the state «over the limit».
- 🛠️ **[The Administrator API](admin_api.md)** — the `/api/v1/users` routes, decisions under SQLite's write lock,
  protected accounts, the owner's address on a managed instance.
- 🗑️ **[Deleting an Account](account_deletion.md)** — the rule broker by broker, the shared helper, the preview, the
  administrator's refusals.
- 🔑 **[Password-Reset Links](reset_links.md)** — issued, spent and revoked.
- 👑 **[The Initial Administrator](initial_admin.md)** — the `LIBREFOLIO_ADMIN_*` variables, the startup step, the
  setup route.
- 🔗 **[The Setup Link after Creation](setup_link.md)** — the status for a hosting panel, a new link, other ways in,
  the cancellation.

The administrator's side is in [Global Settings](../../../admin/settings/index.md), section «Who Can Sign Up»;
[Configuration](../../../admin/configuration/index.md), section «Accounts and Sign-ups»; and
[Command-Line Tools](../../../admin/cli_tools/index.md), section «Manage Users».
