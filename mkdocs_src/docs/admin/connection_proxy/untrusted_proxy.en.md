# 🕵️ When LibreFolio Does Not Trust Your Proxy {: #untrusted-proxy }

It happens when the proxy is on a **local address** (`loopback`, `lan` or `vpn` in
[The Server's View](../connection_checks.md#server-view), such as `172.18.0.2` on a Docker network) and LibreFolio does not
learn the visitor's address either through `FORWARDED_ALLOW_IPS` or through `LIBREFOLIO_CLIENT_IP_HEADER`.

It cannot tell the visitors behind the proxy apart: the limits per visitor's address leave those
requests out, so that one visitor cannot lock everyone out; the limits per account or per email address keep
counting them.

**How you notice**

- **In the log**, one warning per server process, the first time such a request meets a limit
  per visitor's address:

    ```text
    Requests come through a reverse proxy that LibreFolio does not trust: the limits per client address skip them. List the proxy in FORWARDED_ALLOW_IPS, or name the header it sets in LIBREFOLIO_CLIENT_IP_HEADER
    ```

    With the names of the headers in `headers`, such as `X-Forwarded-For, X-Real-IP`; never an address.

- **In the security checks**, as a warning of `platform.client_address`.
  The check tells what the server has met since its last start: after a restart it reads `ok` until such a
  request comes again. So it never appears among the
  [startup checks](../configuration_security/startup_checks.md#startup-checks).

**How to fix it.** In LibreFolio's `.env`, `FORWARDED_ALLOW_IPS` if the proxy forwards `X-Forwarded-For`,
`LIBREFOLIO_CLIENT_IP_HEADER` if it sets a header of its own and every request crosses it: values and restart in
[The Visitor's Address](visitor_address.md#client-address), steps in [your proxy's tab](per_proxy.md#per-proxy).

Tailscale Serve or Funnel with the Docker image: [Tailscale Serve and Funnel with Docker](tailscale_docker.md#tailscale).

**No proxy of yours in front of LibreFolio?** Then the forwarding header (`X-Forwarded-For`, `Forwarded` or `X-Real-IP`)
that set off the warning was sent by:

- a visitor on your network or VPN;
- with Docker Desktop exposed directly, any visitor;
- any IPv6 visitor that Docker's proxy passes on ([Limits](../connection_checks.md#limits)).

List nothing.

**Forwarding headers from a public address.** They only get an `info`:

- in the log, once per server process, with `headers` too:

    ```text
    Forwarding headers from a public address were ignored: if a proxy on a public address forwards the requests, list it in FORWARDED_ALLOW_IPS
    ```

- in the security checks, where `platform.client_address` stays a warning if a proxy
  as above was met too.

Those requests keep being counted with the connection's address.
They are harmless when no proxy of yours has a public address: a visitor, or a proxy of their own, may add such
headers.
