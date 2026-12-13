# 🔑 Password-Reset Links {: #reset-links }

A reset link is a `password_reset` [account token](../security/account-tokens.md#account-tokens): 30 minutes, single use, link
`/reset-password#token=…`, bound to its account (`user_id`). Unlike `./dev.py user reset`, the administrator does not
choose the new password: whoever spends the link does.

```mermaid
flowchart LR
    I[issued] -->|POST /auth/password-reset| S[spent: password set, sessions ended]
    I -->|newer link, password or address change| R[revoked]
    I -->|30 minutes| E[expired]
```

---

## 📤 Issued

`user_service.create_password_reset()` issues a link from three places:

- `POST /api/v1/users/{user_id}/password-reset-link`, the [administrator API](admin_api.md#admin-user-api);
- `./dev.py user reset-link <username>`;
- **Forgot Password?** on the login page (`POST /api/v1/email/password-reset`), when email works. That link is never
  shown, only emailed to the account's own address, within its limits, and never while an administrator's reset link
  is still live ([A Forgotten Password](../../backend/email/flows.md#flow-forgot)).

It first revokes the account's live reset links, so only the newest one works. Issuing a link ends no session.

---

## ✅ Spent

`POST /api/v1/auth/password-reset` `{token, new_password}` is public.

1. `new_password` must meet the [password rules](../security/passwords.md#password-rules), checked before the token is read: a
   weak one is `400` `PASSWORD_TOO_WEAK`, and the link is neither spent nor inspected, so a valid link stays valid.
2. `complete_password_reset()` consumes the token and hashes the new password with bcrypt in a worker thread.
3. In one commit, it ends every session of the account, revokes its other live reset links and retires its setup
   links ([Set up another way](setup_link.md#set-up-another-way)). The answer is `200`.

A link that is not valid (used, expired, revoked, unknown or of another purpose) changes nothing: `400`
`TOKEN_INVALID`.

---

## 🚫 Revoked

A change of the account's password or address revokes its live reset links, whoever issued them, in the commit of the
change ([Session Revocation](../security/sessions.md#session-revocation)):

- a password change;
- an email change (the same address in another A–Z case is none);
- `./dev.py user reset`.

---

## 🔗 Related

- The web pages of the links, `/invite` and `/reset-password`:
  [Authentication Components](../../frontend/components/features/auth/link-pages.md#link-pages).
- Tests: `./dev.py test api registration` (`backend/test_scripts/test_api/test_registration_api.py`) covers the
  password reset and its password rules.
