# 📧 Email {: #email-variables }

The variables of email: the SMTP server LibreFolio sends through, its login, the sender, the hourly limits. Where to begin, step by step: [Email](../email/index.md).

**In `.env`**, section `# Email`. `.env.example` lists them, commented: copy the lines you need.
{: #variables }

**Empty is the same as not set**: an empty value, or one of spaces only, counts as not set.

## `LIBREFOLIO_SMTP_HOST` {: #librefolio-smtp-host }

The SMTP server. Without it, email is off.

**Default**: not set: email off.

A host name, such as `smtp.example.com`, or an IP address, and nothing else: no `smtp://`, no `user@`, no `:587`, no
path. An IPv6 address without square brackets, such as `fd00::25`.

## `LIBREFOLIO_SMTP_TLS` {: #librefolio-smtp-tls }

How the connection to the server is encrypted. See [Encryption Modes](#encryption-modes).

**Default**: `starttls`.

`starttls`, `tls` or `none`, in capitals or not.

## `LIBREFOLIO_SMTP_PORT` {: #librefolio-smtp-port }

Set it only if the server uses a port other than the one of its mode.

**Default**: `587` with `starttls`, `465` with `tls`, `25` with `none`.

A whole number from 1 to 65535.

## `LIBREFOLIO_SMTP_USER` {: #librefolio-smtp-user }

The login of your account on the SMTP server.

**Default**: not set: no login.

**The login comes in pairs**: `LIBREFOLIO_SMTP_USER` together with a password, or neither of them for a server that
takes mail without a login.

## `LIBREFOLIO_SMTP_PASSWORD` {: #librefolio-smtp-password }

The password of that login, used exactly as written, spaces included. Or `LIBREFOLIO_SMTP_PASSWORD_FILE`: the path of
a file that holds it.

**Default**: not set.

**The password in a file**: `LIBREFOLIO_SMTP_PASSWORD_FILE` follows [Secrets in Files](../configuration_secrets/secrets.md#secret-files).
The password is the text of the file as it is, whatever characters it holds, without the line breaks at its
end.

Set only one of the two: if both are set, `LIBREFOLIO_SMTP_PASSWORD` wins, the file is ignored and the startup log
has a warning. Unlike `JWT_SECRET_FILE`, a password file that cannot be read does not stop the server: email stays
off until it is fixed.

## `LIBREFOLIO_SMTP_FROM` {: #librefolio-smtp-from }

The sender: an address, with or without a name, such as `LibreFolio <noreply@example.com>` or `noreply@example.com`.

**Default**: required with a server.

## `LIBREFOLIO_SMTP_REPLY_TO` {: #librefolio-smtp-reply-to }

The address replies go to.

**Default**: not set: replies go to the sender.

## `LIBREFOLIO_SMTP_MAX_PER_HOUR` {: #librefolio-smtp-max-per-hour }

How many emails LibreFolio may send in an hour, per server process.

**Default**: `50`.

A whole number, at least 1.

**The hourly limits count per server process**, over the last 60 minutes, in memory:
`LIBREFOLIO_SMTP_MAX_PER_HOUR` and `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` alike. A restart
starts again from zero.

`./dev.py server --workers 4` runs four processes, each with its own count:
the instance can send up to four times the limit ([Start the Server](../cli_tools/server.md#start-the-server)).
The Docker image runs a single process.

## `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` {: #librefolio-signup-emails-per-address }

How many registration emails one client address may trigger in an hour, per server process. Past the limit, new
accounts are created and wait, but their emails are held. See
[Limits of the Verification Emails](../email_flows/verification_limits.md#verification-limits).

**Default**: `20`.

A whole number, at least 1. Not an SMTP variable, but checked with them and read only when a server is set. It counts
like [`LIBREFOLIO_SMTP_MAX_PER_HOUR`](#librefolio-smtp-max-per-hour), per server process.

## 🔑 Encryption Modes {: #encryption-modes }

| `LIBREFOLIO_SMTP_TLS` | What it does | Usual port |
| --- | --- | --- |
| `starttls` (default) | Connects, then switches to encryption before sending anything. A server that does not offer it is refused: nothing goes out in clear. | 587 |
| `tls` | Encrypted from the first byte, also called SSL/TLS or SMTPS. | 465 |
| `none` | No encryption: messages, links and password travel in clear. Only for a relay on the same machine or on your local network. | 25 |

```mermaid
flowchart LR
    L[LibreFolio] -->|"starttls or tls"| S[SMTP server]
    L -.->|"none: in clear"| R[Relay on your network]
    S --> M[Mailboxes]
    R --> M
```

The mode protects only the hop from LibreFolio to the SMTP server: from there, delivery is the server's job.

- With `starttls` and `tls`, LibreFolio checks the server's certificate: it must be valid and issued for the
  name in `LIBREFOLIO_SMTP_HOST`. Write the name the certificate is issued for, usually not the IP address.
- The port follows the mode, not the other way around: `LIBREFOLIO_SMTP_PORT=465` alone keeps `starttls`, which a
  server on port 465 does not expect. For port 465, set `LIBREFOLIO_SMTP_TLS=tls`.
