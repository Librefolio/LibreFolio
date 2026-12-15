# 🧰 Checking Connection Security: Behind a Reverse Proxy

LibreFolio **behind a reverse proxy** such as Nginx, Caddy, Traefik or Tailscale Serve: which headers the
proxy must send, what you set in LibreFolio's `.env` and, proxy by proxy, where each thing is written.

To see what your users get (indicator, server's view, session cookie), start from
[Checking Connection Security](../connection_checks.md).

| Page | What it covers |
| --- | --- |
| 🧭 [The Visitor's Address Behind a Proxy](visitor_address.md) | How the visitor's address reaches LibreFolio, why it counts, and the two ways to give it |
| 🗺️ [The Path, Setup by Setup](paths.md) | Which address LibreFolio sees in the four usual setups, before and after the setting |
| 🧩 [Your Proxy, Step by Step](per_proxy.md) | What to write for Nginx, Caddy, Traefik, Tailscale and Fly.io, and how to add [HSTS](per_proxy.md#hsts) |
| 🕵️ [When LibreFolio Does Not Trust Your Proxy](untrusted_proxy.md) | The warning in the log, what it changes, and how to fix it |
| 🐳 [Tailscale Serve and Funnel with Docker](tailscale_docker.md) | The Tailscale setups that reach LibreFolio's container through Docker |

---

## 🧰 Behind a Reverse Proxy {: #reverse-proxy }

The proxy receives the HTTPS connection and passes it to LibreFolio over plain HTTP.
LibreFolio learns about the HTTPS, and about the visitor, only from two headers of the proxy:

| Header | What it tells LibreFolio |
| --- | --- |
| `X-Forwarded-Proto: https` | The browser uses HTTPS. With `SESSION_COOKIE_SECURE=auto` (default) the session cookie is marked `Secure`. |
| `X-Forwarded-For` | The visitor's address. The indicator sees where users connect from ([The Visitor's Address](visitor_address.md#client-address)). |

Tailscale Serve and Funnel, Caddy and Traefik send both on their own.
Nginx does not: the two lines to add are in its tab of [Your Proxy, Step by Step](per_proxy.md#per-proxy).

**Browser on HTTPS, but session cookie without `Secure`?**
The proxy does not send `X-Forwarded-Proto`, or `SESSION_COOKIE_SECURE` is `never`.
Administrators see one more line in the indicator's details; the level stays **Connection: secure**
(the connection is encrypted, only the cookie lacks `Secure`):

> Your browser uses HTTPS, but the session cookie is not marked Secure. Make the reverse proxy send
> X-Forwarded-Proto (Nginx: `proxy_set_header X-Forwarded-Proto $scheme;`), or set
> SESSION_COOKIE_SECURE back to auto if it is never.

1. **In the proxy's configuration**: make it send `X-Forwarded-Proto` (Nginx: the first line of its tab in [Your Proxy, Step by Step](per_proxy.md#per-proxy)).
2. Reload LibreFolio: the line disappears. Sign out and sign in again: the browser gets a `Secure` cookie.

??? tip "⚙️ Set `SESSION_COOKIE_SECURE` instead"

    Sending the header is the better fix.
    If you only ever reach LibreFolio over HTTPS, you can instead write **in LibreFolio's `.env`**:

    ```bash
    SESSION_COOKIE_SECURE=always
    ```

    Restart LibreFolio. With Docker Compose, run `docker compose up -d`.
    On the host, restart `./dev.py server` (it reads `.env` too). Then sign out and sign in again.

    Use `never` only for the rare proxy that claims HTTPS while the browser is on plain HTTP.
    Every option: [Configuration](../configuration/sessions.md#session-cookie-secure).

---

## 🔗 Related {: #related }

- 📄 **[Checking Connection Security](../connection_checks.md)** — Checklist, What the Indicator Shows, The Server's View, …
