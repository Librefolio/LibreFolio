# 👥 Users Tab

The accounts of the instance, every account link and the places taken, for administrators. User side:
[Users & Invitations](../../../../../admin/users/index.md); backend:
[Administrator API](../../../../architecture/access_control/admin_api.md#admin-user-api).

```mermaid
flowchart TD
    U["UsersTab"] --> R["UserRow (one per account)"]
    U --> L["AccountLinksTable (open, closed)"]
    U --> I["InviteDialog"]
    U --> RL["ResetLinkDialog"]
    U --> D["AccountDeletionDialog"]
    I --> S["LinkShare"]
    RL --> S
```

The dialogs and the link panel are on [Account links](account-links.md); the deletion dialog and the error wording on
[Account deletion and errors](account-deletion.md); the tests on [Users tab tests](users-tests.md#users-tests).

---

## 👥 UsersTab {: #userstab }

`lib/features/settings/tabs/UsersTab.svelte`, the registry's `users` entry: administrators only, no props.

**Load.**

- On mount, `GET /users` and `GET /users/account-links` in parallel (`list_accounts_api_v1_users_get`,
  `list_account_links_api_v1_users_account_links_get`). The accounts and `usage` come from the first, the links from
  the second, split by their `state`: `open`, or closed (`used`, `expired`, `revoked`).
- The tab loads again when the browser tab comes back to the front (`visibilitychange`), unless a load already runs:
  an invitation accepted elsewhere changes the list.
- The root, `users-tab`, carries `data-busy` (`'true'` while the lists load, at mount and after every action;
  `aria-busy` too).
- A failed load shows `settings.usersTab.errors.load` above the list, with an error toast.

**Every action reloads.** `perform()` runs the call, notifies its outcome, then calls `load()` whether it succeeded or
not. The tab never updates a row by itself: it shows the backend's answer.

- The invitation and reset-link dialogs reload when they close (the new link is an open row).
- The deletion dialog reloads after a deletion.

### 🚪 The header {: #users-header }

**Registration mode** (`users-registration`, with `data-locked`, `data-mode`, `data-saving` and `data-shown`): an inline
select (`users-registration-mode`, its options `users-registration-option-*`), the same setting as the
[Global settings tab](global-settings.md#registration-mode).

- There is no Save button: a choice is saved at once by `saveRegistrationMode`, and `settings.global.saved`
  (`{keys: ['registration_mode'], count: 1}`) is notified. Choosing `open` first asks for a confirmation.
- A refusal goes back to the mode shown before, with an error toast, and notifies `accounts.registration.failed`
  (`{mode, code}`, the code being `SETTING_LOCKED_BY_ENV` when the mode is pinned by `LIBREFOLIO_REGISTRATION`).
- The select is disabled while `registration_locked` or while saving, and `users-registration-locked` then names the
  variable.
- The header also holds `users-reload-button` and the docs link `users-docs`.

**Usage.**

- `users-usage`, with `data-used` and `data-max` (empty without a limit), drawn with `settings.usersTab.usage`
  (*{used} / {max} accounts*) or `usageUnlimited`.
- `users-billing-link` (`target="_blank"`, `rel="noopener noreferrer"`) only when `usage.billing_url` is set.
- The instance is full when `max_users` is set and `used >= max_users`: banner `users-limit-banner` (`role="status"`),
  with `users-limit-billing-link` when there is a billing URL.

**Invite** (`users-invite-button`) is turned off (`aria-disabled`, with `data-disabled-reason`):

- `registration-disabled` when `instanceConfig.config.accounts.registration_mode` is `disabled`, checked first as the
  backend does;
- else `limit` when the instance is full.
- With `registration-disabled`, `users-invite-blocked` says why: `settings.usersTab.invite.blockedLocked`, naming
  `LIBREFOLIO_REGISTRATION`, when `registration_locked`; `settings.usersTab.invite.blocked` otherwise.

### 📋 The lists {: #users-lists }

- **Accounts** (`users-accounts`): one [`UserRow`](#userrow) per account, in the backend's order. `isSelf` compares
  the account with `$currentUser.id`; `isOnlyActiveAdmin` is true for the account that is the only one with
  `is_superuser` and `is_active`.
- **Account links** (`users-links`): two [`AccountLinksTable`](#account-links-table), the open links
  (`users-links-open`) and the closed ones (`users-links-closed`).
- The closed ones sit inside a `FoldPanel` folded by default (`users-links-closed-fold`, its title *Closed links
  ({count})*).

### ✅ Confirmations {: #users-confirmations }

One `ConfirmModal`, `testId="users-confirm"` (on its header; its buttons are `confirm-modal-confirm` and
`confirm-modal-cancel`), confirms:

- deactivate, cancel the setup link, demote and revoke a link, as `danger`;
- promote, sign out everywhere and restart the guides;
- choosing the `open` registration mode.

Title and message come from `settings.usersTab.confirm.<kind>.*`, the kind in camelCase (`cancelSetup`, `signOut`,
`revokeLink`…), with `{username}`. A link gets `{type}` and `{target}` (its account, else its address, else
`settings.usersTab.links.anyone`). The `open` mode's confirmation, not a danger one, reads
`settings.usersTab.registration.confirm.*`.

Reactivate runs at once; the reset link and the deletion open their own dialogs.

### 🔗 Cancel the setup link {: #cancel-setup }

`cancel-setup` is for the [initial administrator](../../../../architecture/access_control/initial_admin.md#initial-admin) waiting
for its setup. Once confirmed, `PATCH /users/{id}` `{is_active: false, cancel_setup: true}` revokes its setup links
([Cancelling the setup link](../../../../architecture/access_control/setup_link.md#setup-cancel)).

- The row still reads *Waiting for setup* afterwards, so a success toast (`settings.usersTab.toasts.setupCancelled`,
  *The setup link of {username} no longer works.*) tells what changed.
- `cancel_setup` makes the request a cancellation and nothing else, never the deactivation its `is_active: false`
  alone would be.
- When the administrator completed its setup after the list was loaded, the backend answers `409` `SETUP_COMPLETED`
  and changes nothing.
- The tab then shows `settings.usersTab.errors.SETUP_COMPLETED` in an error toast (*This administrator completed its
  setup in the meantime: nothing was changed.*), notifies `accounts.action.failed` with no success event, and reloads:
  the row shows the account active ([A setup completed meanwhile](../../../../architecture/access_control/setup_link.md#setup-completed-meanwhile)).

### 📊 Actions and events {: #users-actions }

| Action | Call | Event on success | Toast |
|---|---|---|---|
| deactivate | `PATCH /users/{id}` `{is_active: false}` | `accounts.user.deactivated` | — |
| cancel the setup link | `PATCH /users/{id}` `{is_active: false, cancel_setup: true}` | `accounts.user.setup-cancelled` | success |
| reactivate | `PATCH /users/{id}` `{is_active: true}` | `accounts.user.reactivated` | — |
| promote | `PATCH /users/{id}` `{is_superuser: true}` | `accounts.user.promoted` | — |
| demote | `PATCH /users/{id}` `{is_superuser: false}` | `accounts.user.demoted` | — |
| sign out everywhere | `POST /users/{id}/sessions/revoke` | `accounts.user.sessions-revoked` | success |
| restart the guides | `POST /users/{id}/onboarding/reset`, body `null`: every flow | `accounts.user.onboarding-reset` | success |
| revoke a link | `DELETE /users/account-links/{link_id}` | `accounts.link.revoked` | — |
| invite | `InviteDialog`: `POST /users/invites` | `accounts.invite.created` | — |
| reset link | `ResetLinkDialog`: `POST /users/{id}/password-reset-link` | `accounts.reset-link.created` | success |
| delete | `AccountDeletionDialog`: `DELETE /users/{id}` | `accounts.user.deleted` | success |

**App events.** Every outcome goes through `notify()` (`lib/stores/app/notify.svelte.ts`), which keeps it in
`window.__lf.events`, where the E2E reads it (`frontend/e2e/fixtures/app-events.ts`). The toast, when there is one, is
a field of the same call.

| Event | `detail` |
|---|---|
| `accounts.user.deactivated`, `setup-cancelled`, `reactivated`, `promoted`, `demoted`, `sessions-revoked`, `onboarding-reset` | `{user_id}` |
| `accounts.link.revoked` | `{link_id, purpose}` |
| `accounts.invite.created` | `{invite_id, grants_admin}` |
| `accounts.reset-link.created` | `{user_id}` |
| `accounts.user.deleted` | `{user_id, brokers_deleted, mode}` |
| `accounts.address.checked` | `{state, purpose}`, without a toast ([LinkShare](account-links.md#linkshare)) |
| `accounts.link.copied` | `{purpose}`, with a success toast ([LinkShare](account-links.md#linkshare)) |
| `accounts.registration.failed` | `{mode, code}`, with an error toast ([UsersTab](#userstab)) |
| `accounts.action.failed` | `{action, code}`, plus `user_id`, or `link_id` and `purpose`, when there is one, always with an error toast |

In `accounts.action.failed`, `action` is `load`, `deactivate`, `cancel-setup`, `reactivate`, `promote`, `demote`,
`sign-out`, `restart-guides`, `revoke-link`, `invite`, `reset-link` or `delete`; `code` comes from
[`accountErrors.ts`](account-deletion.md#account-errors).

---

## 🙍 UserRow {: #userrow }

`lib/features/settings/users/UserRow.svelte`. Props:

- `account` (`AdminAccount`, the `GET /users` item, with `holds_place`, `pending_setup`, `pending_verification` and
  `avatar_url` when they are sent: all four optional in `users/types.ts`);
- `isSelf`, `isOnlyActiveAdmin`, `full`, `onAction(action, account)`;
- `provider` and `mode`: the sign-in provider's name and the rule on passwords, from `signInDoor()`.

**What the row publishes.** The `<li>` is `users-row`, with `data-user-id`, `data-username`, `data-active`,
`data-admin`, `data-pending-setup`, `data-pending-email-change`, `data-pending-verification`, `data-protected`,
`data-no-way-in` and `data-self` (`"true"` or `"false"`).

- `data-pending-setup` is `"false"` when the field is absent, the answer of an older server.
- `data-pending-verification` is the derived state of an account waiting for its email verification, described below,
  not the raw flag.

**The toggle.** `users-row-toggle`, a button with `aria-expanded` and `aria-controls`, opens or closes the panel of
actions under the row. It shows:

- the chevron and the account's avatar;
- the username and the badges: `settings.usersTab.badges.you`, `admin`, `inactive` (test id `users-badge-inactive`),
  `protected`, the two of a waiting account below, and `users-badge-pending-email-change`;
- the email and `settings.usersTab.createdOn`.

**The avatar.** A [`UserAvatar`](../../core-ui/file-upload.md#useravatar) right after the chevron, given
`account.avatar_url ?? null`, its root `users-row-avatar` with `data-avatar="image"` or `"initial"`.

- An image uploaded to the app is asked for as its 48×48 preview; an address elsewhere is used as it is.
- An account without one, `avatar_url` null or absent, shows the username's initial in a neutral circle.

**The panel.**

- The own row (`isSelf`) has no action: `users-self-hint`, with a link to `/settings/profile`
  (`settingsTabHref('profile')`).
- The buttons: `users-action-deactivate` for an active account or `users-action-reactivate` for an inactive one,
  `users-action-cancel-setup` in its place for an account with `pending_setup`.
- Then `users-action-demote` for an administrator or `users-action-promote` for a regular account; then
  `users-action-reset-link`, `users-action-sign-out`, `users-action-restart-guides` and `users-action-delete`.

### ⏳ An account waiting for its setup {: #userrow-pending-setup }

`pending_setup` marks the [initial administrator](../../../../architecture/access_control/initial_admin.md#initial-admin) whose
setup link was never used, nor the account set up another way.

- The badge `users-badge-pending-setup` (`settings.usersTab.badges.pendingSetup`, *Waiting for setup*, in the tab's
  neutral style) stands in place of `inactive`.
- No `users-action-reactivate`, and so no `limit` reason on a full instance. The backend refuses its reactivation
  anyway, with `409` `PENDING_SETUP` ([Account Errors](account-deletion.md#account-errors)).
- Under the buttons, `users-pending-setup-hint` (`settings.usersTab.pendingSetupHint`): the account activates through
  its setup link, and a lost link is replaced with `dev.py user setup-link` or by the hosting provider.
- `users-action-cancel-setup` (`settings.usersTab.actions.cancelSetup`, *Cancel setup link*, the `Link2Off` icon, the
  style of the row's other actions) stands where **Reactivate** would. It hands the account to
  `onAction('cancel-setup', account)`: the tab confirms, then [cancels](#cancel-setup).
- On a protected account it is turned off with the reason `protected` (`cancelReason`), shown under the buttons as for
  **Deactivate**: the backend refuses the cancellation with `409` `ACCOUNT_PROTECTED`.
- `users-action-demote` is turned off with the reason `pending-setup` (`settings.usersTab.reasons.pendingSetup`): the
  account keeps its role until its setup, and the backend refuses its demotion with `409` `PENDING_SETUP` too.
- `users-action-delete` stays enabled, without the `demote-first` reason: the backend deletes the waiting administrator
  directly ([Deleting an Account](../../../../architecture/access_control/account_deletion.md#admin-account-deletion)).

Its other buttons are those of any inactive account.

### ✉️ A change of address waiting {: #userrow-pending-email-change }

`users-badge-pending-email-change` (`settings.usersTab.badges.pendingEmailChange`, an info badge with a clock icon)
shows when `account.pending_email_change === true`, a field of `AdminAccount` (`users/types.ts`). It is a sign beside
the account's state, so it never replaces another badge.

### 📧 An account waiting for its email verification {: #userrow-pending-verification }

The row derives
`pendingVerification = account.pending_verification === true && !account.is_active && !pendingSetup`. An active account
that arrives with the flag is drawn as any active account, and the setup's wait wins over it. Then:

- the badge `users-badge-pending-verification` (`settings.usersTab.badges.pendingVerification`, *Waiting for
  verification*, in the tab's neutral style) is drawn in place of `inactive`, whose `users-badge-inactive` is absent;
- beside the toggle, outside it, an information icon, `users-pending-verification-info`: a `Tooltip` named «About …»
  whose text is `settings.usersTab.pendingVerificationHint`, opened by hover, focus, click and tap. The panel does not
  repeat it;
- `holds_place` takes no part in it: the badge is the same for a live link and for one that has expired. An older
  server that sends no flag leaves the row with **Deactivated**;
- the buttons are those of any inactive account, `users-action-reactivate` included: the badge changes what the row
  says, not what it offers.

On a full instance **Reactivate** is turned off with the `limit` reason unless `holds_place`. So a waiting account whose
link has expired reads **Waiting for verification** with a **Reactivate** turned off.

### 🚪 An account without a way in {: #userrow-door }

On an instance with a [sign-in provider](../../../../architecture/security/sign-in-provider.md), `accountDoor()`
(`users/accountDoor.ts`) picks the words for each account. The server decides whether it has a way in (`has_way_in`).

- An active account without one, neither a password it may use nor a link, carries `data-no-way-in="true"` and the amber badge
  `users-badge-no-way-in`.
- `users-last-sso` is the last sign-in through the provider, when there was one.
- `users-door`, in the panel, says why and what to do (`data-tone`, `warning` or `plain`). On a protected account it
  gives no advice, or, without a way in, names the host as the only one who can help.
- The reset link is then a way back in, and `ResetLinkDialog` says what it does (`users-reset-purpose`, with
  `data-purpose`): `choose`, `closed` or `stranded`. A plain reset draws none. The toast follows the purpose too:
  `toasts.resetLinkCreated` for a reset, `toasts.backLinkCreated` for a way back in.

An account that waits for its setup or its verification, or a deactivated one, shows only that state.

### 🚫 Buttons turned off {: #userrow-reasons }

A button the backend would certainly refuse is turned off (`aria-disabled`), with `data-disabled-reason`; the first
condition that holds gives the reason:

| Button | `data-disabled-reason` |
|---|---|
| `users-action-deactivate` | `protected` when `account.protected`; `last-admin` when the account is an administrator and `isOnlyActiveAdmin` |
| `users-action-reactivate` | `limit` when `full`, unless `account.holds_place`: an account waiting for its email verification with a live link already holds its place ([Email Verification](../../../../backend/email/verification.md#verification)). `pending_verification` changes nothing here, so once the link has expired the reason comes back. Never drawn for an account with `pending_setup` |
| `users-action-cancel-setup` | `protected` when `account.protected`: the backend refuses the cancellation of a protected account (`409` `ACCOUNT_PROTECTED`). Drawn only for an account with `pending_setup` |
| `users-action-demote` | `protected` when `account.protected`; `pending-setup` when the account has `pending_setup`; `last-admin` when the account is active and `isOnlyActiveAdmin` |
| `users-action-delete` | `protected` when `account.protected`; `demote-first` when the account is an administrator, active or not, unless it has `pending_setup` |
| `users-action-reset-link`, `users-action-sign-out` | `protected` when `account.protected`: nobody else resets the password of a protected account or signs it out, and the server answers `409` |

- Promote and restart the guides are never turned off.
- Under the buttons, one line per distinct reason (`settings.usersTab.reasons.*`).
- The backend stays the authority: `last-admin` never shows in a live session, as whoever reads the tab is an active
  administrator and their own row has no actions. The `409` `LAST_ADMIN` of the server covers what the row cannot see.

---

## 🔗 AccountLinksTable {: #account-links-table }

`lib/features/settings/users/AccountLinksTable.svelte`. Props: `links` (`AccountLink[]`, the `GET /users/account-links`
items, `users/types.ts`), `variant` (`open` or `closed`), `testId`, `isLoading?`, `onRevoke?(link)`.

- A [`DataTable`](../../core-ui/data-table/index.md) with its own `ColumnVisibilityToggle`: sorting, Excel-style column
  filters, column visibility, widths and order kept per table (`storageKey` `settings.users.accountLinks.<variant>`),
  pagination by 10; no selection.
- The root carries `testId` and `data-count`; each row `data-row-id` (the link's id).

| Column | Cell | Filter |
|---|---|---|
| Type | `AccountLinkTypeBadge`: a neutral pill, one lucide icon per purpose (`account-link-type`, `data-purpose`), `settings.usersTab.links.purpose.<purpose>` | enum of the five purposes |
| For | the account's username (`→ new address` for an `email_change`), else the address, else `settings.usersTab.links.anyone`; the Admin badge (`account-link-admin`) for an invitation that grants it | text |
| Created by | `created_by_username`, `—` without one | text |
| Created, Expires | date and time | date range |
| State | `AccountLinkStateCell` (`account-link-state`, `data-state`): the state pill on the state roles (open `info`, used `success`, expired `warning`, revoked neutral), then, closed, its date (`account-link-state-detail`) and, used, `settings.usersTab.links.usedBy` | enum of the variant's states |

The five purposes are `invite`, `password_reset`, `email_verification`, `admin_setup` and `email_change`.

The open table's row menu has **Revoke** (`account-link-revoke`) on the rows whose `revocable` the backend set; the tab
confirms it. The tables decide nothing: the state and `revocable` are the backend's.
