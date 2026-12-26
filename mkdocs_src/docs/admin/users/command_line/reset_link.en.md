# 🔗 Send a Password-Reset Link {: #reset-link }

```bash
pipenv run ./dev.py user reset-link <username>
```

The command prints a link: the person opens it and chooses the new password themselves, instead of receiving the one you chose with `user reset` ([what they see](../../../user/getting-started/sign-in.md#password-reset-link)).

- ⏱️ The link works once, for 30 minutes. A new link for the same account cancels the earlier ones; a change of the account's password or email — in the user's Profile, or with `user reset` or `user set-email` — cancels them all.
- 🚪 Once the new password is set, every signed-in device is signed out, as with `user reset`. Creating the link signs nobody out.
- 🌐 Complete link with `LIBREFOLIO_PUBLIC_URL`, the path only (`/reset-password#token=…`) without it ([as for invitations](invite.md#invite)).
- 🪪 With a [sign-in provider](../../configuration_accounts/sso.md#sso): for an account that has no password it may use, the page also links the person's user of the provider ([A Link to Get Back In](../reset_links.md#way-back)). For any other account, this link only sets a password.
