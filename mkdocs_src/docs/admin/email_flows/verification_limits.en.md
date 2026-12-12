# 📏 Limits of the Verification Emails {: #verification-limits }

The checks of **Send the link again** are in the diagram of [Email Verification](verification.md#verification); here the numbers, and what whoever passes them sees.

| Limit | Past it |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` emails an hour (20 by default) from the same address, counting the emails that leave: the registrations, **Send the link again** with the right password and **Forgot Password?** for an account that exists. An IPv6 address counts by its /64. | The next new accounts are still created and wait, but their emails do not leave: the login page says so right after the registration, with how long to wait; the owners ask for the link again from the login page once that time has passed. **Send the link again** is refused for the same time. |
| The sign-in's own limit on wrong passwords, shared with the login page: 10 every 15 minutes for the same username or email address from the same address, 50 from that address ([Failed Sign-ins](../configuration_accounts/login_limit.md#login-limit)) | Refused before the password is checked: the page says in how many minutes to try again. The right password clears the failures of what was typed. |
| 1 email every 5 minutes, and 3 an hour, for the same account, the email of the registration included | Refused: the page says in how many minutes to try again. |
| 3 emails an hour to the same mailbox, whatever account they are for and however its address is written ([Forgotten Passwords](forgot_password.md#forgot-password)): the email of a registration and the links sent again alike, and only the emails that left | **Send the link again** is refused: the page says in how many minutes to try again. After a registration, the account is created and waits, but no email leaves, and nothing tells the owner: the page shows its usual text, which already says what to do (check the spam folder, then sign in to get a new link). |
| The hourly limit of the instance, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Refused until an email fits again. A registration made while it is spent is held like one past the limit of its address. |
| A free place, once the account's link has expired | Refused: the owner is told to ask you. |

**What stays invisible** after a registration. None of these reaches the page:

- the mailbox limit of 3 verification emails an hour;
- the hourly limit of the instance, when it is spent only after the answer (spent before it, the page says so: the email is held);
- an SMTP error;
- email or `LIBREFOLIO_PUBLIC_URL` that stopped working meanwhile;
- a restart.

Only the log says it ([What the Log Says](../email_troubleshooting/logs.md#logs)):

```text
Verification email: not sent
Verification email: the request failed
```

A restart before the email goes out leaves no line at all.
The account stays waiting with its email held, and **Send the link again** recovers it: that is why the text of the page tells the person what to do when nothing arrives.

!!! info "🔍 Why the mailbox limit is not checked before the answer"

    It is deliberate. A registration that answered differently when the mailbox had just received emails
    would tell anyone who signs up with someone else's address whether that mailbox is receiving them.

Besides:

- a link whose email did not go out counts neither for the account nor for the mailbox;
- if the account stops waiting in the meantime (address confirmed, or an administrator activated or deactivated it), no new link is sent;
- the limits per address and per mailbox are kept in the memory of each server process (each has its own count; a restart forgets them), and behind a reverse proxy the address that counts follows the rules of [Forgotten Passwords](forgot_password.md#forgot-password).
