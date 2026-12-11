# 🐳 Tailscale Serve and Funnel with Docker {: #tailscale }

Both Tailscale setups of [Exposing Securely](../service_exposure.md) reach LibreFolio's container
through Docker, so their requests come from the gateway of the container's Docker network, such as
`172.28.0.1`, which uvicorn does not trust ([When LibreFolio Does Not Trust Your Proxy](untrusted_proxy.md#untrusted-proxy)):

- **On the server**: `tailscale serve --bg 6040` (the HTTPS address of Level 1) or `tailscale funnel --bg 6040`
  (Level 3) passes the requests to `http://127.0.0.1:6040`, and Docker's proxy hands them to the container.
- **In the [sidecar containers](../service_exposure_funnel/multi_funnel/index.md#level-4-multi-funnel-with-docker-sidecars)** (Level 4): socat
  passes them to the server's LAN address and LibreFolio's published port.

**Procedure**, **on the server, from a terminal, in the folder that holds `docker-compose.yml` and `.env`**:

1. **Find the gateway** of LibreFolio's Docker network:

    ```bash
    docker inspect --format '{{range .NetworkSettings.Networks}}{{.Gateway}}{{end}}' librefolio
    ```

    It prints an address such as `172.28.0.1`. `librefolio` is the name `docker-compose.yml` gives the container
    (`container_name`).

    ??? tip "🔎 Alternatively, with `docker network inspect`"

        `docker network ls` lists the networks; a Compose project's own is `<project>_default`.
        `docker network inspect <network>` shows the same gateway under `IPAM` → `Config` → `Gateway`, next to the
        network's `Subnet`.

2. **Make sure that Tailscale's requests come from the gateway.** Open LibreFolio at its Tailscale address, then
   read the last lines of its log:

    ```bash
    docker compose logs --tail 20 librefolio
    ```

    uvicorn logs each request on a line ([how to read it](visitor_address.md#address-path)). Through Tailscale,
    the address is the gateway's:

    ```text
    172.28.0.1:<port> - "GET … HTTP/1.1" 200 OK
    ```

3. **In LibreFolio's `.env`**, list the gateway in `FORWARDED_ALLOW_IPS`, with your own value:

    ```bash
    FORWARDED_ALLOW_IPS=172.28.0.1
    ```

    If `.env` already sets the variable, for another proxy, add the gateway at the end of its list, after a
    comma.

    For example, with another proxy on the network `172.18.0.0/16` and the Tailscale gateway:

    ```bash
    FORWARDED_ALLOW_IPS=172.18.0.0/16,172.28.0.1
    ```

4. **Restart LibreFolio**, so that its container gets the new environment:

    ```bash
    docker compose up -d
    ```

5. **Check.** Open LibreFolio at its Tailscale address again, then read the log as in step 2:

    ```bash
    docker compose logs --tail 20 librefolio
    ```

    The lines of your requests now show the address of the device (through Funnel, the visitor's public
    address), followed by port `0`:

    ```text
    100.x.y.z:0 - "GET … HTTP/1.1" 200 OK
    ```

    The warning of `platform.client_address` stops coming back; but after the restart it reads `ok` either way, so
    the log line is the real proof.

**Which value to put in `FORWARDED_ALLOW_IPS`.**

| Value | Pros | Cons |
| --- | --- | --- |
| The exact gateway, such as `172.28.0.1` | The narrowest choice. | Compose may give the network another subnet when it creates it again (`docker compose down`, then `docker compose up -d`): check the gateway again after such a change. |
| `172.16.0.0/12` | Survives that change: it covers every Docker network from `172.16` to `172.31`. | Trusts every Docker network on the server. Does not cover the `192.168.x.x` networks that Docker hands out once those run out. |

!!! warning "⚠️ The gateway is not Tailscale alone"

    It is also the address of every connection made on the server itself through the published port, and of the
    IPv6 visitors that Docker's proxy passes on ([Limits](../connection_checks.md#limits)).
    Trusting it lets them choose the address the limits count.

    Do you reach LibreFolio **only** through `tailscale serve` or `tailscale funnel` on the server?
    Publish the port on the loopback only, so that nothing outside the server can reach it.
    **In `docker-compose.yml`, under `ports:`**, change:

    ```yaml
    - "${PORT:-6040}:6040"
    ```

    to:

    ```yaml
    - "127.0.0.1:${PORT:-6040}:6040"
    ```

    Then run `docker compose up -d`.

    Not with Level 4, nor with the plain-HTTP addresses of Levels 1 and 2: they reach the port through
    the server's LAN or Tailscale address.
