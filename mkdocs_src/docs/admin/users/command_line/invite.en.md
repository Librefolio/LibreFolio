# ✉️ Invite Someone {: #invite }

```bash
# An invitation link for a regular account
pipenv run ./dev.py user invite

# An invitation for an administrator, with a note of whom it is for
pipenv run ./dev.py user invite --admin --email anna@example.com
```

The command prints a link that works once, for 7 days: send it to the person, who opens it and creates their own account with the username, email and password they choose ([what they see](../../../user/getting-started/register.md#invitation-link)).

- 👑 `--admin`: the new account is an administrator; without it, a regular one.
- ✉️ `--email`: only a note of whom the invitation is for; the person can sign up with another address.
- 🌐 With [`LIBREFOLIO_PUBLIC_URL`](../../configuration_accounts/sign_ups.md#accounts) set, the link is complete (`https://librefolio.example.com/invite#token=…`). Without it, the command prints the path only, `/invite#token=…`, and reminds you to put the address of the server in front of it (`http://192.168.1.10:6040`).

  If the variable is set but is not an `http://` or `https://` address, the reminder says `LIBREFOLIO_PUBLIC_URL is not valid (…)`, with the reason. This holds for every link on this page.
- 🔒 The secret part comes after `#`: browsers never send it to the server, so it does not end up in the server or proxy logs. Send the link whole.
- 🚪 Invitations work with **Registration** **Open** or **By invitation**. With **Closed**, the command stops with `Registration is disabled: invitations cannot be created` and exits with `1`; the links already sent do not work either.
- 📏 An invitation takes a place of the [user limit](../../configuration_accounts/user_limit.md#user-limit) until it is used, revoked or expired. At the limit, the command warns, then creates the invitation anyway.
- ⏳ No command cancels an invitation: a link nobody used expires after 7 days. Sooner, **Revoke** in the [Users](../account_links.md#account-links) tab, or through the API: `GET /api/v1/users/account-links` lists every account link with its state, `DELETE /api/v1/users/account-links/<id>` revokes an open one.
