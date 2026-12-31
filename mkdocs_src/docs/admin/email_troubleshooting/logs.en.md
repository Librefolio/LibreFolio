# 📜 What the Log Says {: #logs }

**Where to read it:**

| Installation | Command or file |
| --- | --- |
| Docker | `docker compose logs librefolio` |
| On the host | `logs/librefolio.log` in the data folder ([Filesystem Structure](../filesystem.md)); the server also prints it to the console |

At every start, right after `Starting LibreFolio`, the server checks the configuration, email included
([Startup Checks](../configuration_security/startup_checks.md#startup-checks)). None of these checks stops the start:

- a configuration that cannot be used: the first two lines below;
- `none` towards a server outside your local network: one line;
- `LIBREFOLIO_PUBLIC_URL` missing or invalid: one line.

The same three checks are in **Settings › Administration › Security**, read again when you ask; a finding links to the [Email tab](../email/email_tab.md#email-tab) (see [Security](../settings/security_tab.md)).

**Start and sending**

| The log says | Level | When |
| --- | --- | --- |
| `Email configuration cannot be used: email stays off` | `error` | A variable cannot be used. Once per server process, at startup, with `variable`, `problem` (the code) and `reason`: the rule it breaks, or why the password file cannot be read. |
| `LIBREFOLIO_SMTP_… cannot be used (SMTP_…): email stays off until it is fixed` | `error` | At startup, after the line above, with `check` set to `email.smtp`: the startup checks report the same problem. |
| `LIBREFOLIO_SMTP_TLS=none with …: emails, their links and the SMTP password travel unencrypted; use starttls or tls` | `warning` | At startup, with `check` set to `email.smtp_encryption`: `none` towards a server outside your local network, which the line names ([Security Notes](security.md#security)). |
| `LIBREFOLIO_PUBLIC_URL is not set: emails work, but none with a link (forgotten password, invitation, reset) can go out` | `info` | At startup, with `check` set to `email.links`: email works, but `LIBREFOLIO_PUBLIC_URL` is not set ([Emails with a Link](../email_flows/public_url.md#public-url)). |
| `LIBREFOLIO_PUBLIC_URL cannot start a link (it needs http:// or https:// and a host, with no user name, password, ? or #): no email with a link (forgotten password, invitation, reset) can go out` | `warning` | At startup, with `check` set to `email.links`: email works, but the variable cannot start a link ([Emails with a Link](../email_flows/public_url.md#public-url)). |
| `Email sent` | `info` | The server accepted an email; `kind` says which: `test`, `invite`, `password_reset`, `email_verification`, `admin_setup` (the initial administrator's setup link), `email_changed`, `email_change_confirmation` (the owner's new address), `email_change_request` (a change asked from Profile: the confirmation and the notice), `instance_restored` (to the owner of a managed instance who [kept the password of the backup](../backup_restore/restore_app.md#restore-owner)), or, with a [sign-in provider](../configuration_accounts/sso.md#sso), `provider_sign_in` and `no_way_in` (the answers to a forgotten password), `provider_linked` (an account was linked) and `provider_email_changed` (the address changed there). |
| `Email not sent` | `warning` | The server refused the email or did not answer: `code`, as in [Sending Errors](sending.md#sending-errors), and `detail`, the server's own reply, the most precise clue. |
| `Email not sent: the hourly limit of the instance is reached` | `warning` | The hourly limit stopped an email; `retry_after` is in seconds. |
| `Test email sent by an administrator` | `info` | A test email went out, with `admin_id` and `language`. |
| `Link emailed by an administrator` | `info` | An administrator sent a link by email: `admin_id`, `purpose` (`invite` or `password_reset`), `token_id`, the account's `user_id` for a reset link, and `language`. |

**Forgotten passwords**

| The log says | Level | When |
| --- | --- | --- |
| `Forgotten password: reset link emailed` | `info` | A reset link went out: `user_id`, `token_id` and `language`. |
| `Forgotten password: no active account matches, nothing sent` | `info` | No active account has that username or email address. What was typed is never logged. |
| `Forgotten password: the account had a reset link moments ago, nothing sent` | `info` | The account's limits: a reset link less than 5 minutes ago, or 3 in the last hour; with `user_id`. |
| `Forgotten password: an administrator's reset link is still live, nothing sent` | `info` | A request never cancels a link given by an administrator; with `user_id`. |
| `Forgotten password: the hourly limit of the instance is reached, nothing sent` | `warning` | The hourly limit was reached after the answer; with `user_id`. |
| `Forgotten password: the mailbox had reset emails moments ago, nothing sent` | `info` | That mailbox already had 3 reset emails in the last hour, those that did not go out included; with `user_id`. |
| `Forgotten password: another request won the race, nothing sent` | `info` | Two requests for the account at the same moment: the other one sends the email; with `user_id`. |
| `Forgotten password: the client address had its emails moments ago, nothing sent` | `info` | The address of the client has spent its `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` emails (20 by default) in the hour; the link just created is dropped; with `user_id`. |
| `Forgotten password: the account cannot use a password here, told to use the sign-in provider` | `info` | No reset link: the email says to sign in from the [provider](../configuration_accounts/sso.md#sso); with `user_id` and `language`. |
| `Forgotten password: the account has no way in, told to ask an administrator` | `info` | The account has no password and no link to the provider: the email says whom to ask; with `user_id` and `language`. |
| `Forgotten password: the account cannot use a password here, nothing sent` | `info` | The account has a password that is [closed](../configuration_accounts/password_login.md#password-login), and no link to the provider; with `user_id`. |
| `Forgotten password: no email sent` | `warning` | Email or `LIBREFOLIO_PUBLIC_URL` stopped working after the answer, or the email was refused: `reason` and `code` say which. The link created is revoked. |
| `Forgotten password: the request failed` | `error` | An unexpected error, with its type in `error` and nothing more: no detail of the request reaches the log. |

Every reset link also leaves a `Password reset link created` line, with `user_id`, `token_id` and, if an administrator created it, `created_by_user_id`.

**Email verification**

| The log says | Level | When |
| --- | --- | --- |
| `Registration waits for email verification` | `info` | A new account waits for its link; with `user_id`. The `User registered` line of the same registration has `waits_for_email` set to true. |
| `Verification email held: address limit or instance budget reached` | `info` | The address had already received its `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` emails (20 by default) in the hour, or the hourly limit of the instance is spent: the account waits without its email, and the login page tells its owner so; with `user_id`. |
| `Verification link emailed` | `info` | A verification link went out: `user_id`, `token_id` and `language`. |
| `Verification email: not sent` | `warning` | The email of a registration did not go out: `reason` and `code` say why. The page had said that the email was on its way: only this line says that it did not go out. The account still waits; the owner can ask for the link again. |
| `Email verified by the sign-in provider` | `info` | An account that was waiting for its link came in from the [provider](../configuration_accounts/sso.md#sso), which had already verified the address; with `user_id`. |
| `Verification email: the account no longer waits, nothing sent` | `info` | An administrator activated, deactivated or deleted the account before the email went out; with `user_id`. |
| `Verification email: the request failed` | `error` | An unexpected error, with its type in `error` and the `user_id`, nothing more. |
| `Login refused: email not verified` | `info` | A waiting account logged in with the right password; with `user_id`. |
| `Verification resend refused: wrong credentials` | `warning` | Request for a new verification link with a wrong password, or for an account that does not exist. Neither what was typed nor the address is logged. |
| `Email verified` | `info` | The owner confirmed on the page of the link: the account is active; `user_id` and `token_id`. |
| `Email verification refused: the link's email did not go out` | `info` | Confirmation with a link whose email LibreFolio counted as not sent: the account still waits, and **Send the link again** works. |
| `Email verification refused: the link was sent to another address` | `info` | The account's address changed after the link was sent: that link stops working. |

**Email address change**

| The log says | Level | When |
| --- | --- | --- |
| `The instance owner's link was not sent: repair the email and run user owner-link` | `warning` | On a managed instance, the link for the owner's new address, or for its password after a restore, did not go: `reason` says why ([Send the Owner's Link Again](../users/command_line/owner_link.md#owner-link)). The link is not in the line. |
| `Notice of the restore emailed to the instance owner` | `info` | On a managed instance, the owner [kept the password of the backup](../backup_restore/restore_app.md#restore-owner): the email that says so went. With `user_id`. |
| `The notice of the restore was not sent to the instance owner` | `warning` | That email did not go: `reason` and `code` say why. The restore is done, and the password works. |
| `Email change notice sent to the previous address` | `info` | The notice went to the old address. The line has `user_id` and `language`, neither address. |
| `Email change notice sent to the new address` | `info` | The confirmation went to the new address. The line has `user_id` and `language`, neither address. |
| `Email change notice: email is off, nothing sent` | `info` | Email is off: nothing to send, nothing wrong. |
| `Email change notice: past its limits, nothing sent` | `info` | The account already had 3 changes with emails in the hour: the change went through, its two emails did not. With `user_id`. |
| `Email change notice: the previous mailbox is past its limit, not sent there` | `info` | The old mailbox already had 3 of these emails in the hour: the notice did not go, the confirmation to the new address still can. With `user_id`. |
| `Email change notice: the new mailbox is past its limit, not sent there` | `info` | The same, for the new mailbox and its confirmation. With `user_id`. |
| `Email change notice: the account no longer exists, nothing sent` | `info` | The account was deleted before the email went out. |
| `Email change notice: not sent` | `warning` | Email is configured but cannot be used now, the hourly limit is reached, an address is not one plain address, or sending failed: `reason` and `code` say which, and `recipient` (`previous` or `new`) which of the two emails, when it is one of them. |
| `Email change notice: the request failed` | `error` | An unexpected error, with its type in `error` and the `user_id`, nothing more. |

**Account linked to the sign-in provider**

The notice that tells an account it was linked to the [provider](../configuration_accounts/sso.md#sso). The link stays, whatever happens to its email.

| The log says | Level | When |
| --- | --- | --- |
| `Link notice sent` | `info` | The notice went out; with `user_id` and `language`. |
| `Link notice: email is off, nothing sent` | `info` | Email is off: nothing to send, nothing wrong. |
| `Link notice: the account no longer exists, nothing sent` | `info` | The account was deleted before the email went out. |
| `Link notice: the mailbox is past its limit, nothing sent` | `info` | The mailbox already had its emails for the hour; with `user_id`. |
| `Link notice: not sent` | `warning` | Email cannot be used now, or the sending failed: `reason` and `code` say which. |
| `Link notice: the request failed` | `error` | An unexpected error, with its type in `error` and the `user_id`, nothing more. |

None of these lines holds:

- the SMTP password, the content of an email, a link or its secret part;
- what someone typed to ask for a reset or verification link;
- the recipient's full address: only its domain, in `recipient_domain`.

The server's reply is masked too, because it often quotes the refused address: `550 5.1.1 <***@example.com>: Recipient address rejected`.
The lines of an email change name neither the old address nor the new one.
