# 🔔 Email Change

A change of an account's email address sends emails in two moments. While a change asked from Profile waits for its
link, `backend/app/services/accounts/email_change.py` sends the link to the new address and a notice to the current
one. Once a change is complete, `flows.email_changed_work()` tells both the previous and the new address.

The account side of the change (the current password, `user_service.move_email()`, the sessions that end) is in
[Changing the Email](../../architecture/security/sessions.md#email-change).

```mermaid
flowchart TD
    Put["PUT /auth/profile<br/>new email"] --> Mode{"verification_mode()"}
    Mode -->|immediate| Moved["address moved"]
    Mode -->|verified| Req["request_change()<br/>link to the new address<br/>notice to the current one"]
    Req --> Click["POST /email/email-change/confirm"]
    Owner["host's link<br/>(managed instance owner)"] --> Click
    Click --> Moved2["address moved"]
    Moved --> Work["email_changed_work()"]
    Moved2 --> Work
```

---

## 📬 A Change Asked from Profile {: #flow-profile-email-change }

With email and links usable, `email_change.verification_mode()` is `verified` — `email_instance_config().links`, the
very condition `GET /api/v1/system/instance` publishes. Then `PUT /api/v1/auth/profile` does not change the address:
`email_change.py` holds the change until its link is clicked. Without them the mode is `immediate`, and the profile
route changes the address at once.

It sends through `delivery.send_email()` like every flow, and its tests are `./dev.py test services email-change`.

- **`admit_request()`** reads without writing: the address refused (`user_service.email_refusal()`: another account's
  address or username, the owner's reserved address), email and links usable, the instance's budget, the new
  mailbox's limit, the account's. The route calls it **before** saving a username, so a refusal leaves the profile as
  it was.
- **`request_change()`** revokes the account's earlier Profile links and issues a new `email_change` token (24 hours,
  `created_by_user_id` = the account: that marks a Profile link; the host's link of the owner has no creator) in one
  commit. It then sends `build_email_change_request_confirmation()` to the **new** address.
- **A send that fails** revokes the new link and removes its address, so it counts for no limit, and re-raises: nothing
  waits, and the answer is `429` or `502`, never the immediate change.
- **`email_change_requested_work()`** writes the notice to the current address as a background task
  (`build_email_change_requested()`), never raising. Nothing goes when email is off, the account is gone, or the
  mailbox is past its limit.
- **`resend()`** issues a new token for the same address and revokes the earlier ones **only after** the email went; it
  checks under the write lock that the request was not cancelled meanwhile. **`cancel()`**, **`pending()`** and
  **`pending_ids()`** (the accounts with a live Profile link, for the administrator's badge) complete it.
- **`confirm_profile_change(token, acting_user_id)`** reads the link without writing (next section).
- **Revocations** live in `user_service.revoke_pending_email_change()`: a password change or reset and a deactivation
  call it, and it never touches a link without `created_by_user_id`.

No log line holds an address or a token: `user_id`, `token_id` and a reason.

### 🔓 The Click {: #profile-change-confirm }

`confirm_profile_change()` is called by [`POST /email/email-change/confirm`](api.md#api-email-change-confirm), in this
order:

1. A dead link raises its status (`ProfileEmailChangeLinkInvalidError`), to anyone.
2. A live link whose account is not `acting_user_id` writes nothing and raises `ProfileEmailChangeSignInRequiredError`
   without a session, or its subclass `ProfileEmailChangeOtherAccountError` for another account's session. The link
   stays valid.
3. The link is spent (the first write: of two clicks one wins), the conditions are read again, and
   `user_service.move_email()` runs in a savepoint.
4. A condition that fails — the account gone, inactive or protected, the address taken meanwhile — revokes the link in
   the same transaction, and the refusal is `revoked`.

### 🚦 Its Limits

| Limit | Counted on |
|-------|------------|
| 5 confirmation emails an hour per account (`CONFIRMATIONS_PER_HOUR`), requests and resends together | The account's Profile rows that still carry an address: valid across processes, and a failed send spends nothing |
| A resend not within 60 seconds of the last (`RESEND_MIN_INTERVAL`) | The same rows |
| `EMAIL_CHANGE_LINKS_BY_MAILBOX`: 3 confirmations an hour | The new address through [`mailbox_budget_key()`](limits.md#mailbox-key) |
| `EMAIL_CHANGE_REQUESTED_BY_MAILBOX`: 3 notices an hour | The current address, apart from `EMAIL_CHANGE_NOTICES_BY_MAILBOX` |
| The hourly budget of the instance | As for any email |

A spent budget or a refusing server is an error, never a fall back to the immediate change, which would skip the check.

---

## 🔔 An Email Address Changes {: #flow-email-changed }

`email_changed_work(user_id, old_address, new_address, *, by_host=False, provider=None)` sends the two emails of a completed change of
address: the notice to the address the account had, and the confirmation to the address it has now. It runs after the
answer, as a background task with a session of its own, and never raises.

It is queued only when the change is complete:

- by `update_profile` (`PUT /api/v1/auth/profile`, `backend/app/api/v1/auth.py`) in the `immediate` mode, on the
  request's engine (`session.bind`), after a change of address — an `email` that differs from the stored one,
  compared exactly, saved with the current password — with the address read before the change;
- by [`POST /email/email-change/confirm`](api.md#api-email-change-confirm) after the click on the link, with `by_host`
  false for a Profile link and true for the owner of a managed instance;
- by the [return from the sign-in provider](../../architecture/security/sign-in-provider.md), with `provider` (its name),
  when the address followed it, at a sign-in or a synchronisation. Only the **old** address is told, with
  `build_provider_email_changed()`: whoever changed the address did so there. An address that was still waiting for its
  verification is not told: nobody ever proved it was theirs.

In the `verified` mode `update_profile` neither changes the address nor queues this: it queues
`email_change_requested_work()` ([A Change Asked from Profile](#flow-profile-email-change)). A username-only change, or
a refused one, queues nothing.

The work, in this order:

1. The old and the new address the same, as `user_service.same_email()` compares them (A–Z in any case, nothing else
   folded): nothing, not even a log line. The routes queue it only for a real change, so this is a second guard.
2. Email off — no host set, the default of a self-hosted instance — gives an `info` event, never a warning. The
   configuration is read in a worker thread.
3. An account that no longer exists: an `info` event.
4. Email usable now ([`require_email()`](flows.md#flows)): set but unusable, or the instance blocked, ends with the
   `warning` event `Email change notice: not sent`.
5. The account's limit, peeked: `EMAIL_CHANGE_NOTICES_BY_ACCOUNT` (3 an hour, by `user_id`). Past it, nothing is
   composed and nothing is spent.
6. Two emails in the [account's language](flows.md#flows), the previous address first, with the instance's name alone
   ([No Stranger's Text](messages.md#no-strangers-text)): `build_email_changed()` to the **old** address and
   `build_email_changed_new_address()` to the **new** one, both with `by_host`. With `provider`, only the first goes, with
   its own text.

Each of the two emails goes through its own step:

- the mailbox's limit `EMAIL_CHANGE_NOTICES_BY_MAILBOX` (3 an hour, by the address through
  [`mailbox_budget_key()`](limits.md#mailbox-key)) is peeked; a mailbox past it gets nothing, while the other email
  still goes;
- then `send_email()`, the «sent» event of its side, and the mailbox's hit;
- a refusal or a failure of one email is the `warning` event `Email change notice: not sent` with `recipient`, and
  never stops the other.

The account's limit is hit once, if at least one email went, so an email that did not go counts for nothing. Each email
spends a unit of the hourly budget like any other.

The emails carry no link, so they do not need `LIBREFOLIO_PUBLIC_URL`: the variable, when usable, only names the
instance (`LinksState.instance`), and `INSTANCE_FALLBACK`, «LibreFolio», does otherwise — never the host of a request,
which whoever sends the request writes.

### ⚖️ Why the Limits

Without them an account could point its email at any address, change it again, and so have the instance write to that
address as often as the hourly budget allows. Per account they bound what one account sends; per mailbox they bound
what one address receives, its aliases included.

The cost: whoever sends 3 notices to a mailbox in the hour silences the fourth. To do so they write to that mailbox
three times, and taking an account over still needs its password.

### 📝 What Is Logged {: #email-change-logs }

Their own events hold neither address; `Email sent` gives the domain of the recipient, as for any email
([What Is Logged](delivery.md#logs)).

| Event | Level | Fields |
|-------|-------|--------|
| `Email change notice sent to the previous address` | `info` | `user_id`, `language`: after `Email sent` |
| `Email change notice sent to the new address` | `info` | `user_id`, `language`: the confirmation to the address the account has now |
| `Email change notice: the previous mailbox is past its limit, not sent there` | `info` | `user_id`: the previous mailbox had 3 notices in the hour; the email to the new address is still tried |
| `Email change notice: the new mailbox is past its limit, not sent there` | `info` | `user_id`: the same for the new mailbox |
| `Email change notice: email is off, nothing sent` | `info` | `user_id`: no host is set, the default of a self-hosted instance, so never a warning |
| `Email change notice: past its limits, nothing sent` | `info` | `user_id`: the account had 3 changes with emails in the hour |
| `Email change notice: the account no longer exists, nothing sent` | `info` | `user_id` |
| `Email change notice: not sent` | `warning` | `user_id`, `reason` (the exception's class) and `code`, and `recipient` (`previous` or `new`) when one email failed: email set but unusable, a blocked instance, the hourly budget spent, an address that is not exactly one address, a message the server did not take |
| `Email change notice: the request failed` | `error` | `user_id`, `error`, the exception's class, and no traceback |
| `Email change requested notice sent to the current address` | `info` | `user_id`: `email_change_requested_work()` |
| `Email change requested notice: the mailbox is past its limit, not sent` | `info` | `user_id` |
| `Email change requested notice: not sent` | `warning` | `user_id`, `reason`, `code` |
| `Email change requested notice: the request failed` | `error` | `user_id`, `error` |
