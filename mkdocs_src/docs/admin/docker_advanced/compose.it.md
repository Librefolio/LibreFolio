# 📄 `docker-compose.yml` {: #docker-composeyml }

Definisce il servizio `librefolio` e la sua directory di dati persistenti.

---

## 🔝 Priorità di risoluzione {: #resolution-priority }

Dal più basso al più alto:

```mermaid
graph LR
    CodeDefaults[1. Code Defaults] --> EnvFile[2. .env File]
    HostShell[3. Host Env Variables]
    DockerCompose[4. docker-compose.yml environment block]

    EnvFile --> HostShell
    HostShell --> DockerCompose
```

`.env` raggiunge il container tramite `env_file`; il blocco `environment:` lo sovrascrive.
Per i segnaposto `${…}` del file Compose, come `${PORT:-6040}`, una variabile della tua shell prevale su `.env`.

---

## 🔧 Servizio: `librefolio` {: #service-librefolio }

| Chiave | Valore | Da sapere |
| --- | --- | --- |
| 🏷️ `image` | `ghcr.io/librefolio/librefolio:latest` (file di produzione) o la tua `librefolio:latest` locale (file del repository) | `LIBREFOLIO_IMAGE` in `.env` sceglie un altro tag |
| 🏗️ `build` | Solo file del repository: compila il `Dockerfile` nella radice | Argomenti `UID`, `GID` e `DOCS_VARIANT` |
| 🔌 `ports` | host `${PORT:-6040}` → container `6040` | `PORT` sceglie il lato host; dentro il container il server ascolta sempre su `6040`, l'unica porta dell'immagine |
| 📂 `volumes` | bind mount `./LibreFolio-data` → `/app/backend/data/prod-docker` | |
| 📝 `env_file: .env` | La tua configurazione (copiata da `.env.example`) | |
| 🌍 `environment` | `LIBREFOLIO_DATA_DIR` (percorso nel container), `HOST=0.0.0.0`, `PORT=6040` | Lasciale così. `PORT=6040` sostituisce la porta host del tuo `.env`: i comandi `dev.py` nel container ([`docker exec`](commands.md#docker-exec)) cercano il server sulla porta giusta, e `db upgrade` lo vede in esecuzione e rifiuta di partire |
| 🩺 `healthcheck` | `GET /api/v1/system/health` ogni 30 secondi | Dice solo a Docker che il server risponde |

---

## 💾 Directory dei dati: `LibreFolio-data/` {: #data-directory-librefolio-data }

**Bind mount** accanto al file Compose: database SQLite, caricamenti personalizzati, report dei broker, log.
Sopravvive ad arresto, riavvio e rimozione del container; la salvi direttamente dall'host.

---

## 🎮 Personalizzare `docker-compose.yml` {: #1-customizing-docker-composeyml }

Le modifiche più comuni. Dopo (2)–(5), riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.

| # | Cosa | Dove e come |
| --- | --- | --- |
| (1) | Allineare UID/GID dell'host | Ricompila l'immagine con essi: `./dev.py docker build` come l'utente che deve possedere i file, oppure `UID=1001` e `GID=1001` in `.env` e poi `docker compose build` |
| (2) | Cambiare la porta di produzione | In `.env`: `PORT=3000` |
| (3) | Percorso dati personalizzato | In `docker-compose.yml`, il bind mount: `./my-data:/app/backend/data/prod-docker` |
| (4) | Tutta la configurazione | In `.env` (copiato da `.env.example`) |
| (5) | Eseguire un altro tag dell'immagine | In `.env`: `LIBREFOLIO_IMAGE`, per esempio `LIBREFOLIO_IMAGE=ghcr.io/librefolio/librefolio:1.1.0` |

Il primo account creato nel browser diventa l'amministratore: nessun comando. Per farlo creare a LibreFolio al primo avvio, da `LIBREFOLIO_ADMIN_EMAIL`: [L'amministratore iniziale](../configuration_accounts/initial_admin.md#initial-admin).

??? example "📄 Il `docker-compose.yml` del repository, annotato"

    ```yaml
    services:
      librefolio:
        image: ${LIBREFOLIO_IMAGE:-librefolio:latest}  # (5) Built by ./dev.py docker build
        build:
          context: .
          args:
            UID: ${UID:-1000}              # (1) UID owning the data files (build time only)
            GID: ${GID:-1000}              # (1) GID owning the data files (build time only)
            DOCS_VARIANT: ${DOCS_VARIANT:-full}  # light = no documentation screenshots
        container_name: librefolio
        # No 'user:' directive — entrypoint starts as root, fixes permissions,
        # then drops to the numeric LIBREFOLIO_UID:LIBREFOLIO_GID via gosu, like ./dev.py docker exec.
        restart: unless-stopped
        ports:
          - "${PORT:-6040}:6040"           # (2) Production port — change via PORT in .env
        volumes:
          - ./LibreFolio-data:/app/backend/data/prod-docker  # (3) Persistent data (bind mount)
        env_file: .env                     # (4) All config from .env file
        environment:
          - LIBREFOLIO_DATA_DIR=/app/backend/data/prod-docker  # Docker-specific override
          - HOST=0.0.0.0
          - PORT=6040                      # The container's port; (2) sets the host side
        healthcheck:
          test: ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:6040/api/v1/system/health')"]
          interval: 30s
          timeout: 10s
          start_period: 15s
          retries: 3
    ```

    `docker-compose.prod.yml` ha lo stesso servizio senza `build:`; la sua immagine predefinita è `ghcr.io/librefolio/librefolio:latest`.

---

## 🔑 Variabili d'ambiente {: #4-environment-variables }

Tutta la configurazione sta **in `.env`** (copiato da `.env.example`); lascia così le variabili Docker del blocco `environment:`. Ogni variabile e il suo effetto: [Guida alla configurazione](../configuration/index.md).

🔐 **Utenti connessi tra i riavvii.** In `.env`, `JWT_SECRET` a una lunga stringa casuale, per esempio l'output di `openssl rand -hex 32`:

```bash
JWT_SECRET=<output of openssl rand -hex 32>
```

Riavvia LibreFolio. Con Docker Compose, esegui `docker compose up -d`.
Senza, LibreFolio genera una nuova chiave a ogni avvio: ogni riavvio o aggiornamento del container disconnette tutti.
