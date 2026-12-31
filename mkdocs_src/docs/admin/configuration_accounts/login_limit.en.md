# 🚦 Failed Sign-ins {: #login-limit }

When sign-ins keep failing, LibreFolio stops checking passwords for a while: nobody can try password after
password until one works. The limit is on unless you turn it off.

| Limit | Past it |
| --- | --- |
| 10 failed sign-ins every 15 minutes with the same username or email address from the same address, whether an account has it or not | Every sign-in with that username or email address from that address is refused, the right password included, until the oldest failure is 15 minutes old. From another address it still signs in, so nobody can lock a user out just by knowing their email. |
| 50 failed sign-ins every 15 minutes from the same address, whatever username or email address they use; an IPv6 address counts by its /64, the block one subscriber usually holds. Not counted are the sign-ins that come through a proxy LibreFolio does not trust, on a local address: see *Behind a reverse proxy* below | Every sign-in from that address is refused, for any account, until the oldest failure is 15 minutes old. |

Each sign-in meets the limit before its password:

```mermaid
flowchart LR
    A[Sign-in] --> B{Over a limit?}
    B -- yes --> C[Refused:<br>not counted]
    B -- no --> D{Password right?}
    D -- no --> E[Failure counted]
    D -- yes --> F[Signed in:<br>its failures cleared]
```

A refused sign-in is not even checked, so knocking again neither makes the wait longer nor tells whether the password
was right.

**What the user sees**: the login page says *Too many login attempts: wait a few minutes and try again.*
The wait is 15 minutes at most. The answer is the same whether an account exists or not: the limit does not
reveal which accounts exist.

**What counts as a failure**:

- a wrong password, or a username or email address that no account has;
- **a wrong current password** in **Change Password**, or when a user changes their own email address in the
  Profile tab ([Profile](../../user/settings/profile/index.md)): it counts as a failed sign-in with the account's
  username, from the same address.

    So 10 wrong current passwords also block signing in with that username from that address,
    and failed sign-ins with the username from an address block those two checks from it: **Change Password**
    and the Profile tab then say *Too many wrong passwords: wait a few minutes and try again.*

    Deleting one's own account asks for no password: nothing to limit there;
- **a wrong password in Send the link again**: on the login page, an account waiting for its email
  verification gets **Send the link again**, which checks the username or email address and the password as a
  sign-in does ([Email Verification](../email_flows/verification.md#verification)).

    It counts as a failed sign-in with what was typed, from the same address; past the limit, it is refused
    before the password is checked, and the page says in how many minutes to try again.

    The right password clears the failures of what was typed from that address, as a
    successful sign-in does. Its own limits still apply
    ([Limits of the Verification Emails](../email_flows/verification_limits.md#verification-limits)).

**What does not count**:

- the right password of a deactivated account, or of one still waiting for its email verification: neither a
  failure nor a success;
- a sign-in the limit refuses: it is not counted and its password is not even checked, so trying again does
  not make the wait longer;
- the invitation and password-reset links: their tokens are long random values nobody can guess, and a limit
  per address could refuse them to every user behind the same router.
  **Forgot Password?** asks for no password and has limits of its own: see
  [Forgotten Passwords](../email_flows/forgot_password.md#forgot-password).

**How they are counted**:

- **a successful sign-in** clears the failures of the username or email address it used from its own address:
  not those of the same username from other addresses, nor those of the address;
- **the username and the email address count apart**, even for one account: someone guessing its password
  gets, from each address, 10 tries with the username and 10 with the email address every 15 minutes, still
  within the 50 of that address. Capitals A to Z do not matter: `Alice` and `alice` share one count;
- **the wait is real time**: it goes on while the server is off or the machine sleeps, and a restart does not end it;
- **one count for the whole instance**, also with several server processes (`./dev.py server --workers N`).

??? info "If the server's date changes"

    The wait follows the server's date. When the date goes back, a wait in progress starts again from that moment:
    15 minutes at most. When it goes forward, the wait ends sooner.

**Behind a reverse proxy**, the address that counts is the visitor's, as LibreFolio reads it.

Tell LibreFolio
about your proxy, by listing it in `FORWARDED_ALLOW_IPS` or by naming the header it sets in
`LIBREFOLIO_CLIENT_IP_HEADER`: where and how, in [The Visitor's Address](../connection_proxy/visitor_address.md#client-address).
Until then, LibreFolio sees every visitor with the proxy's address, and what happens depends on where the
proxy is:

- **A proxy on a local address** (a Docker network, your own network or your VPN), such as a proxy container in
  front of the Docker image, the usual setup. Its sign-ins stay out of the limit per address, so 50 failed sign-ins
  from anyone cannot refuse every sign-in. The log has a [warning](#untrusted-proxy-warning).

    The limit per username or email address still counts them, as one count for everyone behind the proxy: 10 failed
    sign-ins with one username refuse it to everyone behind the proxy, not to whoever signs in from an address of
    their own.

- **A proxy on a public address**, such as a CDN. Every visitor shares the proxy's address and its count: 50 failed
  sign-ins from anyone refuse every sign-in through the proxy, the right passwords included, for up to 15 minutes.

## ⚠️ The Untrusted-Proxy Warning {: #untrusted-proxy-warning }

Once per server process, the first time a request through a proxy on a local address meets a limit per address:

`Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER`

## 🔓 Turning It Off {: #login-limit-off }

For a test instance only, whose automated tests sign in wrongly on purpose: anyone can then try passwords without
pause.

**Where**: in LibreFolio's `.env`.

1. Add the line (case does not matter):

    ```env
    LIBREFOLIO_LOGIN_LIMIT=off
    ```

2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

    Nothing is counted and nothing is refused. On a managed instance this includes the passwords of a backup tried
    before a restore, otherwise limited to 10 wrong ones every 15 minutes. Every start logs a
    [warning](../configuration_security/startup_checks.md#startup-checks), with `accounts.login_limit` in `check`:
    `LIBREFOLIO_LOGIN_LIMIT=off: failed sign-ins are not limited; turn it back on unless this is a test instance`.

    The same check, on demand, is in the **Security** tab of **Settings › Administration**: a warning,
    counted in the number on the tab, until the limit is back on («Security» in
    [Global Settings](../settings/security_tab.md)).

3. To turn the limit back on, remove the variable or set it to `on`, then restart: it holds from the next start.
   Any other value stops the server at startup ([Accounts and Sign-ups](sign_ups.md#accounts)).
