# 🗑️ Account Deletion and Account Errors

The one dialog that deletes an account, one's own or another's, and the module that turns a refused account call into
the words the interface shows.

---

## 🗑️ AccountDeletionDialog {: #accountdeletiondialog }

`lib/features/settings/AccountDeletionDialog.svelte`: the one dialog for deleting an account, one's own from
[ProfileTab](profile.md#profiletab) or another's from [UsersTab](users.md#userstab). A `ModalBase` with `trapFocus`.
The rule it shows and applies is the backend's:
[Deleting an Account](../../../../architecture/access_control/account_deletion.md#admin-account-deletion).

| Prop | Role |
|---|---|
| `open` | Opens the dialog; every opening loads the preview again and clears the typed name |
| `mode` | `'self'` or `'admin'` |
| `account` | `{id, username, is_active}` |
| `testIdPrefix` | The prefix `p` of every test id: `profile-delete` in the Profile tab, `users-delete` in the Users tab |
| `onClose` | Closes the dialog: cancel, a close request of `ModalBase`, or once **Deactivate** is done |
| `onDeleted(result)` | After a deletion, with `{user_id, brokers_deleted}`, the number of brokers that went |
| `onDeactivate?` | Administrators only: deactivate the account instead |

| | `mode="self"` | `mode="admin"` |
|---|---|---|
| Preview | `GET /auth/users/me/deletion-preview` | `GET /users/{id}/deletion-preview` |
| Deletion | `DELETE /auth/users/me` | `DELETE /users/{id}` |
| Title and warning | `settings.deleteAccountConfirm`, `settings.deleteAccountWarning` | `settings.accountDeletion.titleAdmin`, `settings.accountDeletion.warningAdmin` |
| After a deletion | ProfileTab: `auth.logout()`, then `/` | UsersTab: closes the dialog, reloads |

**Deactivate first.** In `admin` mode, for an active account and with `onDeactivate` given, the dialog opens with
*Deactivate instead?* and `${p}-deactivate`, which awaits `onDeactivate()`, then closes. The Users tab passes its own
deactivation (`PATCH {is_active: false}`, `accounts.user.deactivated`, reload).

**Preview** (`${p}-preview`; `${p}-dialog` carries `data-busy` while it loads):

- `${p}-broker-deleted`, with `data-broker-id` and `data-transactions`, for each broker that goes (or
  `settings.accountDeletion.noBrokersDeleted`);
- `${p}-broker-left`, with `data-broker-id` and `data-role` (`OWNER`, `EDITOR` or `VIEWER`), for each broker where only
  the access goes;
- `${p}-unpaired`, with `data-count`, when `transfers_unpaired` is above 0.

**Confirmation.**

- `${p}-confirm-input` stays disabled until the preview is in.
- `${p}-confirm` (`settings.deleteAccountPermanently`) is enabled only while the typed text equals the username
  exactly. `${p}-cancel` closes.
- A failed preview shows `settings.accountDeletion.previewFailed` in `${p}-error`, and the deletion stays out of reach.

**Outcome.**

- A success notifies `accounts.user.deleted`, with a success toast (`settings.accountDeletion.deletedSelf`, or
  `deletedAdmin` with `{username, count}`), then calls `onDeleted`.
- `brokers_deleted` is counted from the preview, as the deletion answers no numbers.
- A failure shows `${p}-error`, with `data-error-code`, and notifies `accounts.action.failed` with an error toast.
- The last active administrator deleting their own account gets the `400` `LAST_ADMIN`, shown as
  `settings.usersTab.errors.LAST_ADMIN_DELETION`, *You are the last active administrator: make another account an
  administrator before deleting yours.*, and the dialog stays open.

---

## ⚠️ Account Errors {: #account-errors }

`lib/features/settings/users/accountErrors.ts` turns a failed call into what the UI shows, for the Users tab, its
dialogs and the deletion dialog.

- `describeAccountError(error, action?)` returns `{code, key, params?, message?}`.
- `accountErrorText(error, $_)` returns `message` when there is one, the translated `key` otherwise.

| Answer | `code` | Shown |
|---|---|---|
| `detail.error_code` among `LAST_ADMIN`, `USER_LIMIT_REACHED`, `REGISTRATION_DISABLED`, `ACCOUNT_PROTECTED`, `SELF_DELETION`, `DEMOTE_FIRST`, `PENDING_SETUP`, `SETUP_COMPLETED` (`ACCOUNT_ERROR_CODES`) | that code | `settings.usersTab.errors.<code>`, but for `LAST_ADMIN` on a deletion (next row); a `detail.billing_url` is passed as `params.billingUrl` |
| `detail.error_code` `LAST_ADMIN` on a deletion (`action` is `'delete'`) | `LAST_ADMIN` | `settings.usersTab.errors.LAST_ADMIN_DELETION` |
| `404` | `NOT_FOUND` | `settings.usersTab.errors.NOT_FOUND` |
| `422` | `INVALID_INPUT` | `settings.usersTab.errors.INVALID_INPUT` |
| `500` of a deletion (`action` is `'delete'`) | `DELETION_FAILED` | `settings.usersTab.errors.DELETION_FAILED`: nothing was deleted |
| `400` or `409` whose `detail` is a sentence | `null` | The server's sentence, as it is |
| Anything else | `null` | `settings.usersTab.errors.generic` |

What some codes mean:

- `PENDING_SETUP` is the `409` of a reactivation or a demotion of the initial administrator waiting for its setup: a
  list loaded earlier may still offer either.
- `SETUP_COMPLETED` is the `409` of a cancellation of a setup link that the administrator spent since the list was
  loaded.
- `LAST_ADMIN_DELETION` says to make another account an administrator first. On a deletion `LAST_ADMIN` can only be the
  `400` of `DELETE /auth/users/me`, the last active administrator deleting their own account, as another
  administrator's deletion answers `409` `DEMOTE_FIRST`.
- Without `'delete'`, the `409` `LAST_ADMIN` of a deactivation or a demotion keeps `settings.usersTab.errors.LAST_ADMIN`.
- The server's sentence is a fallback for a refusal that carries no code. Every `400` and `409` of the calls these
  components make carries one.
