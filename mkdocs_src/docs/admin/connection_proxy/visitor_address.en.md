# 🧭 The Visitor's Address Behind a Proxy

Behind a proxy, LibreFolio sees the proxy's address until you tell it about the proxy: first what
happens to the address on the way, then why it counts and how to set it.

## 🛤️ What Happens to the Visitor's Address {: #address-path }

```mermaid
flowchart LR
    V["👤 Visitor<br>203.0.113.7"] --> P["🔀 Proxy<br>adds X-Forwarded-For"]
    P -->|"new connection"| U["📊 uvicorn"]
    U -->|"before"| B["sees the proxy"]
    U -->|"after"| A["sees 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

The visitor connects to the proxy. The proxy opens its own connection to LibreFolio and writes the visitor's
address in `X-Forwarded-For`. uvicorn, LibreFolio's web server, sees the connection come from the proxy.

**Before:** uvicorn ignores `X-Forwarded-For`, because by default it believes it only from `127.0.0.1`.
For LibreFolio, every visitor has the proxy's address.

**After:** the proxy's address is in `FORWARDED_ALLOW_IPS`. When a connection comes from there, uvicorn reads
`X-Forwarded-For` and uses that address as the visitor's.

**A proxy with a header of its own**, such as Fly.io with `Fly-Client-IP`: uvicorn does not read it.
LibreFolio reads it, when `LIBREFOLIO_CLIENT_IP_HEADER` names it.

**Why it matters:** the limits on failed sign-ins and on emails count per address ([next section](#client-address)).

**Reading the log.** uvicorn writes one line per request, starting with the address it sees:

| Log line | What it means |
| --- | --- |
| `172.18.0.2:51234 - "GET … HTTP/1.1" 200 OK` | Before: the proxy's address, with the port of its connection. |
| `203.0.113.7:0 - "GET … HTTP/1.1" 200 OK` | After: the visitor's address. The port is `0` because the header carries only the address. |
| `127.0.0.1:<port> - "GET /api/v1/system/health HTTP/1.1" 200 OK` | Docker's health check, made inside the container: leave it aside. |

With `LIBREFOLIO_CLIENT_IP_HEADER` the log does not change: uvicorn keeps writing the proxy's address.
Only LibreFolio's limits use the header.

---

## 🧭 The Visitor's Address {: #client-address }

LibreFolio limits some requests per visitor's address:

- the failed sign-ins ([Failed Sign-ins](../configuration_accounts/login_limit.md#login-limit));
- the sign-up emails, **Send the link again** and the forgotten passwords ([Email](../email/index.md)).

Behind a reverse proxy the connections come from the proxy: if LibreFolio does not learn each
visitor's address, all of them share the proxy's, and a single count:

- **Proxy on a public address**: 50 failed sign-ins through the proxy, from anyone, would refuse every
  sign-in attempt through it, even with the right password, for up to 15 minutes.
- **Proxy on a local address**, such as a proxy container in front of the Docker image: LibreFolio instead
  leaves those sign-ins out of the count per address and counts them only per username or email address, one count for everyone behind
  the proxy ([When LibreFolio Does Not Trust Your Proxy](untrusted_proxy.md#untrusted-proxy)).

Let LibreFolio learn each visitor's address **in LibreFolio's `.env`** (or in the container's
environment), with one of these two variables:

| Variable | When | Value |
| --- | --- | --- |
| `FORWARDED_ALLOW_IPS` | The proxy forwards the visitor's address in `X-Forwarded-For`: uvicorn, LibreFolio's web server, reads it only from connections that come from an address listed here (`127.0.0.1` when not set). | The proxy's address **as LibreFolio sees it**, or its network. With Docker: the address of the proxy container or its Docker network, such as `172.18.0.0/16` (`docker network inspect`, with the network's name, shows both). Guide: [Forgotten Passwords](../email_flows/forgot_password.md#forgot-password). |
| `LIBREFOLIO_CLIENT_IP_HEADER` | The proxy writes the visitor's address in a header of its own. | The name of that header: `Fly-Client-IP` (Fly.io), `X-Real-IP` (Nginx). |

After every change to `.env`, restart LibreFolio. With Docker Compose, run `docker compose up -d`.
On the host, restart `./dev.py server`. LibreFolio reads the variable once per server process.

!!! warning "⚠️ Trust only addresses used by your proxy alone"

    In `FORWARDED_ALLOW_IPS`, a whole network includes its gateway, which is also the address of the connections
    made on the server itself ([Tailscale with Docker](tailscale_docker.md#tailscale)).

!!! warning "🚧 Only when every request crosses the proxy"

    LibreFolio believes the header of `LIBREFOLIO_CLIENT_IP_HEADER`, whoever sends it.
    Set the variable only if your visitors reach LibreFolio through that proxy alone.
    Whoever reaches it directly, on its port (`PORT`, 6040 by default) or by any other
    path, can send the header and choose any address: to get around the limits or to use up
    someone else's.

??? note "📏 Rules of `LIBREFOLIO_CLIENT_IP_HEADER`"

    - **One address, written by the proxy itself.** Never a value the proxy passes on from the visitor.
    - **`X-Forwarded-For` and `Forwarded` are refused**: they hold a list whose first address is chosen by the
      visitor. For `X-Forwarded-For`, list your proxy in `FORWARDED_ALLOW_IPS` instead.
    - **A wrong value stops the server from starting**, with an error that names the variable.
      Wrong: one of those two headers, or a value that is not the name of a header (a space, a `:`).
      Case and spaces around the name do not matter. An empty value is the same as not setting it.
    - **Request without the header** → counted with the connection's address.
    - **Header LibreFolio cannot use** → counted with the connection's address.
      Unusable: the request carries it twice, or it holds a list, an address with a port or
      anything other than a single IP address. The log has one warning per server process:

        ```text
        Client address header unusable: using the connection's address
        ```

        With the header's name in `header`, how many times the request carried it in `lines` and the total
        length of those lines in `length`; never the value itself. Check how your proxy sets the header.

    - **No profile sets it**: the header depends on the proxy in front of each instance.
    - **The indicator does not use it**: it keeps reading `X-Forwarded-For`, as
      [The Server's View](../connection_checks.md#server-view) explains.
