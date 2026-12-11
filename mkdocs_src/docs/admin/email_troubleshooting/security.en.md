# 🔒 Security Notes {: #security }

- **`starttls` never falls back to plain text.** A server that does not offer encryption gets neither the password nor the message: the test email fails with `TLS_FAILED`.
- **The certificate is always checked**, with `starttls` and with `tls`: no option skips it.
- **`none` sends everything in clear**: messages, links and the SMTP password. Use it only for a relay on your own machine or network.

    Towards any other server, Settings › Administration › Email shows a warning: *Emails, their links and the SMTP password travel unencrypted to a server outside the local network*; the start log has one too ([What the Log Says](logs.md#logs)).
- **Keep the password in a secret file** (`LIBREFOLIO_SMTP_PASSWORD_FILE`) that only the user running LibreFolio can read, out of `.env` and out of the data folder. Use an app password, or an account just for LibreFolio, that you can revoke on its own.
- **Links come only from `LIBREFOLIO_PUBLIC_URL`**, never from a request: nobody can make LibreFolio send one of your users a link to a third-party site ([Emails with a Link](../email_flows/public_url.md#public-url)).
- **A verification link goes only to the account's own address**, and nobody sees it, administrator included. **Send the link again** asks for the account's password, like the login, and a new link disables the previous ones.
- **Names stay on one line.** Username, inviter's name and instance name go into an email on one line: control characters and line breaks become spaces, bidirectional controls are removed. A crafted username can neither add lines to an email nor disguise its text.
- **No stranger's words in an email.** Password reset, email verification and the two emails of an address change can be sent, by someone who is not an administrator, to an address of their choice. So these emails open with a plain «Hello,», without the username.

    The notice shows no part of the new address, and the confirmation to the new address none of the old one: LibreFolio does not resolve domains, so even the end of an address is chosen freely.

    A reset link you send by email is written the same way; the username appears once the link is opened. Only the test email and the setup link of the initial administrator greet by name: you, or whoever runs the server, send them.
- **Forgotten passwords tell nobody which accounts exist**: the same answer for everyone, the search after the answer, and limits per address, per username or email address, per mailbox and per account ([Forgotten Passwords](../email_flows/forgot_password.md#forgot-password)).
- **Changing an account's email address requires its current password.** Without it, a moment inside someone's session (a stolen session cookie, a computer left unlocked) would be enough to put one's own address on the account and then reset its password.

    Reset by email exists only together with this rule. When email works, the old address also gets a notice, and the new one a confirmation ([Email Address Changes](../email_flows/email_change.md#email-change-notice)).
- **The hourly limit** caps what the instance can send, whatever happens: raise it only as far as you need.

??? info "🏠 What counts as your local network — when the warning appears"

    LibreFolio judges `LIBREFOLIO_SMTP_HOST` as written, without resolving the name. Local means:

    - `localhost`, or a name without a dot, such as a Docker Compose service (`smtp-relay`) or a
      machine of your LAN;
    - a name ending in `.local`, `.lan`, `.home.arpa`, `.internal` or `.localhost`;
    - a loopback, private or link-local address, such as `127.0.0.1`, `192.168.1.10` or
      `fd00::25`, or a Tailscale address (`100.64.0.0/10`, `fd7a:115c:a1e0::/48`).

    Any other server gets the warning, even one on your network known by a full name such as
    `relay.example.com`. A Tailscale name such as `relay.tailnet.ts.net` gets it too, while its
    `100.x` address does not.
