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
        sends a line at each of its steps, about half a minute apart at most, and lasts at most 135 s on a server with
        one CPU: 150 s is a margin, so the proxy never cuts it.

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
