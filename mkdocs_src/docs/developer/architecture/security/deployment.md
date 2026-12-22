# 🌐 HTTPS & Deployment Architecture {: #https-deployment-architecture }

This page covers three things about a deployed instance:

- **TLS at the proxy**: LibreFolio does not handle HTTPS; a reverse proxy or a tunnel does.
- **The client's address**: how the app finds the visitor's address behind that proxy, for the limits per client.
- **The update check**: when it runs, how the server reads the latest release, and how it knows the Docker image can
  be pulled.

---

## 🔀 The Termination Proxy Pattern {: #the-termination-proxy-pattern }

In a containerised deployment, SSL/TLS termination is the job of a **reverse proxy** or a **tunnelling service**.

```mermaid
flowchart LR
    Client[User browser] -- "HTTPS" --> Proxy[Reverse proxy / tunnel]
    subgraph Internal["Internal / Docker network"]
        Proxy -- "HTTP" --> Backend[LibreFolio :6040]
    end
```

1. **The client** connects securely to the proxy (Nginx, Caddy, Traefik, Tailscale…).
2. **The proxy** handles the certificate handshake (Let's Encrypt) and the decryption.
3. **The proxy** forwards the request to LibreFolio over a private, internal network (the Docker bridge).
4. **LibreFolio** processes the request as plain HTTP.

## ❓ Why This Approach {: #why-this-approach }

- **📜 Certificate management**: proxies like Caddy or Traefik renew certificates automatically.
- **⚡ Performance**: the encryption overhead stays out of the application.
- **🧹 Simplicity**: the Python code never handles certificates or keys.

## ⚙️ Headers the Proxy Must Set {: #configuration }

The proxy sets the standard forwarding headers, so the app knows who the visitor is and which scheme the browser used:

| Header | What LibreFolio does with it |
|--------|------------------------------|
| `X-Forwarded-For` | uvicorn takes the client's address from it for the proxies `FORWARDED_ALLOW_IPS` lists; the connection indicator reads its last value ([The Client's Address](#client-address)) |
| `X-Forwarded-Proto` | The scheme the browser used (`$scheme` in Nginx). With `SESSION_COOKIE_SECURE` on `auto`, a first value of `https` marks the session cookie `Secure` |

---

## 🧭 The Client's Address {: #client-address }

A limit per client, such as the per-address limits of the email feature, must count each visitor on its own. Behind a
reverse proxy the TCP peer is the proxy, so `request.client.host` is the proxy's address for every visitor, unless the
address is taken from a header. There are two ways:

| Way | When | How |
|-----|------|-----|
| uvicorn's `ProxyHeadersMiddleware` | The proxy sends `X-Forwarded-For` | Rewrites the client from `X-Forwarded-For` only when the peer is listed in `FORWARDED_ALLOW_IPS` (`127.0.0.1` when unset; the Docker image starts uvicorn with its defaults, see `Dockerfile`) |
| `LIBREFOLIO_CLIENT_IP_HEADER` | The proxy passes the address in a header of its own | Names that header: `Fly-Client-IP` on Fly.io, `X-Real-IP` from Nginx's `proxy_set_header X-Real-IP $remote_addr;` |

`LIBREFOLIO_CLIENT_IP_HEADER` is a `Settings` field in `backend/app/config/__init__.py`, empty by default and set by no
profile. `backend/app/services/platform/client_address.py` reads it:

| Function | Returns |
|----------|---------|
| `client_address(request)` | The header's address when the request carries the header once, holding one IP address (an IPv4-mapped IPv6 one as IPv4); otherwise `request.client.host`, and `None` without one |
| `forwarded_by_untrusted_proxy(request)` | `True` when the request came through a local proxy that gave the client's address to neither uvicorn nor `LIBREFOLIO_CLIENT_IP_HEADER` ([Behind a Proxy Nobody Trusts](#untrusted-proxy)). Takes a Request or a WebSocket (Starlette's `HTTPConnection`) |
| `rate_limit_address(request)` | The address a limit per address counts by: `client_address(request)`, or `None` when `forwarded_by_untrusted_proxy(request)` is true |
| `client_rate_key(address)` | The key of a limit per client: an IPv4 address whole, an IPv6 one by its /64, which one subscriber usually holds whole; anything else as written; `None` without an address |
| `untrusted_forwarding_seen(peer_class)` | The names of the forwarding headers noted since the process started from untrusted `"local"` or `"public"` peers, in the order `X-Forwarded-For`, `Forwarded`, `X-Real-IP`: what the check `platform.client_address` reports |

`rate_limit_address()` calls `client_address()` first, so that its warning about an unusable header is never hidden.

### 📥 Reading the Header {: #client-ip-header }

- **Validated at startup.** The field's validator strips the value (empty: unset), then wants the name of one HTTP
  header, an RFC 9110 `token`. It refuses `X-Forwarded-For` and `Forwarded` in any case: lists whose first value the
  client chooses, which uvicorn handles with `FORWARDED_ALLOW_IPS`.
- **A refused value stops the server.** It fails `Settings()`, which `backend/app/main.py` builds at import.
- **Read once per process.** `_configured_header()` (`functools.cache`) reads the field, lowercased, at the first call,
  never per request: a change takes a restart.
- **No reset function.** A test itself clears that cache and `_warned`, the flag of the warning below: no production
  function exists only for the tests.
- **A malformed header** (repeated, a list, a port, a zone, any other text, empty) falls back to the connection's
  address and logs one warning per process, `Client address header unusable: using the connection's address`, with
  `header`, `lines` and `length`, never the value.
- **A missing header** falls back to the connection's address silently.

!!! warning "Only behind a proxy every request crosses"

    `client_address()` believes the header whoever sends it. A client that reaches the app directly (a published port,
    another path) can choose its address, to get around a limit or to spend another client's.

### 📞 Who Uses It {: #client-address-callers }

- **The limits per client** take their address from `rate_limit_address(request)` and their key from
  `client_rate_key()`. `None` means no count per address, behind a [proxy nobody trusts](#untrusted-proxy).
- **The three per-address email limits**: «forgot password» and «send the link again» in
  `backend/app/api/v1/email.py`, the registration email in `backend/app/api/v1/auth.py`.
- **The [failed sign-in limit](passwords.md#login-limit)**, in `backend/app/api/v1/auth.py`: the sign-in, the password
  change and the email change. At «send the link again» it counts with the address `email.py` reads.
- **The hosting panel's limit** on refused credentials ([The Hosting Panel's Access](endpoints.md#panel-access)).
- **Logs.** LibreFolio's own log records never hold a client's address: a refusal logs at most the account. uvicorn's
  access log, like any web server's, writes the connection's address on each request line
  ([Request Logs](logs-and-output.md#request-logs)).
- **Not the indicator.** `GET /system/connection` (`backend/app/api/v1/system/connection.py`) uses
  `client_address(forwarded_for, peer)` of `backend/app/utils/runtime/network.py`, a different function that
  classifies the last `X-Forwarded-For` value. It is advisory only and gates nothing.

### 🚫 Behind a Proxy Nobody Trusts {: #untrusted-proxy }

While `FORWARDED_ALLOW_IPS` is unset, uvicorn follows `X-Forwarded-For` from `127.0.0.1` only. A proxy in front of the
container connects from the Docker network, such as `172.18.0.2`: uvicorn does not trust it, and every visitor has the
proxy's address.

A limit per address would then count everyone together: with 50 failed sign-ins per address in 15 minutes, 50 wrong
attempts from anyone would lock everyone out. Leaving such requests out of the limits per address is the lesser harm:
`forwarded_by_untrusted_proxy()` recognises them, and `rate_limit_address()` gives them no address.

`forwarded_by_untrusted_proxy()` decides in this order:

```mermaid
flowchart TD
    A{Forwarding header?} -- no --> F[False]
    A -- yes --> B{Own header gives address?}
    B -- yes --> F
    B -- no --> C{Peer readable?}
    C -- no --> F
    C -- yes --> D{uvicorn followed XFF?}
    D -- yes --> F
    D -- no --> E{Local peer?}
    E -- yes --> T[True, noted as local]
    E -- no --> P[False, noted as public]
```

1. **No forwarding header** (`X-Forwarded-For`, `Forwarded` or `X-Real-IP`, present whatever its value): `False`.
2. **`LIBREFOLIO_CLIENT_IP_HEADER` gives the address**: set, and carried once with one IP address: `False`. Set but
   absent or unusable, the decision goes on as if unset; the helper logs nothing, the warning stays
   `client_address()`'s.
3. **A peer `classify_ip()` cannot read**, `unknown` (no client, the test client's `testclient`, an unspecified or
   multicast address): `False`.
4. **uvicorn already followed `X-Forwarded-For`**: `False`. See [How uvicorn's trust is inferred](#uvicorn-trust).
5. **Otherwise**, `True` for a local peer, one that `classify_ip()` classes `loopback`, `lan` or `vpn`; `False` for a
   `public` peer.

The local ranges: 127.0.0.0/8, `::1`, 10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 169.254.0.0/16, 100.64.0.0/10 (CGNAT,
Tailscale), `fc00::/7` and `fe80::/10`.

### 🔍 How uvicorn's Trust Is Inferred {: #uvicorn-trust }

The app cannot read uvicorn's trust list: `--forwarded-allow-ips` is a flag of uvicorn's command line. So it infers it:
uvicorn 0.52.4 rewrites `scope["client"]` only for a trusted peer, and the client it writes is then one of the
header's addresses, port and brackets removed.

- **"Followed"** is thus: the peer equals, as an IP, one of the `X-Forwarded-For` values.
- **Both are read by `parse_ip()`** of `backend/app/utils/runtime/network.py`: brackets, a port after a single `:` and
  a zone stripped, an IPv4-mapped address read as IPv4. `parse_ip()` is public so that no copy of uvicorn's parsing
  exists.
- **uvicorn reads neither `Forwarded` nor `X-Real-IP`.** A local proxy that sends only those goes on to step 5 even
  when `FORWARDED_ALLOW_IPS` lists it, and rightly: the client's address then reached neither uvicorn nor, past
  step 2, `LIBREFOLIO_CLIENT_IP_HEADER`.

### ⚖️ Why Only a Local Peer {: #untrusted-proxy-local-only }

- **A public peer is never skipped.** On an instance exposed directly, any client can add a forwarding header: skipping
  every untrusted peer with one would let an attacker switch the limit per address off. A client on the internet
  cannot make its connection come from a local address.
- **A local client that sends such a header itself** leaves only its own requests out of the limits per address. The
  limits per account or per email address still count them.
- **Where every visitor arrives from a local address**, any visitor can leave the limits per address this way, never
  those per account or per email address. Examples: Docker Desktop's published ports, a LAN-only or VPN-only install,
  and IPv6 visitors through Docker Engine's `docker-proxy` when the container has no IPv6 address (see «Limits» in
  [Checking Connection Security](../../../admin/connection_checks.md#limits)).
- **Behind Docker Desktop's published ports**, every visitor has the same address, so the limits per address count
  them all together anyway.
- **One home for "local".** Step 5 is `classify_ip()`, which the connection indicator and the SMTP check
  (`backend/app/services/email/checks.py`) use too: no second list of ranges.

??? info "Declined: the rightmost `X-Forwarded-For` value as the key behind a private peer"

    Behind a private peer that does not append its own entry (a LAN client, or a proxy that passes the client's header
    through), that value is the client's choice: rotating it gets around the limit, and writing someone else's address
    locks them out. Skipping leaves the limit per address out as well, but locks nobody else out. The real cure is
    configuring the trust, which the check asks for.

### 📝 The Notes and the Check {: #untrusted-proxy-check }

**The notes.** Step 5 notes the names of the forwarding headers the request carried, never an address, under `local`
or `public` in the module's `_untrusted_forwarding` (one set per class), which `untrusted_forwarding_seen()` reads.
Only requests that reach a limit per address are noted: the helper's callers are those limits, through
`rate_limit_address()`. A test empties the two sets in place, as it does `_warned`.

The first note of each class in the process logs one record, with the names in `headers` (such as
`X-Forwarded-For, X-Real-IP`):

| Class | Level | Constant | Message |
|-------|-------|----------|---------|
| `local` | `warning` | `UNTRUSTED_PROXY_SUMMARY` | `Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER` |
| `public` | `info` | `PUBLIC_FORWARDING_SUMMARY` | `Forwarding headers from a public address were ignored: if a proxy on a public address forwards the requests, list it in FORWARDED_ALLOW_IPS` |

**The check.** `check_client_address()` in `config_audit.py` is `platform.client_address`, right after
`platform.session_cookie` in `CONFIG_CHECKS` ([Configuration Checks](configuration-checks.md#configuration-checks)):

| Result | When | Key |
|--------|------|-----|
| `warning` | A local peer was noted | `instance.checks.clientAddress.untrustedProxy` |
| `info` | Only public peers were noted | `…publicForwarding` |
| `ok` | Nothing noted | `…ok` |

The header names go in `detail` as `headers`, with the two summaries above. The check reports what the running server
has met, so it is `ok` at startup: the startup audit never logs it, and the log line of the first note stands in for
it. Like every check, it is evaluated again on demand by the administrators' security checks.

For administrators: «The Visitor's Address» in
[Checking Connection Security](../../../admin/connection_proxy/index.md#reverse-proxy).

Tests: `./dev.py test services client-address` (`backend/test_scripts/test_services/test_client_address.py`).

---

## 🐳 Container Image Check {: #container-image-check }

The update check reports a new release only once its Docker image can be pulled from GHCR.

### 🔔 When the Update Check Runs {: #update-check-gate }

- **Superusers only, after login** (`frontend/src/routes/(app)/+layout.svelte`).
- **Self-hosted only.** `checkForNewerRelease()` awaits `instanceConfig.load()`. Unless `GET /system/instance`
  answered `profile: selfhosted`, it asks nothing and writes nothing to its cache. A managed instance is updated by its
  hosting provider, and there `GET /system/latest-release` and `GET /system/container-image-status` answer `404`
  (`self_hosted_only()`, `backend/app/api/v1/system/profile_gate.py`).
- **The switch** is the global setting `update_check_enabled` (on by default, pinned off on a managed instance). Off,
  the automatic check asks nothing, and the route answers `disabled` without any network call, except to a superuser
  with `manual=true`.
- **Cached for one hour** in the browser, in `localStorage` (`librefolio-update-check`, `CHECK_INTERVAL_MS`).
  **Skip this version** is stored in the same entry.
- **The manual check.** **Check for updates** in the changelog modal bypasses both that cache and the dismissal, and
  reports errors. `ChangelogModal` shows the button only on a self-hosted instance: to everyone while the switch is on,
  to administrators only while it is off.

### 🛰️ Asking GitHub {: #github-probe }

The browser never contacts GitHub. It calls `GET /api/v1/system/latest-release?manual=` (signed in), and
`latest_release()` (`backend/app/services/platform/release_check.py`) reads
`https://api.github.com/repos/Librefolio/LibreFolio/releases/latest`. The request carries no version and nothing about
the instance. The client waits 5 s and does not follow redirects.

| `status` | When |
|---|---|
| `released` | A stable release, with its `version`, `tag`, `url` and `name` |
| `none` | GitHub has no stable release (`404`). In test mode, always, without any request |
| `disabled` | The switch is off and the call is not a superuser's manual check |
| `error` | Anything else: GitHub out of reach, a draft or prerelease, a tag that is not `X.Y.Z`, a page outside `https://github.com/Librefolio/` |

The answer stays in memory for one hour, an error for one minute. A manual check reads again, at most once a minute.
Calls that arrive together share one request.

### 📦 Asking GHCR {: #ghcr-probe }

GHCR's anonymous token handshake is not available to browsers through CORS. So the frontend calls
`GET /api/v1/system/container-image-status?tag=X.Y.Z` (authenticated), and the backend performs the handshake
(`backend/app/services/platform/container_registry.py`):

1. **Accept only a stable `X.Y.Z` tag**: both the route's query pattern and the service check it.
2. **Send an anonymous `HEAD`** for the tag's manifest on `ghcr.io/librefolio/librefolio`. Any answer other than `401`
   is final: success is `published`, `404` is `pending`, anything else is an `error`.
3. **On `401`, parse the `WWW-Authenticate` Bearer challenge strictly**: quoted parameters only, no duplicate keys.
4. **Trust the challenge only when** `realm` is exactly `https://ghcr.io/token` (HTTPS, default port, no credentials,
   query or fragment), `service` is `ghcr.io`, and `scope` is `repository:librefolio/librefolio:pull`.
5. **Request an anonymous pull token** from that realm. Accept it only with bearer-token syntax; when both `token` and
   `access_token` are present, they must match.
6. **Repeat the `HEAD`** with that token in the `Authorization` header.

**It fails closed.** Every deviation is an `error` status: `image-auth-request-failed` for the challenge and token
steps, `image-request-failed` for the manifest requests.

- An untrusted challenge is never followed, so the token request can only go to `https://ghcr.io/token`.
- The HTTP client uses a 5 s timeout and does not follow redirects.
- The frontend keeps the gate closed as well (`frontend/src/lib/features/update-check/updateCheck.ts`): an error is
  never shown as "up to date".
