# 🔑 Login sessions and reverse proxies {: #sessions-and-proxies }

## `JWT_SECRET` {: #jwt-secret }

Key that signs the login sessions. See [Keep users signed in](../index.md#session-persistence).

**Default**: _not set_.

**`JWT_SECRET`** not set, empty or made of spaces only: a new key at every start, so everyone has to sign in again after a restart. `JWT_SECRET_FILE` reads it from a file instead: see [Secrets](../configuration_secrets/secrets.md#secrets).

## `SESSION_COOKIE_SECURE` {: #session-cookie-secure }

When the login session cookie is sent over HTTPS only: `auto` (if the browser uses HTTPS), `always` or `never`. See [HTTPS and reverse proxies](#https-and-proxies).

**Default**: `auto`.

### 🔒 HTTPS and reverse proxies — the session cookie {: #https-and-proxies }

`SESSION_COOKIE_SECURE` decides when the cookie that keeps users signed in is `Secure`: the browser then sends it over HTTPS only. Case and spaces around the value do not matter; any other value stops the server at startup with an error.

| Value | When to use it |
| --- | --- |
| `auto` (default) | `Secure` when the browser reached LibreFolio over HTTPS, that is when the reverse proxy says so with the `X-Forwarded-Proto: https` header (only the first value counts). No list of trusted proxies to set up: the header can only turn `Secure` on, never off. Over plain HTTP (`http://localhost:6040`, a LAN IP, the Tailscale IP of Levels 1 and 2 in [Exposing Securely](../service_exposure.md)) the cookie is not `Secure` and signing in works. |
| `always` | Always `Secure`: an install reached over HTTPS only. Over plain HTTP the browser drops the cookie and the sign-in does not stick: the next page sends you back to the login. |
| `never` | Never `Secure`. The way out when a proxy sends `X-Forwarded-Proto: https` to a browser that uses plain HTTP, such as Nginx with a hard-coded `proxy_set_header X-Forwarded-Proto https;` in a plain-HTTP `server` block: with `auto`, that browser would be sent back to the login after every sign-in. Better fix the proxy (`$scheme` instead of `https`); `never` is the fallback. |

With `auto`, behind an HTTPS reverse proxy the proxy must send `X-Forwarded-Proto`:

- **Tailscale Serve and Funnel** (Levels 3 and 4 in [Exposing Securely](../service_exposure.md)), **Caddy** and **Traefik** send it on their own: nothing to configure.
- **Nginx** does not. **In Nginx's configuration**, in the `location` block that proxies LibreFolio, add:

    ```nginx
    proxy_set_header X-Forwarded-Proto $scheme;
    ```

- **Any other proxy**: make it send the header. Or, if LibreFolio is reachable only through it, **in `.env`**:

    ```bash
    SESSION_COOKIE_SECURE=always
    ```

To check in your browser whether the session cookie is `Secure`: [Checking Connection Security](../connection_checks.md#session-cookie).

## `LIBREFOLIO_CLIENT_IP_HEADER` {: #librefolio-client-ip-header }

Behind a reverse proxy, the header in which it passes the visitor's address, such as `Fly-Client-IP` on Fly.io. See [The Visitor's Address](../connection_proxy/visitor_address.md#client-address).

**Default**: _not set_.

Set it only if every request crosses that proxy.
