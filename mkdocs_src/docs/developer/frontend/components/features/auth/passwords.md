# 🔒 Password Fields

How the credential forms talk to password managers, and the two password components they share, `PasswordStrength`
and `PasswordInput` (`lib/components/ui/input/`, also listed with the
[UI Base atoms](../../core-ui/atoms.md#passwordinput)).

---

## 🔐 Password-manager contract {: #password-manager-contract }

Browsers' password managers decide which saved account goes into which field from each field's `autocomplete` token,
together with its `name`, its `id` and its label. The credential forms follow one contract, so that the browser offers
saved credentials on the username field and offers to save or update the password:

| Form | Field | `id` | `name` | `autocomplete` |
|---|---|---|---|---|
| `LoginCard` | Username or email | `login-username` | `username` | `username` |
| | Password | `login-password` | `password` | `current-password` |
| `RegisterCard` | Username | `register-username` | `username` | `username` |
| | Email | `register-email` | `email` | `email` |
| | Password | `register-password` | `new-password` | `new-password` |
| | Confirm password | `register-confirm-password` | `confirm-password` | `new-password` |
| `PasswordChangeModal` | Hidden username | — | `username` | `username` |
| | Current password | `currentPassword` | `current-password` | `current-password` |
| | New password | `newPassword` | `new-password` | `new-password` |
| | Confirm new password | `confirmPassword` | `confirm-password` | `new-password` |
| `ProfileTab` (email change) | Current password | `profile-current-password` | `current-password` | `current-password` |
| `ResetPasswordCard` | Hidden username, when the server named the account | — | `username` | `username` |
| | New password | `reset-password-new` | `new-password` | `new-password` |
| | Confirm new password | `reset-password-confirm` | `confirm-password` | `new-password` |
| `SetupCard` | Hidden username, when the server named the account | — | `username` | `username` |
| | New password | `setup-new` | `new-password` | `new-password` |
| | Confirm new password | `setup-confirm` | `confirm-password` | `new-password` |

- **Labels.** Every visible field has a `<label for>` reading the same translation key as its placeholder — visually
  hidden in the cards, visible in the modal — which gives screen readers a name that does not vanish with the first
  keystroke.
- **Visible username fields** set `autocapitalize="none"` and `spellcheck="false"`.
- **The hidden username.** `PasswordChangeModal`, `ResetPasswordCard` and `SetupCard` carry
  `<input type="text" name="username" autocomplete="username" hidden readonly>` in the form of the new passwords: the
  signed-in username in the modal, the account the link resets or sets up in the cards (only when the server named
  one). The password manager then knows which saved account the new password belongs to.
- **Why `type="text"`**, not `type="hidden"`: a password manager reads text-like inputs. `hidden` keeps it off screen
  and out of the tab order, `readonly` out of the user's hands.
- **No empty `id`**: `PasswordInput` omits `id` and `name` when they are not given.
- **Test ids** stay as they are: E2E logins go through them.

`LoginCard.test.ts`, `RegisterCard.test.ts`, `PasswordChangeModal.test.ts`, `ResetPasswordCard.test.ts` and
`SetupCard.test.ts` pin the attributes; for the reset and setup cards, the hidden username field (or its absence
without an account) and the `type` and `autocomplete` of their two password fields. The autofill itself belongs to
the browser and is checked by hand.

---

## 🔒 PasswordStrength {: #passwordstrength }

A strength meter using `zxcvbn-ts`, with the checklist of the
[password rules](../../../../architecture/security/passwords.md#password-rules)
(`lib/components/ui/input/PasswordStrength.svelte`, Svelte 5 runes). Nothing is drawn while the password is empty;
otherwise the meter is `password-strength-meter`.

| Prop | Default | Role |
|---|---|---|
| `password` | `''` | The password to judge |
| `showRules` | `true` | Draws the rules checklist |
| `valid` | `false` | `$bindable`: true while every rule drawn holds, each checked by `ruleMet()` |
| `rules` | `null` | Rules for another password than an account's (below) |

- **Score**: 0 (Very Weak) to 4 (Very Strong), published in `data-strength` on `password-strength-bar`.
- **Bar**: five segments, filled up to the score in one of three colours: danger for 0 and 1, warning for 2, success
  for 3 and 4. The label says the level in words; the colours only repeat it.
- **Checklist** (`password-requirements`): one line per rule, `password-rule-<key>`, with `data-passed` and a check or
  a cross. The `<key>` comes from `RULE_UI_KEYS` ([`passwordRules.ts`](modules.md#auth-modules)) and names the test id
  and the label, `auth.passwordStrength.rules.<key>`; the length's label is an ICU message that receives the rule's
  `{value}`.
- **Which rules.** The server's, `instanceConfig.config.accounts.password_rules`
  ([Instance configuration](../../../state/app-state/instance-config.md#instance-config)), in its order. While the configuration
  carries none — before the answer, or an empty list — `DEFAULT_PASSWORD_RULES`. A code the app does not know is
  neither drawn nor checked: the server decides it.
- **`rules`**: the rules a server published for another password, such as a secure backup's
  (`GET /backup/instance/options`: the accounts' rules with a longer minimum, see
  [Password Rules](../../../../architecture/security/passwords.md#password-rules)). A list, even an empty one, replaces the
  instance's for the checklist and for `valid`; an empty list means no rule. `null` or absent: the instance's rules.
  `BackupDownloadCard` (`lib/features/backup/`) passes them.
- **`valid`**: a form that needs a valid password binds to it (`bind:valid`) instead of keeping its own copy of the
  rules. `RegisterCard`, [`ResetPasswordCard`](link-cards.md#resetpasswordcard),
  [`SetupCard`](link-cards.md#setupcard) and `PasswordChangeModal` all do.

Tests: `PasswordStrength.test.ts` (`./dev.py test front-utility component-unit`): the checklist from the defaults and
from the server's list, unknown codes, an answer that lands under a mounted meter, the Unicode classes, the length
passed to the label, and the rules given through `rules`.

```svelte
<script>
  import PasswordStrength from '$lib/components/ui/input/PasswordStrength.svelte';
  let password = '';
  let rulesMet = false;
</script>

<input type="password" bind:value={password} />
<PasswordStrength {password} showRules={true} bind:valid={rulesMet} />
```

---

## 🔑 PasswordInput {: #passwordinput }

A reusable input for passwords and other secrets.

| Prop | Default | Role |
|---|---|---|
| `value` | `''` | Bindable |
| `autocomplete` | `current-password` | Or `new-password`, `off`, `on` |
| `id`, `name` | `''` | Omitted from the input when empty |
| `testId`, `placeholder`, `disabled` | — | As named |
| `maxlength` | — | The most characters the field takes; no limit when not given |
| `hasError` | `false` | The error border and ring |
| `icon` | `null` | A component drawn inside the field on the left, decorative (`aria-hidden`, test id `<testId>-icon`) |
| `neverSaved` | `false` | A secret that is not an account's password (below) |

- **Visibility toggle**: the eye is a standard `Button` named after what a press does, `auth.showPassword` while the
  field is masked and `auth.hidePassword` while it shows the text. It is in the tab order and carries no
  `aria-pressed`: a toggle whose name changes must not also report a pressed state (WAI-ARIA APG, Button pattern), or a
  screen reader announces both.
- **Icon**: the four cards — login, registration, password reset, setup — pass `Lock` from `lucide-svelte`;
  `PasswordChangeModal` passes none.
- **`neverSaved`**: an API key, a token, a backup's password. The field is a text input drawn masked by CSS
  (`data-masked`), with `autocomplete="off"` and the password managers' ignore attributes, so nothing offers to save
  it; the eye still shows it. `passwordFields.gate.test.ts` fails on a secret field without it, or on a real password
  field outside the account forms.
- **Events**: forwards `input`, `blur` and `keydown`.

```svelte
<script>
  import PasswordInput from '$lib/components/ui/input/PasswordInput.svelte';
  let password = '';
</script>

<PasswordInput
  bind:value={password}
  id="new-password"
  name="new-password"
  autocomplete="new-password"
  placeholder="Enter password"
  hasError={false}
/>
```
