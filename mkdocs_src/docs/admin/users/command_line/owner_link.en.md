# ✉️ Send the Owner's Link Again {: #owner-link }

```bash
pipenv run ./dev.py user owner-link
```

On a `managed` instance the owner receives two links by email only: the one that confirms a new address after `LIBREFOLIO_ADMIN_EMAIL` changed, and the one to choose a password after a restore that closed theirs. If that email did not go, or the link expired, this command sends a new one, without a restart.

1. Read why the email did not go, in the log: `The instance owner's link was not sent`, with a `reason`.
2. Repair the email ([Email Configuration](../../configuration/email.md)).
3. Run the command.

- ⏱️ The new link works once, for 7 days. The earlier one stops working.
- 📬 It goes to the address of `LIBREFOLIO_ADMIN_EMAIL`. With both links waiting, the one for the new address is sent.
- 🔒 The link is never printed nor logged: whoever opens it can take the owner's account.
- 🙋 A link asked for with **Forgot Password?** does not count: the owner asks for another from the sign-in page.

## 📊 What the Hosting Panel Sees {: #owner-link-panel }

`GET /api/v1/panel/status` gives the state of the link in `owner_link`, or `null` when no link waits.

- **`null` after a restore does not mean the owner is back in.** A **Forgot Password?** request, from anyone who knows the owner's address, cancels the restore's link, expired or not. `owner_link` never shows the link of that request.
- **A restore that keeps [the password of the backup](../../backup_restore/restore_app.md#restore-owner) sends no link**: `owner_link` is `null`, and this command answers `no_pending_link`.
- **If the email of that request does not go, its link is cancelled too.** The owner has no link and no password, and this command answers `no_pending_link`. Once the email works, the owner uses **Forgot Password?** again.

??? info "`sent` is `false`, but the email went"

    A link created before LibreFolio 1.5 has no record of its email: `sent` stays `false` until the link is used or replaced. This command replaces it.

### 📬 Has the Owner Confirmed the Address? {: #owner-email-confirmed }

In the same answer, `owner_email_confirmed` says whether the owner reads the mailbox in `LIBREFOLIO_ADMIN_EMAIL`:

| Value | Meaning |
| --- | --- |
| `true` | They used a link emailed to that address: the confirmation of a new address, the password link of a restore, or one asked for with **Forgot Password?** |
| `false` | The address is asked for, or is already theirs, but they used no such link |
| `null` | Nothing can be said: the address never changed and they used no such link, nobody is recorded as the owner, or the restored data still waits for its owner |

- **Only a link LibreFolio emails for that address counts.** A link printed on the command line, or created by an administrator, does not change the answer.
- **A link asked for with Forgot Password? counts once it is used.** Asking for it is not enough: anyone who knows the address can.
- **A new value of `LIBREFOLIO_ADMIN_EMAIL` starts again from `false`**, even when the owner had confirmed that address in the past.
- **After a restore that gives the account back to the owner, it is `false`**, even if they had confirmed the address before the backup. It becomes `true` when they open the link they were sent, or one asked for with **Forgot Password?**.
- **An owner who kept the password of the backup was sent no link**: the answer stays `false` until they use **Forgot Password?**.
- **A restore from the hosting panel that leaves the owner their password also leaves the answer the backup had.** It sends no new link.

??? info "An address confirmed before LibreFolio 1.5"

    A link created before LibreFolio 1.5 has no record of its email. An address confirmed with one reads `null`.

## 🤖 The Answer for a Script {: #owner-link-json }

The command writes one JSON line on stdout. Everything else, log lines included, goes to stderr.

```json
{"owner_link":"sent"}
{"owner_link":"not_sent","reason":"email_off"}
```

The exit code says what became of the earlier link:

| Exit | The earlier link | `reason` |
| --- | --- | --- |
| `0` | Replaced: the new one was emailed | none |
| `1` | Not known: an unexpected error, with its type on stderr | `internal_error` |
| `2` | Not touched: a usage error | no line is written |
| `3` | Not touched: nothing to send, or the email cannot go | `not_managed`, `no_owner`, `no_pending_link`, `instance_blocked`, `email_off`, `no_public_url`, `rate_limited` |
| `5` | Cancelled, and the new one did not go: repair the cause and run the command again | `smtp_refused`, `recipient_refused`, `rate_limited` |

| `reason` | What to do |
| --- | --- |
| `not_managed` | Nothing: the command is for `managed` instances only (`LIBREFOLIO_PROFILE`) |
| `no_owner` | No account is recorded as the owner: name one with [`user reassign-owner`](reassign_owner.md#reassign-owner) |
| `no_pending_link` | Nothing waits for the owner. The same when another account already has the new address: free it, then restart |
| `instance_blocked` | The hosting provider blocks the instance: run the command again once it is unblocked |
| `email_off` | Email is off, or its configuration cannot be used |
| `no_public_url` | `LIBREFOLIO_PUBLIC_URL` is missing or cannot be used |
| `rate_limited` | The hourly limit of emails is reached: try again later |
| `smtp_refused` | The SMTP server cannot be reached, or refused the email: the log line `Email not sent` says why |
| `recipient_refused` | The SMTP server refused the owner's address: check `LIBREFOLIO_ADMIN_EMAIL` |
