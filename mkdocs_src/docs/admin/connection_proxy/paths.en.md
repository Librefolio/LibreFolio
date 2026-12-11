# 🗺️ The Path, Setup by Setup {: #paths }

Find your setup: where the request passes, and which address LibreFolio sees before and after the setting.
The steps for each proxy are in [Your Proxy, Step by Step](per_proxy.md#per-proxy).

---

## 🖥️ Proxy and LibreFolio on the Same Server, Without Docker {: #path-host }

```mermaid
flowchart LR
    V["👤 Visitor<br>203.0.113.7"] --> P["🔀 Proxy on the server<br>adds X-Forwarded-For"]
    P -->|"from 127.0.0.1"| U["📊 uvicorn"]
    U -->|"always"| A["sees 203.0.113.7"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

The proxy (Nginx, Caddy, `tailscale serve`) connects to LibreFolio on `127.0.0.1`.
uvicorn trusts that address by default, so it reads `X-Forwarded-For` from the start.
Nothing to set in `.env`. Nginx still needs its two lines ([its tab](per_proxy.md#per-proxy)).

---

## 🐳 Proxy on the Server, LibreFolio in Docker {: #path-docker-host }

```mermaid
flowchart LR
    V["📱 Device<br>100.x.y.z"] --> P["🔀 tailscale serve<br>adds X-Forwarded-For"]
    P -->|"port 6040"| G["🐳 Docker gateway<br>172.28.0.1"]
    G --> U["📊 uvicorn<br>in the container"]
    U -->|"before"| B["sees 172.28.0.1"]
    U -->|"after"| A["sees 100.x.y.z"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

The proxy runs on the server and passes the request to the port that Docker publishes.
Inside the container, the connection comes from the gateway of the Docker network, such as `172.28.0.1`.

**Before:** uvicorn does not trust the gateway. Every visitor has the address `172.28.0.1`.

**After:** the gateway is in `FORWARDED_ALLOW_IPS`. uvicorn reads `X-Forwarded-For`: the device's Tailscale
address, `100.x.y.z`; through Funnel, the visitor's public address.

Same path for Nginx or Caddy installed on the server, and for the sidecars of Level 4.
Steps: [Tailscale Serve and Funnel with Docker](tailscale_docker.md#tailscale).

---

## 📦 Proxy Container on the Docker Network {: #path-docker-network }

```mermaid
flowchart LR
    V["👤 Visitor<br>203.0.113.7"] --> P["🔀 Proxy container<br>172.18.0.2"]
    P -->|"adds X-Forwarded-For"| U["📊 uvicorn<br>in the container"]
    U -->|"before"| B["sees 172.18.0.2"]
    U -->|"after"| A["sees 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Caddy, Nginx or Traefik run in a container on LibreFolio's Docker network.
They reach LibreFolio directly, without the published port.
The connection comes from the proxy container's address, such as `172.18.0.2`.

**Before:** uvicorn does not trust that address. Every visitor has the proxy's address.

**After:** the network `172.18.0.0/16` is in `FORWARDED_ALLOW_IPS`. uvicorn reads `X-Forwarded-For` and sees
each visitor. Listing the whole network keeps working when the proxy container gets a new address.

---

## 🏷️ Proxy With a Header of Its Own {: #path-own-header }

```mermaid
flowchart LR
    V["👤 Visitor<br>203.0.113.7"] --> P["🔀 Fly.io proxy<br>writes Fly-Client-IP"]
    P --> U["📊 uvicorn<br>logs the proxy"]
    U --> L["⏱️ LibreFolio's limits"]
    L -->|"before"| B["count the proxy"]
    L -->|"after"| A["count 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Fly.io writes the visitor's address in `Fly-Client-IP`. Nginx can write it in `X-Real-IP`.
uvicorn does not read these headers: its log keeps showing the proxy's address.

**After:** `LIBREFOLIO_CLIENT_IP_HEADER` names the header, and LibreFolio's limits count with the visitor's address.
Set it only when every request crosses that proxy ([the warning on the visitor's address](visitor_address.md#client-address)).
