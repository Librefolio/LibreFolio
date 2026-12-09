# 🔗 The Setup Link after Creation

What happens to the [initial administrator](initial_admin.md#initial-admin) and its setup link after the startup created
them: the status a hosting panel reads, a new link from the command line, the other ways to set the account up, its
place and its row in the Users tab, and the cancellation.

---

## 📊 The Setup's Status, for a Hosting Panel {: #setup-status }

`admin_setup_status(session, *, now=None)` tells the status route of a hosting panel where the setup stands. It answers
an `AdminSetupStatus`, a frozen dataclass:

- `state`, an `AdminSetupState` (a `StrEnum`, so it formats and serialises as its value: `none`, `pending`, `done` or
  `expired`);
- `setup_expires_at`, in UTC, for `pending` only, `None` otherwise.

It reads the `admin_setup` links of every account, though only the initial administrator ever gets one. Links of the
other purposes (invitations, password resets, email verifications) never count.

The status is not «waiting» (`pending_admin()`): an administrator whose link ran out or was [cancelled](#setup-cancel)
still waits, and its setup reads `expired`. The rule, in this order («done wins»):

1. **No `admin_setup` link stored**: `none`. None was ever issued, or the account that held them was deleted
   (`account_tokens.user_id` is `ON DELETE CASCADE`; see [Deleting an Account](account_deletion.md#admin-account-deletion)).
2. **Any `admin_setup` link consumed**: `done`. Spent by the setup, or retired because the account was
   [set up another way](#set-up-another-way). A consumption is final: no link is issued after one, so a stray newer
   link, which a setup through an older one leaves revoked, never makes a set-up instance read `expired`.
3. **Otherwise the latest link decides**, by `created_at` then `id`. Revoked without use (a cancellation, a new
   address) or past its expiry (`expires_at <= now`): `expired`. Otherwise `pending`, with that link's `expires_at` as
   `setup_expires_at`.

A link replaced by a newer one (`issue_setup_link()`, a re-arm) is revoked too, but the newer one is then the latest,
and decides. `now` is the clock (`utcnow()`) when left out. The function only reads: it writes and commits nothing,
leaves nothing in the session for its caller to commit, and never takes SQLite's write lock.

```mermaid
flowchart TD
    A{any admin_setup link?} -- no --> N[none]
    A -- yes --> B{any consumed?}
    B -- yes --> D[done]
    B -- no --> C{latest link revoked or expired?}
    C -- yes --> E[expired]
    C -- no --> P[pending + setup_expires_at]
```

---

## 🖥️ A New Link from the Command Line

`./dev.py user setup-link`, with no argument (`cmd_setup_link()` in `scripts/user_cli.py`), calls `issue_setup_link()`:

1. It revokes the waiting administrator's setup links.
2. Under the write lock that revocation took, it reads «waiting» again
   ([The Setup Link's Lifecycle](../security/account-token-links.md#setup-link-lifecycle)): an account set up meanwhile gets no link.
3. Otherwise it issues a generated link, 72 hours, which the command prints as `reset-link` prints its link: the full
   address with `LIBREFOLIO_PUBLIC_URL`, otherwise the path and a note. It sends no email.

Without a waiting administrator, or once it was set up meanwhile, it prints `❌ No administrator account is waiting for
its setup link` and exits with `1`. No API route issues a new setup link: the command line does.

---

## 🚪 Set Up Another Way {: #set-up-another-way }

The setup link is not the only way in, and the command line stays permissive on purpose: `./dev.py user activate` and
`./dev.py user reset` on the waiting administrator set it up without its link. `activate` alone leaves an active
account whose password nobody knows, until `user reset` or a [reset link](reset_links.md#reset-links) gives it one.

Whatever the way, the account's setup links are retired in the transaction of the change, with
`token_service.retire_tokens(…, purpose=AccountTokenPurpose.ADMIN_SETUP)`: revoked and consumed at once
([Revocation](../security/account-tokens.md#account-token-revocation)). The callers:

- **an activation**: `user_service.set_user_active()` (`user activate`), and `user_service.update_user_status()`
  (`PATCH /users/{user_id}`), which refuses the waiting administrator itself first (`409` `PENDING_SETUP`);
- **a new password**: `user_service.reset_password()` (`user reset`), `user_service.complete_password_reset()` (a reset
  link spent, one an administrator issued for the waiting account included) and `POST /auth/change-password`;
- **`complete_admin_setup()`**, when it [refuses a link](initial_admin.md#links-refused-at-their-spending) of an account
  already active or already set up.

This applies to every account with a setup link, not only the waiting one. Afterwards:

- the old link inspects `revoked` (the setup page's *withdrawn* card) and sets nothing (`400` `TOKEN_INVALID`);
- the account is out of `pending_admin_filter()`, inactive or not: `pending_setup` is `false`, and
  `PATCH /users/{user_id}` reactivates it as any inactive account (no `409` `PENDING_SETUP`);
- `issue_setup_link()` returns `None` (`user setup-link` prints its error), and the startup answers `ignored`.

A reset link issued and never spent retires nothing: the account keeps waiting, and its setup link still works.

---

## 🧾 Places and the Users Tab {: #places-and-the-users-tab }

**The user limit.** `user_usage()` counts the waiting administrator (`pending_admin_filter()`) beside the active
accounts and the live invitations, its link live or not: it holds a place from its creation, and keeps it once active.
Set up another way but still inactive, it waits no more and holds no place, as any inactive account
([The User Limit](registration.md#user-limit)).

**The administrator API** marks the account waiting for its setup:

- `GET /users` and the answer of `PATCH /users/{user_id}` carry `pending_setup` (`AdminUserRead`, default `false`).
  It is true for an account of `pending_admin_filter()`: inactive, with at least one `admin_setup` token and none
  consumed, live, expired or revoked alike, an administrator or not.
- A retired token is consumed, so an account set up another way is `false`. `registration_service.pending_admin_ids()`
  reads it for the list, `is_pending_admin()` for one account.
- `PATCH /users/{user_id}` with `is_active: true` on that account, alone or with `is_superuser`, answers `409` with
  `detail: {error_code: "PENDING_SETUP", message}` and changes nothing: nobody knows its password, and an activation
  would retire its setup links. The check comes before the user limit.
- A demotion is refused with the same detail: `is_superuser: false`, alone or with `is_active: false`, checked right
  after the [protection hook](admin_api.md#account-protection). The account keeps its role until its setup: its link
  is cancelled, or the account deleted, instead.

**The Users tab** ([UserRow](../../frontend/components/features/settings/users.md#userrow)) draws the account with the badge
*Waiting for setup*; **Cancel setup link** in place of **Reactivate**; **Remove administrator** turned off with the
reason `pending-setup`; **Delete** enabled; and a hint that names `dev.py user setup-link`. On a protected account, all
three buttons are off with the reason `protected`.

---

## ❌ Cancelling the Setup Link {: #setup-cancel }

Deactivating the waiting administrator cancels the link handed over:

- the Users tab's **Cancel setup link**, after a confirmation, sends `PATCH /users/{user_id}` with
  `{is_active: false, cancel_setup: true}`;
- `./dev.py user deactivate <username>` does the same from the command line.

Both revoke its setup links, live or expired (`user_service._end_setup_links()`). What follows:

- Whoever holds the link can no longer set the account up: inspected, it answers `revoked`, and `POST /auth/setup`
  with it answers `400` `TOKEN_INVALID`.
- The account keeps waiting: `pending_setup` stays `true`, in the `200` of the `PATCH` too; it keeps its place; its
  reactivation stays `409` `PENDING_SETUP`.
- A new link comes from `./dev.py user setup-link`, or from a new `LIBREFOLIO_ADMIN_BOOTSTRAP_TOKEN` at the next start.
  The same token re-arms nothing, being stored already: that start is `expired`, with the WARNING of a withdrawn link
  ([An Expired Link](initial_admin.md#an-expired-link)).
- The cancellation itself logs the WARNING of [The Setup Link's Lifecycle](../security/account-token-links.md#setup-link-lifecycle). A
  second `PATCH` finds no link left to revoke and changes nothing.

A [protected account](admin_api.md#account-protection) refuses the cancellation on the API, `409` `ACCOUNT_PROTECTED`,
nothing changed and the link still working. The command line stays above protection.

The hard cancellation is the deletion, which needs no demotion first for this account
([The Initial Administrator Waiting for Its Setup](account_deletion.md#the-initial-administrator-waiting-for-its-setup)).
Deactivating any other account retires the setup links it never consumed instead, so a stray one can never make it
wait for its setup.

---

## ⏱️ A Setup Completed Meanwhile {: #setup-completed-meanwhile }

The Users tab's row can be stale: the administrator may have spent its link since the list was loaded, or in the same
millisecond. Sent with `{is_active: false}` alone, the body of a deactivation, a cancellation from a row loaded before
the setup would deactivate the new owner.

So the tab adds `cancel_setup: true`, which makes the request the cancellation and nothing else:

1. `update_user_status()` reads «waiting» under SQLite's write lock, on the account read again
   ([Decided under the write lock](admin_api.md#decided-under-the-lock)).
2. An account that no longer waits answers `409` `SETUP_COMPLETED`, *This account does not wait for its setup: nothing
   was changed*, rolled back, with the INFO line *Setup cancellation refused: the account does not wait for its setup*
   (`user_id`).
3. The tab, which sends the field only from a waiting row, says the administrator completed its setup meanwhile, and
   reloads: the row shows the account active.

The message also fits a direct API call on an account that never waited.

Without the field, `{is_active: false}` keeps its meaning, a deactivation, decided on the account as the lock finds
it: in the same-millisecond race it deactivates the administrator just set up, and its answer is what the database
holds. The deletion and the command line read the account again under the lock as well
([Deleting an Account](account_deletion.md#admin-account-deletion), [Superusers and the User CLI](superusers.md#superusers)).

---

## 🧪 Tests

| Command | File | Covers |
|---------|------|--------|
| `./dev.py test services admin-bootstrap` | `backend/test_scripts/test_services/test_admin_bootstrap.py` | `admin_setup_status()` in every state (the types and the signature; `none`, `pending` to the microsecond, `done` three ways, `expired`; the link that replaced another; the order by `created_at` then `id`; the links of every account; nothing written; the clock without `now`); the cancellation revoking, another account's deactivation retiring, `user demote` refused; `user deactivate` and `user demote` of the only administrator while its setup completes |
| `./dev.py test api admin-setup` | `backend/test_scripts/test_api/test_admin_setup_api.py` | SETUP-014 to 018: what leaves the account waiting, `user deactivate` cancelling its link, the stray link of an account set up before |
| `./dev.py test api users-admin` | `backend/test_scripts/test_api/test_users_admin_api.py` | UADM-060 to 079, in process, on a private database where the bootstrap creates the waiting administrator: `pending_setup` on each state of a setup link, the `409` `PENDING_SETUP`, the demotion refused, the cancellation through the `PATCH`, the direct deletion, the protected cancellation refused; `TestTheSetupCompletedWhileTheUsersTabActs` |

Every test of `admin_setup_status()` holds `setup_status` in its name, so `./dev.py test services admin-bootstrap
setup_status` runs them alone.
