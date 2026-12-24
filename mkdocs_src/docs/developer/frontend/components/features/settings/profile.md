# 👤 Profile Tab

`lib/features/settings/tabs/ProfileTab.svelte`: the signed-in user's own account — avatar, username, email, password,
and the deletion of the account. Every field is behind an edit-mode toggle that prevents accidental changes.

---

## 👤 ProfileTab {: #profiletab }

- **Avatar**: editable via `ImagePickerWrapper` → `AssetPickerModal` → crop.
- **Username** and **Email**: editable once the edit lock is open, each with its own save and undo
  (`PUT /api/v1/auth/profile`).
- **Password change**: opens [`PasswordChangeModal`](#password-change-modal).
- **SSO account**: the link to the sign-in provider, where the instance has one
  ([The ways into the account](#profile-access)).
- **Your data**: [`PersonalDataExport`](#personal-data-export), the download of the user's own data.
- **Delete account**: `delete-account-button` opens the
  [`AccountDeletionDialog`](account-deletion.md#accountdeletiondialog) in `self` mode, with
  `testIdPrefix="profile-delete"`. Once the account is deleted, the tab calls `auth.logout()` and goes to `/`.

### 🚪 The ways into the account {: #profile-access }

On an instance with a [sign-in provider](../../../../architecture/security/sign-in-provider.md#provider-link), what the tab
offers follows `GET /api/v1/auth/oidc/link`. The server decides (`can_unlink`, `can_sync`, `password_allowed`);
`lib/features/settings/ssoAccount.ts` only picks the rows and their words. Until the server answers, or when it cannot,
the tab is the one without a provider.

`SsoAccountRow` (`sso-account`) says it in `data-state`:

| `data-state` | The account | The button |
|---|---|---|
| `linked` | linked, with the day and the last sign-in through the provider | **Unlink**, off when it is the only way in: `sso-account-off` says why |
| `unlinked` | not linked, and its password signs in | **Link SSO account** |
| `last-call` | not linked, and its password no longer signs in: in only until this session ends, in amber | **Link SSO account** |
| `stranded` | no link and no password, in amber | off: only an administrator's link helps |

- **Linking** opens `LinkSsoModal`: the current password, then `POST /auth/oidc/link`, and the browser leaves for the
  provider. A refusal stays in the dialog (`link-sso-error`, its code in `data-code`).
- **The password row** goes away where the password opens nothing; an account without one reads `profile-no-password`.
- **The email of an account without a password** follows the provider: the field is off, and `profile-email-sync` begins
  the round of `POST /auth/oidc/sync`. The owner of a managed instance is the exception (`can_sync` false on a linked
  account without a password): the field is off and `profile-email-host` says that the host changes the address. In the
  `stranded` state it is off too, and `profile-email-locked` says why.
- **The end of a round** comes in the address, `auth_done` or `auth_error`. The tab takes it off the address before
  anything else, since the next round comes back to this page too. A success notifies `settings.profile.sso.done`
  (`{done}`) with a toast, an error is `profile-sso-notice`, with its `data-code`.

### 🔑 The email's password {: #email-password }

The server side: [Changing the Email](../../../../architecture/security/sessions.md#email-change).

- While the tab is unlocked and the email is another address than the stored one, a password input appears under the
  email's hint: `profile-email-password`, `autocomplete="current-password"`, placeholder `settings.currentPassword`.
- It is described by `profile-email-password-hint` (`settings.emailPasswordHint`).
- Both email Saves and `profile-save-all` stay disabled while it is empty; the username's Saves do not wait for it.
- The email's request is `{email, current_password}`; the username's never carries the password.
- The password is emptied whenever the email is back to the stored address, after a save included.

**Only the capitals changed.** «Another address» is decided by `sameEmail()` of `lib/features/auth/emailCase.ts`,
which folds A–Z only, like the server's index on `lower(email)` (`user_service.email_fold`).

- The stored address in other A–Z capitals is still a modification: the row stays marked, the Saves are on, the new
  form is saved.
- But no password input appears, and the request is `{email}` alone, without a `current_password` key (the server
  refuses an empty one).
- Letters outside A–Z compare as written: `émile@…` → `Émile@…` asks for the password.

### ⏳ A change of address that waits for its link {: #pending-email-change }

`PUT /api/v1/auth/profile` can answer `email_change: 'pending'` for an email save. Nothing is saved then, and it is no
failure either:

- the row goes back to the account's address;
- `settings.profile.email.pending` is notified with an info toast (`settings.emailPending.sent`);
- the tab draws `PendingEmailChangeBox` (`features/settings/PendingEmailChangeBox.svelte`, `profile-email-pending`,
  with `data-expires-at`) from the account's `pending_email_change`, read only when it is an object with both the
  address and `expires_at`.

The box shows:

- the waiting address in full (`profile-email-pending-address`) and the expiry (`profile-email-pending-expires`);
- **Send again** (`profile-email-pending-resend`: `resend_pending_email_change_api_v1_auth_profile_email_change_resend_post`,
  event `settings.profile.email.resent`);
- **Cancel the request** (`profile-email-pending-cancel`:
  `cancel_pending_email_change_api_v1_auth_profile_email_change_delete`, event `settings.profile.email.cancelled`).

Both buttons wait while a request of the tab runs, and the account is read again after each (`auth.checkAuth()`).

A refusal `ACCOUNT_PROTECTED` on an email save opens `ProtectedEmailModal` and notifies
`settings.profile.save.refused`: the paying administrator of a managed instance cannot change the address, the host
does.

### ⛔ Refusals {: #profile-refusals }

The tab words the refusals of `PASSWORD_REFUSALS` itself and publishes their code on `profile-error` as
`data-error-code`:

| Code | Key |
|---|---|
| `CURRENT_PASSWORD_REQUIRED` | `settings.currentPasswordRequired` |
| `CURRENT_PASSWORD_INVALID` | `settings.currentPasswordIncorrect` |
| `TOO_MANY_ATTEMPTS`, the `429` of the [failed sign-in limit](../../../../architecture/security/passwords.md#login-limit) | `settings.tooManyPasswordAttempts`, *Too many wrong passwords: wait a few minutes and try again.* |
| `USERNAME_INVALID` | `auth.validation.usernameNoAt`, the key of the [registration card](../auth/sign-in-cards.md#registercard)'s own check: a new username holding `@` ([Which Account an Identifier Names](../../../../architecture/security/sign-in.md#sign-in-identifier)) |
| `ACCOUNT_PROTECTED` | `settings.protectedEmail.message` |
| `EMAIL_RATE_LIMITED`, `EMAIL_DELIVERY_FAILED`, `EMAIL_UNAVAILABLE`, `EMAIL_LINKS_UNAVAILABLE` | `settings.emailPending.*` |
| `EMAIL_TAKEN` | `auth.validation.emailTaken` |

- On an email save refused with one of these codes, the typed email stays. The password is emptied, but kept after the
  codes of `KEEPS_PASSWORD` (`TOO_MANY_ATTEMPTS` and the four email codes): it may be right, and waiting is all there
  is to do.
- `ACCOUNT_PROTECTED` opens the modal instead of the banner, and puts back the stored address, emptying the password.
  `CURRENT_PASSWORD_REQUIRED` also makes the tab ask for the password.
- `USERNAME_INVALID` is never shown as the server's sentence nor as `settings.updateFailed`. A refused username always
  goes back to the stored value.
- Any other refusal shows the server's `detail` when it is a sentence (*Email already registered*), and
  `settings.updateFailed` for any other `detail` (another code, a `422` list). The field goes back to the stored value.
- The banner clears after 5 seconds.

---

## 📦 PersonalDataExport {: #personal-data-export }

`features/settings/PersonalDataExport.svelte`: the row «Your data», above the account's deletion. It takes no props and
asks the server nothing until `personal-data-export-button` is pressed. Then:

1. it reads `GET /api/v1/my-data/export/status`;
2. available, the browser follows a plain link to `GET /api/v1/my-data/export` (`download`, without a name: the server
   gives it), so the ZIP goes to the disk while the server makes it, never through the page's memory; event
   `settings.profile.data.started`;
3. refused, `personal-data-export-refused` says why (`running` or `recent`) with the wait in `data-minutes`; event
   `settings.profile.data.refused`.

A status that cannot be read is an error toast, `settings.profile.data.failed`.

**The server side**, `backend/app/services/my_data/`:

- `export.py` builds the ZIP as it is sent, without a temporary file: the README goes out before any read, then one
  entry at a time, off the event loop, and a wait longer than five seconds sends a few bytes to keep the proxies on the
  line. An error breaks the connection, so the ZIP never opens as if it were whole.
- `transactions_csv.py` writes the columns the generic CSV plugin reads; `series_export.py` gives the rows of prices,
  events and rates, the same the single exports use.
- `limits.py` allows one download at a time per user and one every five minutes after a success. The count is kept per
  process.

---

## 🔐 PasswordChangeModal {: #password-change-modal }

`features/settings/PasswordChangeModal.svelte`: the current password, the new one with `PasswordStrength` under it,
and the confirmation.

- The modal binds `PasswordStrength`'s `valid` (`bind:valid={passwordMeetsRules}`) and keeps no copy of the
  [password rules](../../../../architecture/security/passwords.md#password-rules).
- `password-change-submit` stays disabled until the three fields are filled, the rules hold and the confirmation
  matches.

How it words a refusal:

| Refusal | Shown |
|---|---|
| Status `429` whose `detail` is `{error_code: "TOO_MANY_ATTEMPTS", …}`, the [failed sign-in limit](../../../../architecture/security/passwords.md#login-limit) | `settings.tooManyPasswordAttempts`; the three fields keep what was typed |
| `detail` `{error_code: "PASSWORD_TOO_WEAK", …}` | `auth.validation.passwordTooWeak` |
| `detail` `{error_code: "PASSWORD_LOGIN_CLOSED", …}`: the rule on passwords changed while the page was open | `auth.oidc.passwordClosed.*` |
| Plain-string `detail` of a wrong current password (*incorrect*) | `settings.currentPasswordIncorrect` |
| Plain-string `detail` of a new password equal to it (*different*) | `settings.passwordMustBeDifferent` |
| Anything else | The message `trySave` extracts, `settings.passwordChangeFailed` when it finds none |

A `429` with another code, with a sentence or with a proxy's page, and `TOO_MANY_ATTEMPTS` on another status, go on to
the rows below the first. An object `detail` is never lower-cased as a string.

---

## 🧪 Tests {: #profile-tests }

| File | Action | What it covers |
|---|---|---|
| `tabs/ProfileTab.test.ts` | `./dev.py test front-utility component-unit` | The email's password; the limit's `TOO_MANY_ATTEMPTS` through the row's Save and through `profile-save-all` |
| `ssoAccount.test.ts` | `./dev.py test front-utility core-unit` | Which rows and words each state of the link gives |
| `tabs/ProfileTab.sso.test.ts` | `./dev.py test front-utility component-unit` | Linking, unlinking, the email that follows the provider, the end of a round |
| `frontend/e2e/settings/sso-account.spec.ts` | `./dev.py test front-utility sso-account` | Profile, Users and Global Settings with a provider, on a phone |
| `PasswordChangeModal.test.ts` | `./dev.py test front-utility component-unit` | What enables Save, what reaches the server, the refusals, the rules taken from `PasswordStrength`, the limit's `429` |
| `frontend/e2e/settings.spec.ts` | `./dev.py test front-utility settings` | The describe «changing the email asks for the current password» |
| `frontend/e2e/settings/profile-email-change.spec.ts` | `./dev.py test front-utility profile-email-change` | A change of address that waits for its link, every route simulated |

- `ProfileTab.test.ts`, for `TOO_MANY_ATTEMPTS`: the key and its code on the banner, the new email and the typed
  password kept, and three other `429`s worded as any other refusal.
- `PasswordChangeModal.test.ts`, the refusals with `PASSWORD_TOO_WEAK` among them; for the limit's `429`: the key,
  never the server's sentence, the fields kept and usable, no success and no toast.
- The e2e describe runs on the test server's real backend, with a throwaway account and a second browser context
  signed in before the change, and signed out by it.
