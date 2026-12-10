# 🗑️ Deleting an Account

An account is deleted by its holder, from the profile (`DELETE /api/v1/auth/users/me`), or by an administrator
(`DELETE /api/v1/users/{user_id}`). Both apply one rule, broker by broker, and share one helper. A deletion cannot be
undone.

---

## 📏 The Rule, Broker by Broker {: #deletion-rule }

The rule is the last-owner rule of `BrokerService.leave_broker()` (`backend/app/services/brokers/access.py`, see
[Broker Roles and Rules](broker_roles.md#self-management)):

| The account's role on the broker | The deletion |
|----------------------------------|--------------|
| `OWNER`, the only one | Deletes the broker, with its transactions and its BRIM report files |
| `OWNER`, with another `OWNER` | Removes the account's access; the broker stays |
| `EDITOR` or `VIEWER` | Removes the account's access; the broker stays |

Another `OWNER` row counts whether or not its account is active: an inactive co-owner keeps the broker.

!!! example "Two brokers, two outcomes"

    Anna is the only `OWNER` of «Degiro» (42 transactions) and co-owns «IBKR» with Marco. Deleting Anna's account
    deletes «Degiro» with its 42 transactions; «IBKR» stays, with Marco as its only `OWNER`.

---

## ⚙️ One Helper for Both Routes

`user_service.delete_account(session, user)` returns `AccountDeletionResult(deleted_broker_ids, files_removed)`.

1. It calls `delete_user()`, which applies the rule to each broker of the account in order of id, deletes the account
   and commits once.
2. On any failure `delete_user()` rolls back and re-raises: nothing is deleted, and the route answers `500` *Account
   deletion failed: nothing was deleted*.
3. The report files live on disk, outside the transaction: `storage.delete_files_for_brokers()` removes those of the
   deleted brokers after the commit, in a worker thread (`asyncio.to_thread`). A failure there is logged and leaves
   the deletion done: the request still succeeds.

`get_current_user()` finds no deleted account, so its sessions get `401` at their next request.

---

## 👁️ The Preview

`user_service.preview_user_deletion(session, user_id)` computes, by the same rule and writing nothing, what
`delete_user()` would take (`None` for an unknown user). The API returns it as `AccountDeletionPreviewRead`:

- to any signed-in user, for their own account: `GET /api/v1/auth/users/me/deletion-preview`;
- to an administrator, for any account: `GET /api/v1/users/{user_id}/deletion-preview`.

```json
{
  "user_id": 7,
  "username": "alice",
  "brokers_deleted": [{"id": 3, "name": "Degiro", "transactions": 42}],
  "brokers_left": [{"id": 5, "name": "IBKR", "role": "OWNER"}],
  "transfers_unpaired": 1
}
```

- `brokers_deleted` and `brokers_left` are in order of broker id; `role` is the account's role on a broker that stays:
  `OWNER`, `EDITOR` or `VIEWER`.
- **`transfers_unpaired`** counts the transactions that stay but are linked by `related_transaction_id`, in either
  direction, to a transaction that goes: the halves of pairs left without their partner. Each staying half counts
  once, whatever broker it is on.

What becomes of a staying half is the rule of deleting a broker, `TransactionService.delete_by_broker()`: it loses its
link and becomes the standalone row a split of the pair leaves.

- A received `TRANSFER` becomes an `ADJUSTMENT`; without a cost basis, it gets its sender's Auto cost, computed while
  the sender's rows still exist.
- A `CASH_TRANSFER` or `FX_CONVERSION` becomes a `DEPOSIT` or a `WITHDRAWAL`, by its sign.
- The giving leg of a `TRANSFER` becomes an outgoing `ADJUSTMENT` without a value: its units only leave the quantity.

See [Broker Deletion](../../backend/transactions/service/broker_deletion.md#broker-deletion).

---

## 👤 The Own Deletion

`DELETE /api/v1/auth/users/me` deletes the caller's account. To an administrator, it answers `400` `LAST_ADMIN` when no
other active administrator remains, counted under the write lock ([The Last Administrator and Deletion](superusers.md#the-last-administrator-and-deletion)).

---

## 🛠️ The Administrator's Deletion {: #admin-account-deletion }

`DELETE /api/v1/users/{user_id}` deletes another account by the rule above. The administrator sees beforehand what it
would take with `GET /api/v1/users/{user_id}/deletion-preview`: `brokers_deleted`, `brokers_left` and
`transfers_unpaired`.

After `require_admin`, the deletion refuses, in this order:

1. `404` *User not found*: no such account.
2. `409` `SELF_DELETION`: the caller's own account, which is deleted from the profile.
3. `409` `ACCOUNT_PROTECTED`, with the `reason` of the [protection hook](admin_api.md#account-protection). It comes
   before `DEMOTE_FIRST` because demoting a protected account is refused too.
4. `409` `DEMOTE_FIRST`: an administrator, active or not. It must be demoted first, so the last administrator can
   never be deleted from here.

Each `409` carries `detail` `{error_code, message}`, plus `reason` for `ACCOUNT_PROTECTED`. Otherwise the route calls
`delete_account()` and answers `204` with an empty body.

### ⏳ The Initial Administrator Waiting for Its Setup {: #the-initial-administrator-waiting-for-its-setup }

`DEMOTE_FIRST` never answers the initial administrator waiting for its setup (`is_pending_admin()`): it cannot be
demoted (`409` `PENDING_SETUP`) and never was an active administrator, so it is deleted directly. This is the hard
cancellation of its setup:

- its setup links go with it (`account_tokens.user_id` cascades), and its place is freed;
- nobody waits any more: `./dev.py user setup-link` finds nobody, and a next start with the variables still set
  answers `ignored`, since the instance has accounts ([At Startup](initial_admin.md#at-startup)).

### 🔒 Read under the Write Lock

Whether the account is an administrator, and whether it still waits, is read under SQLite's write lock, on the
account read again ([Decided under the write lock](admin_api.md#decided-under-the-lock)):

- one set up or promoted since the route's first read answers `DEMOTE_FIRST`, rolled back, nothing deleted;
- one deleted meanwhile answers the `404` of point 1.

### 📜 Log and Blocked Instance

- **Log**: one structured event, *Account deleted by an administrator*, with `user_id`, `username`, `admin_id`,
  `brokers_deleted` (the ids of the deleted brokers) and `files_removed`.
- A failure logs *Account deletion by an administrator failed: nothing was deleted*, with `user_id`, `admin_id` and
  the traceback.
- **Blocked instance**: the own deletion and its preview are on `ALLOWED_WHEN_BLOCKED`
  (`backend/app/api/v1/instance_block.py`). The administrator's preview and deletion are not: `423` for a signed-in
  caller, `401` for anyone else ([Instance Block](../security/instance-block.md#instance-block)).

---

## 🧪 Tests

| Command | File | Covers |
|---------|------|--------|
| `./dev.py test services account-deletion-preview` | `backend/test_scripts/test_services/test_account_deletion_preview.py` | In seven scenarios, the preview names exactly the brokers `delete_user()` then deletes; the counts; nothing written; the report files removed once, after the commit, never when nothing is deleted or the deletion fails |
| `./dev.py test api account-deletion` | `backend/test_scripts/test_api/test_account_deletion_api.py` | The own deletion and its preview, over HTTP |
| `./dev.py test api users-admin` | `backend/test_scripts/test_api/test_users_admin_api.py` | The administrator's routes |
