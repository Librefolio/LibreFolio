# 🔑 Sign-in Cards

The three cards of the login page (`routes/+page.svelte`): sign in, register, and **Forgot Password?**. The page
swaps them on the cards' events. All three live in `lib/features/auth/`.

---

## 🔑 LoginCard {: #logincard }

Signs a user in with a username or email and a password.

- **Fields**: Username or Email, trimmed before the login call; Password through `PasswordInput`, with its visibility
  toggle.
- **State**: `$lib/stores/app/auth` (`auth.login()`, `authError`, `isAuthLoading`).
- **Events**: `gotoRegister` and `gotoForgot` switch the page to the other cards.
- **Password managers**: see the [password-manager contract](passwords.md#password-manager-contract).

**Props**

| Prop | Default | Role |
|---|---|---|
| `redirectTo` | `/dashboard` | Where a successful login goes |
| `successMessage` | `''` | Drawn in `login-success`: a registration's confirmation, or the message a [link page](link-pages.md#link-pages) left with `setAuthFlash()`, read once by the login page with `takeAuthFlash()` |
| `successTone` | `success` | `warning` draws the message as a notice: an account created whose activation email was held. The login page reads it with `takeAuthFlashTone()`, or from `RegisterCard`'s `gotoLogin` event |
| `onAuthenticated(requestedPath)` | none | Replaces the plain `goto(redirectTo)` after a login; the login page uses it for the [onboarding gate](after-login.md#post-login-onboarding-gate) |

**Login errors.** `authError` holds `{key}` and nothing else (`AuthError` in `$lib/types/user.ts`): a catalogue key
that the store's `loginErrorKey(status, body)` picks from the HTTP status of the failure.

| Failure | Key |
|---|---|
| 401, whatever the body | `auth.invalidCredentials`: one message, so the form never reveals whether an account exists |
| 403 carrying `ACCOUNT_DISABLED` (only the right password of a disabled account gets it) | `auth.accountDisabled` |
| 403 carrying `EMAIL_NOT_VERIFIED` (only the right password of an account waiting for its verification) | `email.verification.loginRequired`; `LoginCard` shows [`VerificationNotice`](../../../../backend/email/verification-frontend.md#verification-frontend) instead of the `login-error` line, passing the form's `username` and `password` |
| 422 | `auth.invalidInput` |
| 429 | `auth.tooManyAttempts`: the backend's [failed sign-in limit](../../../../architecture/security/passwords.md#login-limit) (`TOO_MANY_ATTEMPTS`, with `Retry-After`), or a throttling proxy |
| No response (network error, timeout), 502, 503 or 504 | `auth.loginServerUnreachable` |
| Any other 5xx | `auth.loginServerError` |
| Any other status (a 403 without a known code included), a failure that is not an axios error | `auth.loginFailed` |

`LoginCard` always draws `$_(key)`, so the message follows a language change. The transport's own English text
(axios's *Network Error*, *Request failed with status code 500*) never reaches the user.

**The register link** (`goto-register`, **Register here**) shows while
`instanceConfig.config.accounts.registration_mode === 'open'` or `instanceConfig.config.accounts.first_account_open === true`:
an instance with no account yet lets its first account (the administrator) register in any mode. Both come from
`GET /api/v1/system/instance`, `LIBREFOLIO_REGISTRATION` included ([Instance configuration](../../../state/app-state/instance-config.md#instance-config)).

- `LoginCard` calls `instanceConfig.load()` on mount, not forced, so it shares the page's request. It never loads the
  global settings, which need a session.
- The link waits for `instanceConfig.loaded` or `instanceConfig.failed` (the card's `data-instance` says `ready`):
  `DEFAULT_INSTANCE_CONFIG` says `open` and would flash the link on an invitation-only instance. After a failed
  request that default stands and the link shows.
- After an answer, the link goes without a remount as soon as the mode is `invite` or `disabled` and
  `first_account_open` is false or absent.

```svelte
<script>
  import LoginCard from '$lib/features/auth/LoginCard.svelte';
</script>

<LoginCard
  redirectTo="/dashboard"
  on:gotoRegister={() => showRegister = true}
  on:gotoForgot={() => showForgot = true}
/>
```

---

## 📝 RegisterCard {: #registercard }

Registers a new user, with client-side validation and the integrated `PasswordStrength` meter.

<div class="screenshot-container" style="margin: 1rem 0 2rem 0; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,0.1); max-width: 600px;">
    <img class="gallery-img" data-category="auth" data-name="03-register-filled" alt="Registration with Password Strength" style="width: 100%; display: block;">
</div>

**Validation**, on blur of each field and all together on submit:

- **Username**: at least 3 characters after trimming, and no `@` (`auth.validation.usernameNoAt`). The sign-in reads
  a name with `@` as an email address, so the server refuses it too
  ([Which Account an Identifier Names](../../../../architecture/security/sign-in.md#sign-in-identifier)). Spaces, accents,
  `.`, `_`, `-` and `+` go out as typed.
- **Email**: the format.
- **Password**: the [password rules](passwords.md#passwordstrength), read from `PasswordStrength`'s `valid`
  (`bind:valid={passwordRulesMet}`): the card keeps no copy of them.
- **Confirm Password**: the match.

**Invitation mode.** Three props, all given by the [`/invite` page](link-pages.md#link-pages):

- `inviteToken` (`null` by default): with it, the body of `POST /api/v1/auth/register` carries `invite_token`;
  without it, the body is the three fields.
- `initialEmail` (`''`): the address the administrator wrote on the invitation. It fills the email field once; the
  field stays editable, as the server never binds an invitation to its address.
- `grantsAdmin` (`false`): the invitation creates an administrator.

With a token the form shows `register-invite-notice` (`auth.invite.notice`, info) above the fields and, when
`grantsAdmin`, `register-invite-admin-notice` (`auth.invite.adminNotice`, warning).

**Success.** Registration does not sign in: the card dispatches `gotoLogin` with the message the login view shows
above the form.

- `auth.accountCreated` when the answer does not say `verification_required`.
- `email.verification.registered` when it does (an answer without `verification_email` included).
- `email.verification.registeredHeld`, with `tone: 'warning'`, when `verification_email` is `"held"`; the message
  carries the minutes until a new email fits (`verification_retry_after_seconds`).

**Errors.** `describeRegistrationError()` turns a failure into a translated message: see
[Registration errors](#registration-errors).

```svelte
<script>
  import RegisterCard from '$lib/features/auth/RegisterCard.svelte';
</script>

<RegisterCard
  on:gotoLogin={(e) => {
     showLogin = true;
     successMessage = e.detail.message;
  }}
/>

<!-- Invitation mode, as the /invite page uses it -->
<RegisterCard
  inviteToken={token}
  initialEmail={invitation.email ?? ''}
  grantsAdmin={invitation.grants_admin ?? false}
  on:gotoLogin={handleGotoLogin}
/>
```

### ❗ Registration errors {: #registration-errors }

`describeRegistrationError(error)` (`registrationErrors.ts`) reads the `detail` of the failed
`POST /api/v1/auth/register` and returns a catalogue key (`{key}`), or the server's own words (`{raw}`) when nothing
better is known. `RegisterCard` draws `$_(key)` or the raw text.

The status comes first: a `401`, whatever its body, or a `423` whose `detail.code` is `instance_blocked`
(`isInstanceBlockedError()`), is the [instance block](../../../../architecture/security/instance-block.md#instance-block) — the `401`
for a browser without a session, the `423` for one with a session. It gives `auth.instanceBlocked` (*This instance is
blocked by its hosting provider: try again once it is unblocked.*), never the server's *Not authenticated*. A `423`
with another code reads its `detail` as below.

| `detail` | Message |
|---|---|
| `{error_code: "REGISTRATION_DISABLED"}` | `auth.registrationDisabled` |
| `{error_code: "INVITE_REQUIRED"}` | `auth.registrationInviteOnly` |
| `{error_code: "INVITE_INVALID"}` | `auth.link.unknown` |
| `{error_code: "USER_LIMIT_REACHED"}` | `auth.userLimitReached`: the server is full, with no count, as the caller is not signed in |
| `{error_code: "PASSWORD_TOO_WEAK"}` | `auth.validation.passwordTooWeak`: the password misses a [rule of the server](../../../../architecture/security/passwords.md#password-rules); the checklist under the field says which |
| `{error_code: "EMAIL_VERIFICATION_UNAVAILABLE"}` | `email.verification.signUpUnavailable`: verification is required and no email with a link can go out now |
| `{error_code: "USERNAME_INVALID"}` | `auth.validation.usernameNoAt`: the key of the card's own check, so client and server say the same words |
| Any other object | `auth.registrationFailed` |
| A Pydantic error list | Its first error: on `email`, `auth.validation.invalidEmailDomain` for a special-use or reserved domain, `auth.validation.invalidEmail` otherwise; on `username`, `auth.validation.usernameMinLength`; on `password`, `auth.validation.passwordTooWeak`; anything else, `auth.registrationFailed` |
| A string that mentions `username` (case-folded) | `auth.validation.usernameTaken` |
| A string that mentions `email` | `auth.validation.emailTaken`: *Email already registered*, for an address another account has or that is another account's username |
| Any other string | The string itself |
| No `detail` | `auth.registrationFailed` |

---

## 🗝️ ForgotPasswordCard {: #forgotpasswordcard }

The **Forgot Password?** card, `lib/features/auth/ForgotPasswordCard.svelte` (`forgot-modal`). It calls
`instanceConfig.load()` on mount, sharing the sign-in page's request. The default configuration has no `email` and says
`selfhosted`, and a managed instance must never show the server commands, so before any answer:

- **While the request is pending** (`instanceConfig.loaded` and `instanceConfig.failed` both false), the card shows
  **Back to Login** alone.
- **If it failed before any answer** (`failed` true, `loaded` false), the card shows `forgot-ask-admin`, the advice
  that holds in both profiles, then **Back to Login**: no server command, no warning, no email form. The next `load()`
  that gets an answer brings that answer's branch.
- **A request that fails after an answer** changes nothing: the store keeps that answer, `loaded` stays true, and the
  card keeps its branch.

Once the server has answered:

| `profile` | `email.links` of `GET /system/instance` true | `email.links` false |
|---|---|---|
| `selfhosted` | The [«forgot password» form](../../../../backend/email/frontend.md#forgot-form), `ForgotPasswordEmailForm`, alone | The warning `auth.emailRecoveryNotAvailable` (`forgot-email-unavailable`), then the server commands under the `auth.serverTerminalInstructions` title |
| `managed` | The same form, then `forgot-ask-admin` | `forgot-ask-admin` alone: no warning, no command |

- **The server commands** (`forgot-reset-commands`): `user reset` for Docker — run through `gosu` as the server's
  user, never as root — and for a host installation, then `auth.contactAdministrator`. Written once, as a snippet.
- **`forgot-ask-admin`** says `auth.askAdminToResetPassword`, *Ask your administrator for a password-reset link: they
  can create one for your account.* A managed instance's users have no terminal; the administrator creates the link
  in the [Users tab](../settings/users.md#userstab).
- **Back to Login** (`forgot-back-to-login`) dispatches `gotoLogin`.

Tests, with `./dev.py test front-utility component-unit`:

- `ForgotPasswordCard.managed.test.ts`: FPM-01…07 both profiles, with and without `email.links`, before and after the
  answer; FPM-08…10 a request failed before any answer, then an answer saying `managed` or `selfhosted`; FPM-11 a
  request failed after a self-hosted answer; FPM-12 the Docker command through `gosu`; CAT-01…02 the
  `forgot-ask-admin` key, a sentence in the four catalogues naming no command.
- `ForgotPasswordCard.email.test.ts` (FCE): the form with `email.links` and no command, the shared request.
