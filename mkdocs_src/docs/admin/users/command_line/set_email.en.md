# 📧 Change the Email Address of an Account {: #set-email }

```bash
pipenv run ./dev.py user set-email <username> <new_email>
```

The same change as a new email in the user's [Profile](../../../user/settings/profile/email-change.md#email-change), without their password: for someone who cannot change their address themselves, or to separate two accounts that share one ([Two Accounts with the Same Email Address](../../cli_tools/email_case_conflict.md#email-case-conflict)).

- 🔤 An address belongs to one account only, whatever its capitals: `Anna@example.com` and `anna@example.com` are the same address. Only the letters A-Z are compared this way, not accented ones: `Émile@example.com` and `émile@example.com` are two different addresses.
- 🚪 A new address signs the account out of every device, cancels every password-reset link and every pending email-change link, and is recorded as not verified; the account can still sign in. It does not touch the password. The same address with other capitals only changes how it is written: nobody is signed out and it stays verified.
- 👑 On the initial administrator still waiting for its setup link, the new address also invalidates that link: the account still waits, and [`user setup-link`](setup_link.md#setup-link) gives it a new one.

  While `LIBREFOLIO_ADMIN_EMAIL` is set, each start of the server gives the waiting account that address again: change the variable as well, or the next start brings the old address back and invalidates the new link too.
- ❌ Refused, with exit `1` and changing nothing:
    - an address another account already has, in any capitals (`Email already registered`);
    - an address that is another account's username, in any capitals (same error). An account created by an earlier version may have an `@` in its username ([Usernames with an @](../accounts.md#usernames-with-at)): if that name became someone's address, the sign-in, which reads an address first, would no longer find that account;
    - an invalid address (`Not an email address`);
    - an unknown username (`User '<username>' not found`).
- ✅ The account's own username is no obstacle: it can become its address.
