# 🥇 Level 4: Multi-Funnel with Docker sidecars {: #level-4-multi-funnel-with-docker-sidecars }

**Best for Docker users who want one public address per service.** Each service gets a small Tailscale container (a *sidecar*), a node of the tailnet in its own right with its own `https://<name>.your-tailnet.ts.net`. A startup script installs **socat** in the sidecar, which forwards the Funnel traffic to the static LAN IP of the service.

**Before you start:** complete [Funnel and ACLs on the console](../index.md#enabling-funnel-and-acls-on-the-console).

⚠️ **Limits:** it takes a terminal and some editing of Docker Compose files.

??? info "🧰 What is socat?"

    **socat** (SOcket CAT) relays data between two connections: it listens on a port inside the Tailscale container and passes everything to the real port of the service on your LAN.

One sidecar for every service you want to publish, on one host or several; the only limit is the number of tagged devices of your [Tailscale plan](https://tailscale.com/pricing). Here two hosts run two sidecars each:

```mermaid
graph LR
    User["👤 External User"] -->|HTTPS| Funnel1["☁️ Funnel 1<br>(librefolio.yourtailnet.ts.net)"]
    User -->|HTTPS| Funnel2["☁️ Funnel 2<br>(service1.yourtailnet.ts.net)"]
    User -->|HTTPS| Funnel3["☁️ Funnel 3<br>(service3.yourtailnet.ts.net)"]
    User -->|HTTPS| Funnel4["☁️ Funnel 4<br>(service4.yourtailnet.ts.net)"]
    
    Funnel1 -->|WireGuard| TSC1["🐳 Tailscale Container 1<br>(100.101.x.x)"]
    Funnel2 -->|WireGuard| TSC2["🐳 Tailscale Container 2<br>(100.102.x.x)"]
    Funnel3 -->|WireGuard| TSC3["🐳 Tailscale Container 3<br>(100.103.x.x)"]
    Funnel4 -->|WireGuard| TSC4["🐳 Tailscale Container 4<br>(100.104.x.x)"]
    
    subgraph LAN ["Local LAN Network (192.168.1.0/24)"]
        subgraph Host2 ["Server 2 (e.g. Mini PC - 192.168.1.10)"]
            TSC3 -->|socat: TCP/8080| Service3["🔌 Service 3<br>(192.168.1.10:8080)"]
            TSC4 -->|socat: TCP/9000| Service4["🔌 Service 4<br>(192.168.1.10:9000)"]
        end
        subgraph Host1 ["Server 1 (e.g. NAS - 192.168.1.20)"]
            TSC1 -->|socat: TCP/6040| LibreFolio["📊 LibreFolio<br>(192.168.1.20:6040)"]
            TSC2 -->|socat: TCP/80| Service1["🔌 Service 1<br>(192.168.1.20:80)"]
        end
    end
    style LibreFolio fill:#d4edda,color:#1b1b1b,stroke:#28a745,stroke-width:2px;
```

## 🧭 The Steps {: #steps }

Three steps, in this order:

1. [Prepare the Folder and the Script](prepare.md#step-1-prepare-the-folder-and-the-script): a folder for the Tailscale nodes and the startup script.
2. [Configure Docker Compose](compose.md#step-2-configure-docker-compose): the sidecar beside the service in its `docker-compose.yml`, with its auth key.
3. [Start and Approve the Funnel](start.md#3-startup-and-approval): start the stack, approve the node, open the public address.

<nav class="lf-step-nav" markdown>
[1. Prepare the Folder and the Script →](prepare.md){ .lf-step-nav__next }
</nav>
