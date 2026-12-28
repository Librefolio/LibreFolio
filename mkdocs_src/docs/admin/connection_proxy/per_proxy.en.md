# 🧩 Your Proxy, Step by Step {: #per-proxy }

=== "Nginx"

    1. **In Nginx's configuration file, in the `location` block that passes requests to LibreFolio**, add:

        ```nginx
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        ```

        LibreFolio knows that the browser uses HTTPS and gets the visitor's address.

        In the same block, also add:

        ```nginx
        proxy_read_timeout 150s;
        ```

        Nginx closes a connection that stays silent for 60 s, by default. A calculation of the Portfolio rebalancer
        sends a line at each of its steps, about half a minute apart at most, and lasts at most 136 s on a server with
        one CPU: 150 s is a margin, so the proxy never cuts it. An AI Export that waits for
        its turn can stay silent for up to 90 s.

    2. **In LibreFolio's `.env`**, list Nginx as LibreFolio sees it (with Docker: its container or its
       Docker network):

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

        Alternative with an Nginx header, only if every request crosses Nginx ([the warning on the visitor's address](visitor_address.md#client-address)):
        in the `location` block add `proxy_set_header X-Real-IP $remote_addr;`, in `.env`
        `LIBREFOLIO_CLIENT_IP_HEADER=X-Real-IP`.

    3. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.
       Then sign out and sign in again: the session cookie is `Secure`.

=== "Caddy"

    Nothing to add to Caddy's configuration: it sends both headers on its own.

    1. **In LibreFolio's `.env`**, list Caddy as LibreFolio sees it ([value](visitor_address.md#client-address); with
       Docker, its Docker network):

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

    2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

=== "Traefik"

    Nothing to add to Traefik's configuration: it sends both headers on its own.

    1. **In LibreFolio's `.env`**, list Traefik as LibreFolio sees it ([value](visitor_address.md#client-address); with
       Docker, its Docker network):

        ```bash
        FORWARDED_ALLOW_IPS=172.18.0.0/16
        ```

    2. Restart LibreFolio. With Docker Compose, run `docker compose up -d`.

=== "Tailscale Serve/Funnel"

    Nothing to add to Tailscale's configuration: Serve and Funnel write `X-Forwarded-For` on their own, in
    place of any header sent by the visitor (the Tailscale address of the device, `100.x.y.z`; through
    Funnel, the address of the visitor on the internet).

    Over HTTPS (the default of Serve, the only mode of Funnel) also
    `X-Forwarded-Proto: https`. With `tailscale serve --http=…` neither, rightly: the browser is on plain
    HTTP too.

    | LibreFolio installed | What to do |
    | --- | --- |
    | On the host, without Docker, with `tailscale serve` or `tailscale funnel` on the same server | Nothing: the requests come from `127.0.0.1`, which uvicorn trusts by default. |
    | With the Docker image | Follow [Tailscale Serve and Funnel with Docker](tailscale_docker.md#tailscale). |

=== "Fly.io"

    Fly's proxy writes the visitor's address in `Fly-Client-IP`: nothing to set up on Fly's side.

    1. **In LibreFolio's `.env`, or in the container's environment**, only if every request crosses Fly's proxy
       ([the warning on the visitor's address](visitor_address.md#client-address)):

        ```bash
        LIBREFOLIO_CLIENT_IP_HEADER=Fly-Client-IP
        ```

    2. Restart LibreFolio.

    Another proxy in front of Fly.io, such as Cloudflare: `Fly-Client-IP` holds that proxy's address, not the
    visitor's.

---

## 🔒 Keep the Browser on HTTPS (HSTS) {: #hsts }

The `Strict-Transport-Security` header tells the browser to use only HTTPS for your host name.
LibreFolio does not send it: set it on the proxy that terminates HTTPS. We recommend it.

1. Check that LibreFolio already works over HTTPS.
2. Add the header with a short value to try, `max-age=300` (five minutes).
3. When all is well, raise it to `max-age=31536000` (one year). Do not add `includeSubDomains` or `preload`.

!!! warning "It applies to the host name, not to one port or service"

    The browser forces HTTPS on everything under that name: any other service served there over plain HTTP, and
    `http://<name>:6040` itself, stop answering. This does not apply to a bare IP address.

    The browser remembers the header for `max-age`. To undo it, serve `max-age=0` over HTTPS until the browsers have
    visited again.

The lines below carry the one-year value.

=== "Nginx"

    **In the HTTPS `server` block** of Nginx's configuration file, add:

    ```nginx
    add_header Strict-Transport-Security "max-age=31536000" always;
    ```

    An `add_header` inside a `location` block replaces the ones inherited from `server`. If your `location` block has
    one, repeat this line there.

=== "Caddy"

    **In LibreFolio's site block** of the `Caddyfile`, add:

    ```caddy
    header Strict-Transport-Security "max-age=31536000"
    ```

=== "Traefik"

    **In LibreFolio's Docker labels**, create a headers middleware and attach it to LibreFolio's router:

    ```yaml
    labels:
      - "traefik.http.middlewares.librefolio-hsts.headers.stsSeconds=31536000"
      - "traefik.http.routers.librefolio.middlewares=librefolio-hsts"
    ```

    Replace `librefolio` in the second line with your router's name. If the router already has middlewares, list them
    all there, separated by commas.

    Try `stsSeconds=300` first. Traefik's documentation does not say how to send `max-age=0`: to undo, count on waiting
    until the `max-age` that browsers already have runs out.

=== "Tailscale Serve/Funnel"

    Tailscale's documentation offers no setting for response headers: there is nothing to configure here.

=== "Fly.io"

    **In `fly.toml`**, add:

    ```toml
    [http_service.http_options.response.headers]
      Strict-Transport-Security = "max-age=31536000"
    ```
