# 🗺️ Il percorso, configurazione per configurazione {: #paths }

Trova la tua configurazione: dove passa la richiesta, e quale indirizzo vede LibreFolio prima e dopo l'impostazione.
I passi per ogni proxy sono in [Il tuo proxy, passo per passo](per_proxy.md#per-proxy).

---

## 🖥️ Proxy e LibreFolio sullo stesso server, senza Docker {: #path-host }

```mermaid
flowchart LR
    V["👤 Visitatore<br>203.0.113.7"] --> P["🔀 Proxy sul server<br>aggiunge X-Forwarded-For"]
    P -->|"da 127.0.0.1"| U["📊 uvicorn"]
    U -->|"sempre"| A["vede 203.0.113.7"]
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class A ok
```

Il proxy (Nginx, Caddy, `tailscale serve`) si connette a LibreFolio su `127.0.0.1`.
uvicorn si fida di quell'indirizzo di default, quindi legge `X-Forwarded-For` fin dall'inizio.
Niente da impostare in `.env`. Nginx ha comunque bisogno delle sue due righe ([la sua scheda](per_proxy.md#per-proxy)).

---

## 🐳 Proxy sul server, LibreFolio in Docker {: #path-docker-host }

```mermaid
flowchart LR
    V["📱 Dispositivo<br>100.x.y.z"] --> P["🔀 tailscale serve<br>aggiunge X-Forwarded-For"]
    P -->|"porta 6040"| G["🐳 Gateway Docker<br>172.28.0.1"]
    G --> U["📊 uvicorn<br>nel container"]
    U -->|"prima"| B["vede 172.28.0.1"]
    U -->|"dopo"| A["vede 100.x.y.z"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Il proxy gira sul server e passa la richiesta alla porta che Docker pubblica.
Dentro il container, la connessione arriva dal gateway della rete Docker, come `172.28.0.1`.

**Prima:** uvicorn non si fida del gateway. Tutti i visitatori hanno l'indirizzo `172.28.0.1`.

**Dopo:** il gateway è in `FORWARDED_ALLOW_IPS`. uvicorn legge `X-Forwarded-For`: l'indirizzo Tailscale del
dispositivo, `100.x.y.z`; attraverso Funnel, l'indirizzo pubblico del visitatore.

Stesso percorso per Nginx o Caddy installati sul server, e per i sidecar del Livello 4.
Passi: [Tailscale Serve e Funnel con Docker](tailscale_docker.md#tailscale).

---

## 📦 Container proxy sulla rete Docker {: #path-docker-network }

```mermaid
flowchart LR
    V["👤 Visitatore<br>203.0.113.7"] --> P["🔀 Container proxy<br>172.18.0.2"]
    P -->|"aggiunge X-Forwarded-For"| U["📊 uvicorn<br>nel container"]
    U -->|"prima"| B["vede 172.18.0.2"]
    U -->|"dopo"| A["vede 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Caddy, Nginx o Traefik girano in un container sulla rete Docker di LibreFolio.
Raggiungono LibreFolio direttamente, senza la porta pubblicata.
La connessione arriva dall'indirizzo del container proxy, come `172.18.0.2`.

**Prima:** uvicorn non si fida di quell'indirizzo. Tutti i visitatori hanno l'indirizzo del proxy.

**Dopo:** la rete `172.18.0.0/16` è in `FORWARDED_ALLOW_IPS`. uvicorn legge `X-Forwarded-For` e vede
ogni visitatore. Indicare l'intera rete continua a funzionare quando il container proxy cambia indirizzo.

---

## 🏷️ Proxy con un header suo {: #path-own-header }

```mermaid
flowchart LR
    V["👤 Visitatore<br>203.0.113.7"] --> P["🔀 Proxy di Fly.io<br>scrive Fly-Client-IP"]
    P --> U["📊 uvicorn<br>registra il proxy"]
    U --> L["⏱️ Limiti di LibreFolio"]
    L -->|"prima"| B["contano il proxy"]
    L -->|"dopo"| A["contano 203.0.113.7"]
    classDef no fill:#b71c1c,stroke:#7f0000,color:#ffffff
    classDef ok fill:#2e7d32,stroke:#1b5e20,color:#ffffff
    class B no
    class A ok
```

Fly.io scrive l'indirizzo del visitatore in `Fly-Client-IP`. Nginx può scriverlo in `X-Real-IP`.
uvicorn non legge questi header: il suo log continua a mostrare l'indirizzo del proxy.

**Dopo:** `LIBREFOLIO_CLIENT_IP_HEADER` nomina l'header, e i limiti di LibreFolio contano con l'indirizzo del visitatore.
Impostalo solo quando ogni richiesta attraversa quel proxy ([l'avviso sull'indirizzo del visitatore](visitor_address.md#client-address)).
