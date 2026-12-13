# ⚙️ Configuration Problems {: #configuration-problems }

**Where: LibreFolio's `.env` file.** The **Email** tab names the variable; the code is in the log, right after `Starting LibreFolio`.
After every fix: restart LibreFolio. With Docker Compose, run `docker compose up -d`.

| What you see (tab) | Code | Why | What to do |
| --- | --- | --- | --- |
| `LIBREFOLIO_SMTP_HOST` is not a valid server name… | `SMTP_HOST_INVALID` | Not just a name or an IP address | `smtp.example.com`, not `smtp://smtp.example.com`, `smtp.example.com:587` or `user@smtp.example.com`. The port goes in `LIBREFOLIO_SMTP_PORT`; an IPv6 address without square brackets. |
| `LIBREFOLIO_SMTP_TLS` must be starttls, tls or none. | `SMTP_TLS_INVALID` | Word not allowed | One of the three. Encryption from the first byte, port 465: `tls`. |
| `LIBREFOLIO_SMTP_PORT` must be a whole number from 1 to 65535. | `SMTP_PORT_INVALID` | Out of range or not numeric | Digits only, or remove the line: the port of the mode applies. |
| The password file named by `LIBREFOLIO_SMTP_PASSWORD_FILE` cannot be read. | `SMTP_PASSWORD_UNREADABLE` | The file does not exist at that path (with Docker, the path inside the container), the user that runs LibreFolio cannot read it, it is empty or blank, not UTF-8, or larger than 64 KiB | The log says which: file system or path. |
| `LIBREFOLIO_SMTP_USER` is set alone… (or `LIBREFOLIO_SMTP_PASSWORD`) | `SMTP_CREDENTIALS_INCOMPLETE` | User without password or the other way round. A password from `LIBREFOLIO_SMTP_PASSWORD_FILE` counts as `LIBREFOLIO_SMTP_PASSWORD` | Both, or neither. |
| `LIBREFOLIO_SMTP_FROM` is missing… | `SMTP_FROM_MISSING` | Required as soon as you set a server | Add the sender. |
| `LIBREFOLIO_SMTP_FROM` must be one address… | `SMTP_FROM_INVALID` | List or line break | One address, with or without a name: `LibreFolio <noreply@example.com>`. |
| `LIBREFOLIO_SMTP_REPLY_TO` must be one address. | `SMTP_REPLY_TO_INVALID` | Same rule as the sender | One address, or remove the line. |
| `LIBREFOLIO_SMTP_MAX_PER_HOUR` must be a whole number of at least 1. | `SMTP_MAX_PER_HOUR_INVALID` | Not a whole number ≥ 1 | Digits only, at least `1`. To stop sending, remove `LIBREFOLIO_SMTP_HOST` instead. |
| `LIBREFOLIO_SIGNUP_EMAILS_PER_ADDRESS` must be a whole number of at least 1. | `SIGNUP_EMAILS_PER_ADDRESS_INVALID` | Not a whole number ≥ 1. Like the others, it turns email off until you fix it; the server starts anyway | Digits only, at least `1`, or remove the line: default `20`. |
