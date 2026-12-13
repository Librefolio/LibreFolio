# 🥇 Livello 4: Multi-Funnel con sidecar Docker {: #level-4-multi-funnel-with-docker-sidecars }

**Ideale per gli utenti Docker che vogliono un indirizzo pubblico per servizio.** Ogni servizio riceve un piccolo container Tailscale (un *sidecar*), nodo autonomo della tailnet con il proprio `https://<name>.your-tailnet.ts.net`. Uno script di avvio installa **socat** nel sidecar, che inoltra il traffico Funnel all'IP statico LAN del servizio.

**Prima di iniziare:** completa [Funnel e ACL nella console](../index.md#enabling-funnel-and-acls-on-the-console).

⚠️ **Limiti:** richiede un terminale e un po' di modifica dei file Docker Compose.

??? info "🧰 Che cos'è socat?"

    **socat** (SOcket CAT) inoltra dati tra due connessioni: resta in ascolto su una porta nel container Tailscale e passa tutto alla porta reale del servizio sulla tua LAN.

Un sidecar per ogni servizio da pubblicare, su uno o più host; l'unico limite è il numero di dispositivi con tag del tuo [piano Tailscale](https://tailscale.com/pricing). Qui due host eseguono due sidecar ciascuno:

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

## 🧭 I passaggi {: #steps }

Tre passaggi, in quest'ordine:

1. [Prepara la cartella e lo script](prepare.md#step-1-prepare-the-folder-and-the-script): una cartella per i nodi Tailscale e lo script di avvio.
2. [Configura Docker Compose](compose.md#step-2-configure-docker-compose): il sidecar accanto al servizio nel suo `docker-compose.yml`, con la sua chiave di autenticazione.
3. [Avvia e approva il Funnel](start.md#3-startup-and-approval): avvia lo stack, approva il nodo, apri l'indirizzo pubblico.

<nav class="lf-step-nav" markdown>
[1. Prepara la cartella e lo script →](prepare.md){ .lf-step-nav__next }
</nav>
