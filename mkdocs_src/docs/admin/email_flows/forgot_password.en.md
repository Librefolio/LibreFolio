# 🗝️ Forgotten Passwords {: #forgot-password }

Someone who forgot their password can ask for a reset link by email, with their username or email address, without signing in.

**Before the answer:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    REQ["Forgot Password?<br>username or email address"] --> READY{"Email Ready and<br>LIBREFOLIO_PUBLIC_URL usable?"}
    READY -->|"no"| NOPE["Refused: short message,<br>the same for everyone"]
    READY -->|"yes"| ADDR{"Per-address<br>counter full?"}
    ADDR -->|"no"| NAME{"3 an hour for this<br>name or address?"}
    NAME -->|"no"| INST{"Hourly limit of<br>the instance spent?"}
    ADDR -->|"yes"| WAIT["Refused: the answer<br>says how long to wait"]
    NAME -->|"past"| WAIT
    INST -->|"yes"| WAIT
    INST -->|"no"| RESP["The same answer<br>for everyone"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    class NOPE,WAIT no
```

**After the answer, silently:**

```mermaid
---
config:
  layout: elk
---
flowchart TD
    RESP["Answer already given"] --> FIND{"An active account<br>matches?"}
    FIND -->|"no"| STOP1["Nothing"]
    FIND -->|"yes"| ADMIN{"An administrator's link<br>still valid?"}
    ADMIN -->|"yes"| STOP1
    ADMIN -->|"no"| ACC{"Per account: 1 every 5 minutes<br>and 3 an hour past?"}
    ACC -->|"yes"| STOP2["Nothing"]
    ACC -->|"no"| BOX{"Per mailbox:<br>3 an hour past?"}
    BOX -->|"yes"| STOP2
    BOX -->|"no"| SEND["Email with the link:<br>30 minutes, once"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class SEND ok
```

The email with the link is in the account's language.

**The same answer for everyone**, whether an account matches or not:

> If an active account matches, its owner gets an email with a link to choose a new password

The search for the account and the sending come after the answer: nobody can use it to find out which accounts exist.

- **The account** is found as the login finds it: username or email address. The email goes to its address.
- **The link** replaces the reset links that earlier requests sent the account. A link created by an administrator, instead, is never cancelled by a request.
- **An account that cannot use a password here** gets no link: linked to the [sign-in provider](../configuration_accounts/sso.md#sso), its email says to sign in from there; without a password and without a link, to ask an administrator. An account whose password is [closed](../configuration_accounts/password_login.md#password-login) and that is not linked gets nothing.

It is safe because changing an account's email address asks for the current password ([Profile](../../user/settings/profile/email-change.md)): see [Security Notes](../email_troubleshooting/security.md#security).

**The login page:**

| State of the instance | What the page shows |
| --- | --- |
| The password [reserved or turned off](../configuration_accounts/password_login.md#password-login) | **Can't sign in?** in the place of **Forgot Password?**: whom to ask, and no form. |
| Email **Ready** and a usable `LIBREFOLIO_PUBLIC_URL` | **Forgot Password?** opens the form for it, without the server commands (they stay in [Users from the Command Line](../users/command_line/reset_lock.md#reset-a-password-or-lock-an-account)). What the form says: below the table. |
| Otherwise, on your own installation | That command, open, under the warning: *Email recovery is not available on this instance. Reset your password from the server terminal, or ask your administrator for a password-reset link.* |
| Otherwise, on a managed instance, or when the page cannot read the instance's configuration from the server | Only the advice: *Ask your administrator for a password-reset link: they can create one for your account.* |

When the form is there:

- after a request it says *Email sent: check your spam folder too.*, the same for everyone;
- its button counts down 5 minutes, the interval for one account, before the next request; a reload of the page keeps
  the countdown;
- on a managed instance, the advice of the last row shows under the form too.

An administrator creates that link in **Settings › Administration › Users**, even without email ([Password-Reset Links](../users/reset_links.md#reset-links)).

**The limits:**

| Limit | Past it |
| --- | --- |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` requests an hour (20 by default) from the same address. A count shared with the registrations and with **Send the link again** ([Limits on Activation and Password-Reset Emails](activation_limits.md#activation-limits)). An IPv6 address counts by its /64, the block one subscriber usually holds. | Refused until a place frees in that count, or in the hourly limit of the instance if that one waits longer. The answer says how long. |
| 3 requests an hour for the same username or email address, whether an account matches or not | Refused until the oldest of them is an hour old. |
| The hourly limit of the instance, `LIBREFOLIO_SMTP_MAX_PER_HOUR` | Refused until an email fits again. |
| 3 emails an hour to the same mailbox, whatever account they are for and however its address is written | Nothing is sent; the answer stays the same. |
| 1 email every 5 minutes, and 3 an hour, for the same account, the links created by an administrator included | Nothing is sent; the answer stays the same. Two requests at the same moment cannot both be sent. |

Where the counts live:

- the limit per account counts the account's reset links in the database;
- the others are in [a small file of their own](../filesystem.md#attempt-limits): one count for the whole instance, which a restart does not clear;
- a reset email that did not go out still counts, for the account and for the mailbox.

**One mailbox, however its address is written.** The limit per mailbox counts the aliases of an address as one mailbox:

| Spelling | Mailbox counted |
| --- | --- |
| Capitals | Do not count. |
| `name+news@example.com` | `name@example.com`: a `+tag` does not count, on any domain. |
| `first.last@googlemail.com` | `firstlast@gmail.com`: the dots of a Gmail address do not count, and `googlemail.com` is `gmail.com`. |

- The limits of the [verification emails](verification_limits.md#verification-limits) and of the [notices of an email change](email_change.md#email-change-notice) count the same way.
- Each email still goes to the address exactly as the account has it.
- A mailbox that takes mail under any name, such as a catch-all domain or Fastmail's `anything@user.fastmail.com`, counts each name apart: only the hourly limit of the instance holds those back.

**Behind a reverse proxy**, the address that counts is the visitor's, as LibreFolio reads it ([The Visitor's Address](../connection_proxy/visitor_address.md#client-address)):

```mermaid
---
config:
  layout: elk
---
flowchart TD
    Q1{"LIBREFOLIO_CLIENT_IP_HEADER<br>set?"} -->|"yes"| HDR["Address in the proxy's header<br>(Fly-Client-IP, X-Real-IP)"]
    Q1 -->|"no"| Q2{"Proxy listed in<br>FORWARDED_ALLOW_IPS?"}
    Q2 -->|"yes"| XFF["uvicorn reads<br>X-Forwarded-For"]
    Q2 -->|"no: untrusted proxy"| Q3{"Address<br>of the proxy"}
    Q3 -->|"local: Docker, LAN, VPN"| LOC["Per-address limits skipped;<br>the others count"]
    Q3 -->|"public: a CDN"| PUB["Everyone shares<br>the proxy's count"]
```

- **With `LIBREFOLIO_CLIENT_IP_HEADER`**, **in the `.env` file**, LibreFolio reads the address in the header your proxy sets with the visitor's address (`Fly-Client-IP` on Fly.io, `X-Real-IP` from Nginx):

    ```bash
    LIBREFOLIO_CLIENT_IP_HEADER=X-Real-IP
    ```

    Set it only if every request crosses that proxy: a visitor who reaches LibreFolio directly could write the header.

- **Otherwise** it is the address the server (uvicorn) sees. uvicorn takes the visitor's address from the proxy's `X-Forwarded-For` header only when the proxy's address is listed in `FORWARDED_ALLOW_IPS` (`127.0.0.1` when not set). List your proxy's addresses or networks there, **in the `.env` file**:

    ```bash
    FORWARDED_ALLOW_IPS=172.18.0.0/16
    ```

    Never `*`: uvicorn would take the first address of the header, which the visitor can write.

- **An untrusted proxy on a local address**, such as a proxy container in front of the Docker image, the usual setup: a visitor cannot use up the count of **Forgot Password?**, **Send the link again** and the registrations for everyone.

    The limits per username or email address, per account and per mailbox, and the hourly limit of the instance, still count.

    The log warns once per server process, and the security checks report it as a warning of `platform.client_address` ([The Visitor's Address](../connection_proxy/visitor_address.md#client-address)).
- **An untrusted proxy on a public address**, such as a CDN: the first `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` requests of anyone use up the count through the proxy for everyone, for up to an hour. Tell LibreFolio about the proxy.
