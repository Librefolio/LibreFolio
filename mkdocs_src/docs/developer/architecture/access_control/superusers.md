# 👑 Superusers and the User CLI {: #superusers }

Besides the broker roles, every account carries one system-wide flag, `users.is_superuser`: the *administrator* of
the admin manual. It belongs to the account, not to a broker. Whoever has a shell on the server manages accounts with
`./dev.py user …` (`scripts/user_cli.py`); the admin commands are in
[Command-Line Tools](../../../admin/cli_tools/index.md).

---

## ⬆️ Granting the Flag

An account becomes a superuser:

- **The first account registered**: `POST /api/v1/auth/register` while `first_account_open()` holds, that is while
  `count_users()` is 0, inactive accounts counted. Accepted whatever the [registration mode](registration.md#registration-modes),
  and an administrator even when the invitation it spends grants a regular account.
- **Through an invitation** that grants it (`grants_admin`, see [Invitations](registration.md#invitations)).
- **From the command line**: `./dev.py user create` without `--role user`. `--role admin` is the default:
  `user_cli.py` maps it to its internal `create-superuser` command, which calls `user_service.create_user()` with
  `is_superuser=True`. `--role user` maps to `create-user` (`is_superuser=False`): a regular account, even as the
  first account of an empty database.
- **By a promotion**: `./dev.py user promote`, or `PATCH /api/v1/users/{user_id}` with `is_superuser: true`.
- **From the environment**: the administrator of `LIBREFOLIO_ADMIN_EMAIL` is a superuser from its creation by the
  startup, inactive until its setup link is spent ([The Initial Administrator](initial_admin.md#initial-admin)).

---

## ⬇️ Promote, Demote, Deactivate

- **Promote and demote** go through `user_service.set_user_admin()` from the CLI and `update_user_status()` from the
  [administrator API](admin_api.md#admin-user-api). The CLI refuses a no-op (*already an admin*, *not an admin*).
- **Both refuse** the demotion of the last active administrator and of the
  [initial administrator](initial_admin.md#initial-admin) waiting for its setup; the API route refuses the latter
  first, `409` `PENDING_SETUP`.
- A **demotion** ends every session of the account (`user_service.end_sessions()` raises `users.session_version`, see
  [Session Revocation](../security/sessions.md#session-revocation)). A promotion does not.
- **Deactivation** (`user deactivate`, `set_user_active()`, or the administrator API) refuses the last active
  administrator and ends every session. `user activate` lets the user sign in again, but brings no old session back.
- **Stale reads**: `set_user_active()`, `set_user_admin()` and `update_user_status()` read the account again under
  SQLite's write lock before they decide ([Decided under the write lock](admin_api.md#decided-under-the-lock)). They
  read there the last-administrator guard, then «waiting»: `set_user_admin()` reads it to refuse a demotion,
  `set_user_active()` and `update_user_status()` to tell a cancellation from a deactivation
  ([A setup completed meanwhile](setup_link.md#setup-completed-meanwhile)).

!!! example "A setup in the same millisecond"

    A new instance has one account, the initial administrator waiting for its setup. Its owner spends the setup link
    while the operator runs `user demote` or `user deactivate` on it. Read under the lock, the account is the last
    active administrator: both commands refuse, and nothing changes.

---

## 🗑️ The Last Administrator and Deletion {: #the-last-administrator-and-deletion }

- **Self-deletion**: `DELETE /api/v1/auth/users/me` answers `400` to an administrator when no other active
  administrator remains, with `detail` `{"error_code": "LAST_ADMIN", "message": "Cannot delete account: you are the
  last active administrator"}`. The count (`count_active_superusers()`) is taken under the write lock. The deletion
  dialog words it with its own key ([Account Errors](../../frontend/components/features/settings/account-deletion.md#account-errors)).
- **The administrator API deletes no administrator**, active or not: `DELETE /api/v1/users/{user_id}` answers `409`
  `DEMOTE_FIRST` until the account is demoted. The exception is the initial administrator waiting for its setup,
  which cannot be demoted and is deleted directly ([Deleting an Account](account_deletion.md#admin-account-deletion)).

---

## ⏱️ Applied at the Next Request

The user CLI writes the database directly, with the server running or not, and `get_current_user()` reloads the user
on every request.

- A **deactivated** account gets `401` *User account is disabled*. Its login, with the right password, gets `403`
  `ACCOUNT_DISABLED`, or `403` `EMAIL_NOT_VERIFIED` while it waits for its email verification.
- **`user reset`** (`user_service.reset_password()`) sets the new hash, computed in a worker thread off the event loop,
  and ends every session in the same commit. The same commit revokes the account's live
  [password-reset links](reset_links.md#reset-links) and retires its setup links
  ([Set up another way](setup_link.md#set-up-another-way)). To keep the account out altogether, deactivate it.
- **The account's own changes** end its other sessions too: a password change (`POST /api/v1/auth/change-password`)
  and an email change (`PUT /api/v1/auth/profile`, which asks for the current password: see
  [Changing the Email](../security/sessions.md#email-change)). The device that made the change gets a new cookie. A username
  change ends no session.
- **A new address** revokes the account's live `email_change`, password-reset and setup links
  (`user_service.update_profile()`): a change asked for before cannot move it again.

Every change that ends sessions is in [Session Revocation](../security/sessions.md#session-revocation).

---

## 🏠 Giving a Managed Instance Back to Its Owner

On a managed instance, `./dev.py user reassign-owner <username>` (`cmd_reassign_owner`) gives an account the address
of `LIBREFOLIO_ADMIN_EMAIL`. It runs `instance_owner.assign_owner_and_send_reset()`, the treatment of a restore that
closes the password: unusable password, sessions ended, links neutralised, one reset link. When the last restore still
waits for its owner, it also closes that
([The Owner's Account](../security/instance-block.md#restore-interrupted-owner)). It refuses on a non-managed profile.
With no account to give, `backup pending --recover new_owner` creates one ([An Account Created for the
Owner](../security/instance-block.md#restore-new-owner)).
The owner's address in general: [The Owner's Address](admin_api.md#owner-email-change).

`./dev.py user owner-link` (`cmd_owner_link`) sends the owner's pending link again
([The Owner's Link](admin_api.md#owner-link)). It has exit codes of its own, so `_run_user_command()` returns them before
the dispatch that reduces every other command to `0` or `1`; `text_to_stderr()` (`scripts/cli_base.py`), shared with
`backup pending --json`, keeps stdout for its one JSON line.

---

## 🔤 Input Checks

- **Password rules**: `create` and `reset` call `validate_password()` in `scripts/user_cli.py`, a thin wrapper over
  `password_policy.failed_rules()`: the rules of the API and the app ([Password Rules](../security/passwords.md#password-rules)),
  checked before the database is read.
- Each rule missed prints a line that starts with its code, such as `digit: the password must contain a digit`, and
  the command exits with `1`.
- **Usernames and addresses**: `create` refuses a username holding `@` or outside 3 to 50 characters, as registration
  and the Profile do. `create` and `set-email` refuse an address that is another account's username, in any A–Z case.
  Both go through `user_service.create_user()` and `user_service.update_profile()`.
- The command prints the service's message after `❌` (*A username cannot contain @: the sign-in reads it as an email
  address*, *A username must be 3 to 50 characters long*, *Email already registered*) and exits with `1`, writing
  nothing.
- The service's refusal is an `AccountError`, a `str` that also carries a `code`, which the API reads instead of the
  message. See [Which Account an Identifier Names](../security/sign-in.md#sign-in-identifier).
